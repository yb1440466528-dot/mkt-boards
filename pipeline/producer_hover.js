/* 曲线悬停：显示当天/当个节点的数据 */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const mk = (t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); return e; };
  const pct = n => (n * 100).toFixed(1).replace('.0', '') + '%';
  const usd = n => '$' + Math.round(n).toLocaleString('en-US');
  const tip = document.getElementById('tip');
  if (!window.D || !tip) return;
  tip.style.transition = 'none';   // 悬停即时显示，不依赖过渡动画

  function attach(id, opts) {
    const svg = document.getElementById(id);
    if (!svg) return;
    const { W, H, pad, days, series, title, xOf, yMax } = opts;
    const X = xOf;
    const g = mk('g', { opacity: 0 });
    const vline = mk('line', { y1: pad.t, y2: H - pad.b, stroke: '#c7c7cc', 'stroke-width': 1, 'stroke-dasharray': '3 3' });
    g.appendChild(vline);
    const dots = series.map(s => {
      const c = mk('circle', { r: 3.6, fill: '#fff', stroke: s.color, 'stroke-width': 2 });
      g.appendChild(c);
      return { el: c, s };
    });
    svg.appendChild(g);

    const hit = mk('rect', {
      x: pad.l, y: pad.t,
      width: Math.max(1, W - pad.l - pad.r),
      height: Math.max(1, H - pad.t - pad.b),
      fill: 'transparent', style: 'cursor:crosshair'
    });
    svg.appendChild(hit);

    function move(e) {
      const box = svg.getBoundingClientRect();
      const vx = (e.clientX - box.left) * (W / box.width);
      let best = days[0], bd = 1e9;
      days.forEach(d => { const dd = Math.abs(X(d) - vx); if (dd < bd) { bd = dd; best = d; } });
      const x = X(best);
      vline.setAttribute('x1', x); vline.setAttribute('x2', x);
      g.setAttribute('opacity', 1);
      const rows = [];
      dots.forEach(({ el, s }) => {
        const v = s.vals[best];
        if (v === undefined || v === null || isNaN(v)) { el.setAttribute('r', 0); return; }
        el.setAttribute('r', 3.6);
        el.setAttribute('cx', x);
        el.setAttribute('cy', (s.yOf || (y => H - pad.b - (Math.min(y, yMax || 1.2) / (yMax || 1.2)) * (H - pad.t - pad.b)))(v));
        rows.push('<span style="color:' + s.color + '">●</span> ' + s.name + ' <b>' + s.fmt(v) + '</b>');
      });
      if (!rows.length) { g.setAttribute('opacity', 0); tip.style.opacity = 0; return; }
      tip.innerHTML = '<div style="color:#a1a1a6;margin-bottom:2px">' + title(best) + '</div>' + rows.join('<br>');
      tip.style.opacity = 1;
      const tw = tip.offsetWidth;
      tip.style.left = Math.min(e.clientX + 16, window.innerWidth - tw - 12) + 'px';
      tip.style.top = (e.clientY - 14) + 'px';
    }
    hit.addEventListener('mousemove', move);
    hit.addEventListener('mouseleave', () => { g.setAttribute('opacity', 0); tip.style.opacity = 0; });
    svg.addEventListener('mouseleave', () => { g.setAttribute('opacity', 0); tip.style.opacity = 0; });
  }

  /* 图1 累计 ROI：真实 vs Hill 预测 vs 文档法预测 */
(function () {
  const act = D.curveB || [], fc = D.forecast || [], fd = D.forecast_doc || [];
  if (!act.length || !fc.length) return;
  const pad = { l: 56, r: 132, t: 26, b: 40 }, W = 1000, H = 420;
  const _peak = Math.max(...act.map(a => a.roi), ...fc.map(c => c.roi), ...fd.map(c => c.roi));
  const yMax = Math.max(1.5, Math.min(2.5, Math.ceil(_peak * 1.18 * 20) / 20));
  const maxD = Math.max(...fc.map(c => c.d));
  const X = d => pad.l + (d / maxD) * (W - pad.l - pad.r);
  const valsAct = {}, valsFc = {}, valsFd = {};
  act.forEach(c => { valsAct[c.d] = c.roi; });
  fc.forEach(c => { valsFc[c.d] = c.roi; });
  fd.forEach(c => { valsFd[c.d] = c.roi; });
  const series = [
    { name: '真实', color: '#0071e3', vals: valsAct, fmt: pct },
    { name: 'AI预测', color: '#c77700', vals: valsFc, fmt: pct }
  ];
  if (fd.length) series.push({ name: '数分文档预测', color: '#9b30d9', vals: valsFd, fmt: pct });
  attach('c1', {
    W, H, pad, yMax,
    days: Array.from({ length: maxD + 1 }, (_, i) => i),
    xOf: X,
    title: d => '安装后第 ' + d + ' 天' + (valsAct[d] === undefined ? '（预测）' : ''),
    series: series
  });
})();

