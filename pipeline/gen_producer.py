# -*- coding: utf-8 -*-
"""生成《千倍返還 · 海外测试复盘（制作人版）》独立网页。"""
import json, os

BASE = os.path.expanduser('~/appsflyer')
D = json.load(open(os.path.join(BASE, 'af_data/material/producer_data.json'), encoding='utf-8'))
OUT = os.path.join(BASE, os.environ.get('CF_OUT_PD', 'dashboard/qianbei_producer.html'))
SUF = os.environ.get('CF_SUFFIX', '')

T = D['totals']
curve = D['curveB']
pay = D.get('payback_day')

# 预测：只用 D0–D7 的实测累计 ROI 拟合 Hill 饱和曲线 R(d) = A·(d+1)^p / ((d+1)^p + c)，外推到 D30
import math
FC_END = 30
BE = 1.3          # 回本线：累计 ROI 130%
_act7 = [q for q in curve if q['d'] <= 7]
_A = _B = _C = _P = None
if len(_act7) >= 3:
    _best = None
    for _pi in range(2, 41):
        _p = _pi / 10.0
        for _ci in range(1, 160):
            _c = _ci / 10.0
            _X = [((q['d'] + 1) ** _p) / (((q['d'] + 1) ** _p) + _c) for q in _act7]
            _num = sum(x * q['roi'] for x, q in zip(_X, _act7))
            _den = sum(x * x for x in _X)
            if _den <= 0:
                continue
            _a = _num / _den
            _sse = sum((_a * x - q['roi']) ** 2 for x, q in zip(_X, _act7))
            if _best is None or _sse < _best[0]:
                _best = (_sse, _a, _p, _c)
    if _best:
        _, _A, _P, _C = _best

spend = T['spend']
def _hill(d):
    x = (d + 1) ** _P
    return _A * x / (x + _C)

if _A is not None:
    fc = [{'d': d, 'roi': max(0.0, _hill(d)), 'rev': max(0.0, _hill(d)) * spend} for d in range(0, FC_END + 1)]
else:
    fc = [{'d': q['d'], 'roi': q['roi'], 'rev': q['rev']} for q in curve]

_last_act = curve[-1]
payback = next((f['d'] for f in fc if f['roi'] >= BE), None)
D['forecast'] = fc
D['payback_day'] = payback
D['fit_info'] = {
    'model': 'hill', 'fit_from': 0, 'fit_to': min(7, _last_act['d']), 'end': FC_END,
    'p': _P, 'c': _C, 'asym': round(_A, 4) if _A is not None else None,
    'pred_at_last': round(_hill(_last_act['d']), 4) if _A is not None else None,
    'actual_at_last': round(_last_act['roi'], 4),
    'err_pp': round((_hill(_last_act['d']) - _last_act['roi']) * 100, 1) if _A is not None else None,
    'pred_d30': round(fc[-1]['roi'], 4),
}

CHART1_JS = r'''/* ---------- 图1 累计 ROI：真实 vs 预测 ---------- */
(function(){
  const svg=document.getElementById('c1'), W=1000,H=420,pad={l:56,r:132,t:26,b:40};
  const act=D.curveB, fc=D.forecast||[], fd=D.forecast_doc||[];
  const maxD=fc.length?fc[fc.length-1].d:Math.max(...act.map(a=>a.d));
  const _peak=Math.max(...act.map(a=>a.roi), ...(fc.length?fc.map(c=>c.roi):[0]), ...(fd.length?fd.map(c=>c.roi):[0]));
  const yMax=Math.max(1.5, Math.min(2.5, Math.ceil(_peak*1.18*20)/20));
  const X=d=>pad.l+(d/maxD)*(W-pad.l-pad.r);
  const Y=v=>H-pad.b-(Math.min(v,yMax)/yMax)*(H-pad.t-pad.b);
  for(let v=0;v<=yMax+1e-9;v+=0.25){
    svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:'#ececf0'}));
    const t=mk('text',{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }
  svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:'#d0342c','stroke-opacity':.55,'stroke-width':1.5,'stroke-dasharray':'6 4'}));
  const rl=mk('text',{x:W-pad.r+4,y:Y(1.3)+4,'font-size':11,fill:'#d0342c','font-weight':600});rl.textContent='回本线 130%';svg.appendChild(rl);
  const dp=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  // 预测（橙虚线 = Hill 拟合，D0–D30）
  if(fc.length){
    svg.appendChild(mk('path',{d:dp(fc.map(c=>[X(c.d),Y(c.roi)])),fill:'none',stroke:'#c77700','stroke-width':2.2,'stroke-dasharray':'7 5','stroke-opacity':.9}));
  }
  // 预测（紫虚线 = 文档法：留存幂函数 × ARPDAU 滚动，D0–D30）
  if(fd.length){
    svg.appendChild(mk('path',{d:dp(fd.map(c=>[X(c.d),Y(c.roi)])),fill:'none',stroke:'#9b30d9','stroke-width':2.4,'stroke-dasharray':'9 4 2 4','stroke-opacity':.95}));
  }
  // 真实（蓝实线，D0–Dmax_actual）
  const a=act.map(c=>[X(c.d),Y(c.roi)]);
  svg.appendChild(mk('path',{d:dp(a),fill:'none',stroke:'#0071e3','stroke-width':2.8,'stroke-linecap':'round'}));
  const last=act[act.length-1];
  svg.appendChild(mk('path',{d:dp(a)+` L${X(last.d)},${Y(0)} L${X(0)},${Y(0)} Z`,fill:'#0071e3','fill-opacity':.06}));
  // x 轴
  const step=maxD>20?5:2;
  for(let d=0;d<=maxD;d+=step){
    const t=mk('text',{x:X(d),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:d<=last.d?'#86868b':'#c7c7cc'});
    t.textContent='D'+d;svg.appendChild(t);
  }
  // 真实末点 + 边注
  svg.appendChild(mk('circle',{cx:X(last.d),cy:Y(last.roi),r:4.2,fill:'#0071e3'}));
  const l1=mk('text',{x:X(last.d)+10,y:Y(last.roi)-6,'font-size':13,fill:'#0071e3','font-weight':700});
  l1.textContent='真实 '+pct(last.roi);svg.appendChild(l1);
  const l2=mk('text',{x:X(last.d)+10,y:Y(last.roi)+11,'font-size':11,fill:'#86868b'});
  l2.textContent='D'+last.d+' · '+(D.totals.spend*1.3-last.rev>=0?'距回本线差 '+usd(D.totals.spend*1.3-last.rev):'超回本线 +'+usd(last.rev-D.totals.spend*1.3));
  svg.appendChild(l2);
  // 预测终值（D30）
  if(fc.length){
    const fe=fc[fc.length-1];
    svg.appendChild(mk('circle',{cx:X(fe.d),cy:Y(fe.roi),r:3.6,fill:'#fff',stroke:'#c77700','stroke-width':2}));
    const t2=mk('text',{x:X(fe.d)-6,y:Y(fe.roi)+20,'text-anchor':'end','font-size':12,fill:'#c77700','font-weight':700});
    t2.textContent='D'+fe.d+' AI预测 '+pct(fe.roi);svg.appendChild(t2);
  }
  // 文档法终值（D30）
  if(fd.length){
    const de=fd[fd.length-1];
    svg.appendChild(mk('circle',{cx:X(de.d),cy:Y(de.roi),r:3.6,fill:'#fff',stroke:'#9b30d9','stroke-width':2}));
    const t3=mk('text',{x:X(de.d)-6,y:Y(de.roi)-12,'text-anchor':'end','font-size':12,fill:'#9b30d9','font-weight':700});
    t3.textContent='D'+de.d+' 数分文档预测 '+pct(de.roi);svg.appendChild(t3);
  }
  // 图例
  const lg=mk('g',{});
  lg.appendChild(mk('line',{x1:pad.l+6,y1:14,x2:pad.l+34,y2:14,stroke:'#0071e3','stroke-width':2.8}));
  const t4=mk('text',{x:pad.l+40,y:18,'font-size':11.5,fill:'#6e6e73'});t4.textContent='每日真实累计 ROI';lg.appendChild(t4);
  lg.appendChild(mk('line',{x1:pad.l+196,y1:14,x2:pad.l+224,y2:14,stroke:'#c77700','stroke-width':2.2,'stroke-dasharray':'7 5'}));
  const t5=mk('text',{x:pad.l+230,y:18,'font-size':11.5,fill:'#6e6e73'});t5.textContent='AI预测';lg.appendChild(t5);
  lg.appendChild(mk('line',{x1:pad.l+416,y1:14,x2:pad.l+444,y2:14,stroke:'#9b30d9','stroke-width':2.4,'stroke-dasharray':'9 4 2 4'}));
  const t6=mk('text',{x:pad.l+450,y:18,'font-size':11.5,fill:'#6e6e73'});t6.textContent='数分文档预测';lg.appendChild(t6);
  svg.appendChild(lg);
})();

'''