/* 图2 每个安装日 */
  (function () {
    const cs = D.cohorts || [];
    if (!cs.length) return;
    const pad = { l: 56, r: 168, t: 22, b: 40 }, W = 1000, H = 400, yMax = 1.5, maxD = 8;
    const pal = ['#0071e3', '#1d9d5a', '#c77700', '#d0342c', '#5e5ce6', '#00a3a3'];
    const X = d => pad.l + (d / maxD) * (W - pad.l - pad.r);
    attach('c2', {
      W, H, pad, yMax, xOf: X,
      days: Array.from({ length: maxD + 1 }, (_, i) => i),
      title: d => 'D' + d,
      series: cs.map((c, i) => ({
        name: c.date + ' 安装', color: pal[i % pal.length], fmt: pct,
        vals: Object.fromEntries(c.roi.map((v, d) => [d, v]))
      }))
    });
  })();

  /* 图2b purchase */
  (function () {
    const cs = D.purchase_cohorts || [];
    if (!cs.length) return;
    const pad = { l: 56, r: 168, t: 22, b: 40 }, W = 1000, H = 400, yMax = 1.6;
    const maxD = Math.max(...cs.map(c => c.max_day));
    const pal = ['#0071e3', '#1d9d5a', '#c77700', '#d0342c', '#5e5ce6', '#00a3a3'];
    const X = d => pad.l + (d / maxD) * (W - pad.l - pad.r);
    attach('c2b', {
      W, H, pad, yMax, xOf: X,
      days: Array.from({ length: maxD + 1 }, (_, i) => i),
      title: d => 'D' + d,
      series: cs.map((c, i) => ({
        name: c.date + ' purchase', color: pal[i % pal.length], fmt: pct,
        vals: Object.fromEntries(c.roi.map((v, d) => [d, v]))
      }))
    });
  })();

  /* 图3 逐日 */
  (function () {
    const ds = D.daily || [];
    if (!ds.length) return;
    const pad = { l: 56, r: 120, t: 22, b: 44 }, W = 1000, H = 400, n = ds.length;
    const maxSpend = Math.max(...ds.map(d => d.spend)) * 1.15;
    const maxCpi = Math.max(...ds.map(d => d.cpi_paid || 0)) * 1.25;
    const maxPay = Math.max(...ds.map(d => (d.pay_rate_paid || 0) * 100)) * 1.3;
    const X = i => pad.l + (i + 0.5) * ((W - pad.l - pad.r) / n);
    const Ys = v => H - pad.b - (v / maxSpend) * (H - pad.t - pad.b);
    const Yc = v => H - pad.b - (v / maxCpi) * (H - pad.t - pad.b);
    const Yp = v => H - pad.b - (v / maxPay) * (H - pad.t - pad.b);
    attach('c3', {
      W, H, pad, xOf: X,
      days: ds.map((_, i) => i),
      title: i => ds[i].date,
      series: [
        { name: '花费', color: '#0071e3', fmt: usd, yOf: Ys, vals: Object.fromEntries(ds.map((d, i) => [i, d.spend])) },
        { name: 'CPI', color: '#c77700', fmt: v => '$' + v.toFixed(2), yOf: Yc, vals: Object.fromEntries(ds.map((d, i) => [i, d.cpi_paid || 0])) },
        { name: '付费率', color: '#1d9d5a', fmt: v => (v * 100).toFixed(1) + '%', yOf: Yp, vals: Object.fromEntries(ds.map((d, i) => [i, d.pay_rate_paid || 0])) }
      ]
    });
  })();

  /* 图4 两种投放行为 */
  (function () {
    const C = (window.D && D.behavior_curves) || {};
    if (!C.install || !C.purchase) return;
    const pad = { l: 56, r: 150, t: 26, b: 40 }, W = 1000, H = 380, yMax = 1.5, maxD = 9;
    const X = d => pad.l + (d / maxD) * (W - pad.l - pad.r);
    const mkS = (arr, name, color) => ({
      name, color, fmt: pct,
      vals: Object.fromEntries(arr.map(p => [p.d, p.roi]))
    });
    attach('c4', {
      W, H, pad, yMax, xOf: X,
      days: Array.from({ length: maxD + 1 }, (_, i) => i),
      title: d => 'D' + d,
      series: [mkS(C.purchase, 'purchase 计划', '#0071e3'), mkS(C.install, 'install 计划', '#c77700')]
    });
  })();
})();