html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>千倍返還 · 海外测试复盘{SUF}</title>
<style>
:root{{--ink:#1d1d1f;--ink2:#6e6e73;--ink3:#86868b;--line:#e5e5ea;--bg:#fff;--soft:#f5f5f7;
--blue:#0071e3;--green:#1d9d5a;--orange:#c77700;--red:#d0342c}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"SF Pro SC","PingFang SC","Helvetica Neue",Arial,sans-serif;
color:var(--ink);background:var(--bg);-webkit-font-smoothing:antialiased;line-height:1.5}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 28px}}
header{{padding:34px 0 10px}}
.brand{{font-size:13px;color:var(--ink3);letter-spacing:.04em}}
h1{{font-size:clamp(28px,4vw,44px);letter-spacing:-.03em;margin:10px 0 8px;font-weight:700}}
.sub{{font-size:13.5px;color:var(--ink2)}}
section{{padding:44px 0;border-top:1px solid var(--line)}}
h2{{font-size:clamp(20px,2.6vw,28px);letter-spacing:-.02em;margin:0 0 6px;font-weight:700}}
.lead{{font-size:13.5px;color:var(--ink2);margin:0 0 26px}}
.cards{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}
@media(min-width:760px){{.cards{{grid-template-columns:repeat(8,minmax(0,1fr))}}}}
.card{{background:#fff;border:1px solid var(--line);border-radius:13px;padding:16px 14px;box-shadow:0 1px 2px rgba(0,0,0,.04)}}
.card .lab{{font-size:11.5px;color:var(--ink2);margin-bottom:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}

.card .val{{font-size:clamp(19px,2vw,25px);font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;white-space:nowrap}}
.card .sub2{{font-size:12px;color:var(--ink3);margin-top:8px}}
.ok{{color:var(--green)}} .warn{{color:var(--red)}} .mid{{color:var(--orange)}}
.funnel{{display:flex;flex-direction:column;gap:10px;margin-top:10px}}
.fstep{{display:flex;align-items:center;gap:14px}}
.fbar{{height:34px;border-radius:8px;background:var(--blue);opacity:.9}}
.fmeta{{font-size:13px;color:var(--ink2);white-space:nowrap;font-variant-numeric:tabular-nums}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}}
th{{text-align:right;font-weight:500;color:var(--ink2);font-size:12px;padding:10px 8px;border-bottom:1px solid var(--line)}}
th:first-child,td:first-child{{text-align:left}}
td{{text-align:right;padding:11px 8px;border-bottom:1px solid var(--line)}}
.concl{{display:grid;gap:14px;margin-top:8px}}
.cbox{{border-left:3px solid var(--blue);padding:2px 0 2px 16px}}
.cbox b{{font-weight:650}}
.tip{{position:fixed;pointer-events:none;background:#1d1d1f;color:#fff;font-size:12px;
padding:8px 11px;border-radius:9px;opacity:0;transition:opacity .1s;z-index:99;line-height:1.6;
white-space:nowrap;box-shadow:0 8px 24px rgba(0,0,0,.25);font-variant-numeric:tabular-nums}}
.tip b{{font-weight:600}}
.note{{font-size:12px;color:var(--ink3);margin-top:18px;line-height:1.7}}
svg{{width:100%;display:block;overflow:hidden}}
footer{{padding:40px 0 60px;color:var(--ink3);font-size:12px;border-top:1px solid var(--line)}}
</style></head><body>
<div class="wrap">
<header>
  <div class="brand">千倍返還 · 弟子冒險我變強 ｜ com.prismacloud.momo.tc</div>
  <h1>海外测试复盘{SUF}</h1>
  <div class="sub">港澳台 · Facebook Ads · 投放 {str(D['meta'].get('spend_from') or D['meta']['inst_from'])[5:].replace('-','.')}–{str(D['meta'].get('spend_to') or D['meta']['inst_to'])[5:].replace('-','.')} · 数据截至 {D['meta']['data_to'][5:].replace('-','.')} · 花费 ${T['spend']:,.0f}</div>
</header>

<section>
  <div class="cards">
    <div class="card"><div class="lab">总花费</div><div class="val">${T['spend']:,.0f}</div></div>
    <div class="card"><div class="lab">充值回收</div><div class="val">${T['iap']:,.0f}</div></div>
    <div class="card"><div class="lab">广告回收</div><div class="val">${T['adrev']:,.0f}</div></div>
    <div class="card"><div class="lab">广告新增（AF）</div><div class="val">{T['inst_af_paid']:,}</div></div>
    <div class="card"><div class="lab">CPI · purchase</div><div class="val">${T.get('cpi_purchase',0):.2f}</div></div>
    <div class="card"><div class="lab">CPI · install</div><div class="val">{('$%.2f' % T['cpi_install']) if T.get('inst_install') else '—'}</div></div>
    <div class="card"><div class="lab">付费率</div><div class="val">{T.get('pay_rate_unique',0)*100:.1f}%</div></div>
    <div class="card"><div class="lab">累计 ROI（D{curve[-1]['d']}）</div>
      <div class="val {'ok' if curve[-1]['roi']>=BE else 'mid'}">{curve[-1]['roi']*100:.1f}%</div>
      <div class="sub">{('超 130%% 回本线 +$%.0f' % (T['total']-T['spend']*BE)) if T['total']>=T['spend']*BE else ('距 130%% 回本线还差 $%.0f' % (T['spend']*BE-T['total']))}</div>
</section>

<section>
  <h2>累计 ROI 曲线</h2>
  <p class="lead">横轴＝安装后第几天。蓝实线＝每日真实累计 ROI（到 D{curve[-1]['d']}）；橙虚线＝AI预测；紫点划线＝数分文档预测。两条预测都只用 D0–D7、外推到 D30。红线是 130% 回本线。</p>
  <svg id="c1" viewBox="0 0 1000 420" preserveAspectRatio="none"></svg>
</section>

<section>
  <h2>每个安装日的累计 ROI</h2>
  <p class="lead">每条线是一个安装日 cohort，各自只画到自己跑到的天数。看的是"越晚进来的用户，回收快不快"。</p>
  <svg id="c2" viewBox="0 0 1000 400" preserveAspectRatio="none"></svg>
</section>

<section>
  <h2>purchase 计划的累计 ROI</h2>
  <p class="lead">只算按付费优化的那批计划（占总花费 86%），同样按安装日拆开。日报里 D7 那列还是空的，所以只画到各自跑到的天。</p>
  <svg id="c2b" viewBox="0 0 1000 400" preserveAspectRatio="none"></svg>
</section>

<section>
  <h2>逐日投放表现</h2>
  <p class="lead">柱子＝当天花费，折线＝CPI 和付费率。看的是"钱花得越多，用户是不是越差"。</p>
  <svg id="c3" viewBox="0 0 1000 400" preserveAspectRatio="none"></svg>
</section>

<section>
  <h2>逐日明细</h2>
  <p class="lead">上面那张图的具体数字，横向看每天的量、成本、质量。</p>
  <table>
    <thead><tr><th>安装日</th><th>花费</th><th>广告新增</th><th>CPI</th><th>付费率</th><th>付费设备</th><th>累计 ROI（至 {D['meta']['data_to'][5:]}）</th></tr></thead>
    <tbody id="dtab"></tbody>
  </table>
</section>

<section>
  <h2>两种投放行为对比</h2>
  <p class="lead">两条线是两种计划各自的累计 ROI（分母是自己的花费）。同一批素材、同一地区，差距拉到 3 倍。</p>
  <svg id="c4" viewBox="0 0 1000 380" preserveAspectRatio="none"></svg>
</section>

<footer>数据来源：FB 后台（千倍日报1215.xlsx）＋ AppsFlyer API（安装 / 注册 / 充值）　｜　千倍返還 · 海外测试复盘　｜　生成于 {D['meta']['data_to']}</footer>
</div>

<div class="tip" id="tip"></div>

<script>
const D = {json.dumps(D, ensure_ascii=False)};
window.D = D;
const NS='http://www.w3.org/2000/svg';
const mk=(t,a)=>{{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;}};
const usd=n=>'$'+Math.round(n).toLocaleString('en-US');
const pct=n=>(n*100).toFixed(1).replace('.0','')+'%';


/*__CHART1__*/
/* ---------- 图2 cohort ---------- */
(function(){{
  const svg=document.getElementById('c2'), W=1000,H=400,pad={{l:56,r:168,t:22,b:40}};
  const cs=D.cohorts, maxD=Math.max(...cs.map(c=>c.max_day)), yMax=1.6;
  const X=d=>pad.l+(d/maxD)*(W-pad.l-pad.r);
  const Y=v=>H-pad.b-(Math.min(v,yMax)/yMax)*(H-pad.t-pad.b);
  for(let v=0;v<=yMax+1e-9;v+=0.5){{
    svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:'#ececf0'}}));
    const t=mk('text',{{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'}});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }}
  svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:'#d0342c','stroke-opacity':.5,'stroke-width':1.4,'stroke-dasharray':'6 4'}}));
  const rl2=mk('text',{{x:pad.l+4,y:Y(1.3)-7,'font-size':11,fill:'#d0342c','font-weight':600}});rl2.textContent='回本线 130%';svg.appendChild(rl2);
  for(let d=0;d<=maxD;d++){{const t=mk('text',{{x:X(d),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'}});t.textContent='D'+d;svg.appendChild(t);}}
  const pal=['#0071e3','#1d9d5a','#c77700','#d0342c','#5e5ce6','#00a3a3'];
  const dp=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  const ends=[];
  cs.forEach((c,i)=>{{
    const pts=c.roi.map((v,d)=>[X(d),Y(v)]);
    svg.appendChild(mk('path',{{d:dp(pts),fill:'none',stroke:pal[i%pal.length],'stroke-width':2.2,'stroke-linecap':'round'}}));
    const lv=pts[pts.length-1];
    svg.appendChild(mk('circle',{{cx:lv[0],cy:lv[1],r:3,fill:pal[i%pal.length]}}));
    ends.push({{y:lv[1],x:lv[0],t:c.date+' · D'+c.max_day+'  '+pct(c.roi[c.roi.length-1]),c:pal[i%pal.length]}});
  }});
  ends.sort((a,b)=>a.y-b.y); let prev=-1e9;
  ends.forEach(e=>{{ let y=Math.max(e.y,prev+17); prev=y;
    const t=mk('text',{{x:W-pad.r+6,y:y+4,'font-size':12,fill:e.c,'font-weight':600}});t.textContent=e.t;svg.appendChild(t); }});
}})();

/* ---------- 图2b purchase cohort ---------- */
(function(){{
  const svg=document.getElementById('c2b');
  const cs=(D.purchase_cohorts||[]);
  if(!svg||!cs.length) return;
  const W=1000,H=400,pad={{l:56,r:168,t:22,b:40}};
  const maxD=Math.max(...cs.map(c=>c.max_day)), yMax=1.6;
  const X=d=>pad.l+(d/maxD)*(W-pad.l-pad.r);
  const Y=v=>H-pad.b-(Math.min(v,yMax)/yMax)*(H-pad.t-pad.b);
  for(let v=0;v<=yMax+1e-9;v+=0.4){{
    svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:'#ececf0'}}));
    const t=mk('text',{{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'}});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }}
  svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:'#d0342c','stroke-opacity':.5,'stroke-width':1.4,'stroke-dasharray':'6 4'}}));
  const rl2=mk('text',{{x:pad.l+4,y:Y(1.3)-7,'font-size':11,fill:'#d0342c','font-weight':600}});rl2.textContent='回本线 130%';svg.appendChild(rl2);
  for(let d=0;d<=maxD;d++){{const t=mk('text',{{x:X(d),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'}});t.textContent='D'+d;svg.appendChild(t);}}
  const pal=['#0071e3','#1d9d5a','#c77700','#d0342c','#5e5ce6','#00a3a3'];
  const dp=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  const ends=[];
  cs.forEach((c,i)=>{{
    const pts=c.roi.map((v,d)=>[X(d),Y(v)]);
    svg.appendChild(mk('path',{{d:dp(pts),fill:'none',stroke:pal[i%pal.length],'stroke-width':2.2,'stroke-linecap':'round'}}));
    const lv=pts[pts.length-1];
    svg.appendChild(mk('circle',{{cx:lv[0],cy:lv[1],r:3,fill:pal[i%pal.length]}}));
    ends.push({{y:lv[1],t:c.date+' · D'+c.max_day+'  '+pct(c.roi[c.roi.length-1]),c:pal[i%pal.length]}});
  }});
  ends.sort((a,b)=>a.y-b.y); let prev=-1e9;
  ends.forEach(e=>{{ let y=Math.max(e.y,prev+17); prev=y;
    const t=mk('text',{{x:W-pad.r+6,y:y+4,'font-size':12,fill:e.c,'font-weight':600}});t.textContent=e.t;svg.appendChild(t); }});
}})();

/* ---------- 图3 每日花费 + CPI/付费率 ---------- */
(function(){{
  const svg=document.getElementById('c3'), W=1000,H=400,pad={{l:56,r:120,t:22,b:44}};
  const ds=D.daily, n=ds.length;
  const maxSpend=Math.max(...ds.map(d=>d.spend))*1.15;
  const X=i=>pad.l+(i+0.5)*((W-pad.l-pad.r)/n);
  const bw=(W-pad.l-pad.r)/n*0.46;
  const Ys=v=>H-pad.b-(v/maxSpend)*(H-pad.t-pad.b);
  const maxCpi=Math.max(...ds.map(d=>d.cpi_paid||0))*1.25;
  const maxPay=Math.max(...ds.map(d=>(d.pay_rate_paid||0)*100))*1.3;
  const Yc=v=>H-pad.b-(v/maxCpi)*(H-pad.t-pad.b);
  const Yp=v=>H-pad.b-(v/maxPay)*(H-pad.t-pad.b);
  for(let v=0;v<=maxSpend;v+=500){{
    svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Ys(v),y2:Ys(v),stroke:'#ececf0'}}));
    const t=mk('text',{{x:pad.l-12,y:Ys(v)+4,'text-anchor':'end','font-size':11,fill:'#86868b'}});t.textContent='$'+v;svg.appendChild(t);
  }}
  ds.forEach((d,i)=>{{
    svg.appendChild(mk('rect',{{x:X(i)-bw/2,y:Ys(d.spend),width:bw,height:H-pad.b-Ys(d.spend),rx:5,fill:'#dbe9fb'}}));
    const t=mk('text',{{x:X(i),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'}});t.textContent=d.date.slice(5);svg.appendChild(t);
    const t2=mk('text',{{x:X(i),y:Ys(d.spend)-7,'text-anchor':'middle','font-size':11,fill:'#6e6e73'}});t2.textContent='$'+Math.round(d.spend);svg.appendChild(t2);
  }});
  const dp=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  const cpi=ds.map((d,i)=>[X(i),Yc(d.cpi_paid||0)]);
  const pr=ds.map((d,i)=>[X(i),Yp((d.pay_rate_paid||0)*100)]);
  svg.appendChild(mk('path',{{d:dp(cpi),fill:'none',stroke:'#c77700','stroke-width':2.4}}));
  svg.appendChild(mk('path',{{d:dp(pr),fill:'none',stroke:'#1d9d5a','stroke-width':2.4}}));
  cpi.forEach(p=>svg.appendChild(mk('circle',{{cx:p[0],cy:p[1],r:3,fill:'#c77700'}})));
  pr.forEach(p=>svg.appendChild(mk('circle',{{cx:p[0],cy:p[1],r:3,fill:'#1d9d5a'}})));
  const lg=mk('text',{{x:W-pad.r+12,y:pad.t+8,'font-size':11.5,fill:'#c77700','font-weight':600}});lg.textContent='CPI 0–$'+maxCpi.toFixed(1);svg.appendChild(lg);
  const lg2=mk('text',{{x:W-pad.r+12,y:pad.t+26,'font-size':11.5,fill:'#1d9d5a','font-weight':600}});lg2.textContent='付费率 0–'+maxPay.toFixed(0)+'%';svg.appendChild(lg2);
}})();

/* ---------- 逐日明细表 ---------- */
(function(){{
  const tb=document.getElementById('dtab');
  const cmap={{}};
  (D.cohorts||[]).forEach(c=>{{ cmap[c.date]=c.roi[c.roi.length-1]; }});
  D.daily.forEach(d=>{{
    const tr=document.createElement('tr');
    const d0=cmap[d.date.slice(5)]||0;
    tr.innerHTML=`<td>${{d.date.slice(5)}}</td><td>${{d.spend>0?'$'+d.spend.toLocaleString('en-US',{{minimumFractionDigits:2,maximumFractionDigits:2}}):'$0'}}</td>
      <td>${{d.inst_paid}}</td><td>${{d.spend>0?'$'+(d.cpi_paid||0).toFixed(2):'—'}}</td>
      <td>${{((d.pay_rate_paid||0)*100).toFixed(1)}}%</td><td>${{d.payers}}</td>
      <td class="${{d0>=1.3?'ok':(d0>=0.65?'mid':'warn')}}">${{(d0*100).toFixed(1)}}%</td>`;
    tb.appendChild(tr);
  }});
}})();

/* ---------- 图4 两种投放行为：累计 ROI ---------- */
(function(){{
  const svg=document.getElementById('c4');
  const C=D.behavior_curves||{{}};
  if(!svg||!C.install||!C.purchase) return;
  const W=1000,H=380,pad={{l:56,r:150,t:26,b:40}}, maxD=Math.max(...Object.values(C).flat().map(p=>p.d)), yMax=1.15;
  const X=d=>pad.l+(d/maxD)*(W-pad.l-pad.r);
  const Y=v=>H-pad.b-(Math.min(v,yMax)/yMax)*(H-pad.t-pad.b);
  for(let v=0;v<=yMax+1e-9;v+=0.25){{
    svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:'#ececf0'}}));
    const t=mk('text',{{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'}});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }}
  svg.appendChild(mk('line',{{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:'#d0342c','stroke-opacity':.55,'stroke-width':1.5,'stroke-dasharray':'6 4'}}));
  const rl=mk('text',{{x:pad.l+4,y:Y(1.3)-7,'font-size':11,fill:'#d0342c','font-weight':600}});
  rl.textContent='回本线 130%';svg.appendChild(rl);
  for(let d=0;d<=maxD;d++){{
    const t=mk('text',{{x:X(d),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'}});
    t.textContent='D'+d;svg.appendChild(t);
  }}
  const dp=p=>p.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  const series=[
    {{k:'purchase',color:'#0071e3',name:'purchase 计划'}},
    {{k:'install', color:'#c77700',name:'install 计划'}}
  ];
  const ends=[];
  series.forEach(s=>{{
    const arr=C[s.k]||[];
    const pts=arr.map(p=>[X(p.d),Y(p.roi)]);
    if(pts.length<2) return;
    svg.appendChild(mk('path',{{d:dp(pts),fill:'none',stroke:s.color,'stroke-width':2.6,'stroke-linecap':'round'}}));
    const lv=pts[pts.length-1];
    svg.appendChild(mk('circle',{{cx:lv[0],cy:lv[1],r:4,fill:s.color}}));
    ends.push({{y:lv[1],t:s.name+'  '+(arr[arr.length-1].roi*100).toFixed(1)+'%',c:s.color}});
  }});
  ends.sort((a,b)=>a.y-b.y); let prev=-1e9;
  ends.forEach(e=>{{
    let y=Math.max(e.y,prev+18); prev=y;
    const t=mk('text',{{x:W-pad.r+10,y:y+4,'font-size':12.5,fill:e.c,'font-weight':600}});
    t.textContent=e.t;svg.appendChild(t);
  }});
}})();
</script>
<script src="producer_hover.js"></script>
</body></html>"""

_hover = open(os.path.join(BASE, 'dashboard/producer_hover.js'), encoding='utf-8').read()
html = html.replace('<script src="producer_hover.js"></script>', '<script>\n' + _hover + '\n</script>')
html = html.replace('/*__CHART1__*/', CHART1_JS)
open(OUT, 'w', encoding='utf-8').write(html)
print('WROTE', OUT, len(html), 'bytes', '| 悬停脚本已内联:', 'mousemove' in html)
print('回本日:', payback, '| ARPU', D.get('arpu'), '| ARPPU', D.get('arppu'))
