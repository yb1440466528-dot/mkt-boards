# -*- coding: utf-8 -*-
"""TOP10 素材 · 按「安装后天数 Dn」的累计 ROI（与排行榜口径完全一致）。

口径：
  spend    = 素材表（Meta）
  收入总额 = material_analysis.json 的 iap(群组报表充值) + adrev(原始广告收入)  ← 与排行榜一致
  日形态   = 原始事件（af_purchase / af_ad_impression）按 Dn 的分布
  Dmax 值  = 直接用收入总额（保证趋势图终点 = 排行榜 ROI）
  预测     = 最近 3 个完整日日均增量 × 0.7，线性外推到 D15
"""
import csv, json, os, collections, datetime, argparse

BASE = os.path.expanduser('~/appsflyer')
import glob as _glob
INST_FROM = os.environ.get('CF_INST_FROM', '2026-12-07')
_c = sorted(_glob.glob(os.path.join(BASE, f'af_data/raw/com.prismacloud.momo.tc_in_app_events_report_{INST_FROM}_*.csv')),
            key=os.path.getmtime)
RAW = _c[-1] if _c else ''
_raw_to = os.path.basename(RAW).rsplit('_', 1)[-1].replace('.csv', '') if RAW else '2026-12-15'
INST_TO = os.environ.get('CF_INST_TO') or _raw_to   # 安装区间：起点 ~ 终点（可固定）
EVENT_TO = _raw_to
ANA = os.path.join(BASE, 'af_data/material/material_analysis.json')
OUT = os.path.join(BASE, 'af_data/material/roi_cohort_top10.json')

FC_TO = 15

ap = argparse.ArgumentParser()
ap.add_argument('--top', type=int, default=10)
A = ap.parse_args()


def norm(s):
    s = (s or '').strip().lower()
    for ext in ('.mp4', '.jpg', '.jpeg', '.png', '.mov'):
        if s.endswith(ext):
            s = s[:-len(ext)]
    return s.replace(' ', '')


def day(s):
    return datetime.date.fromisoformat(s[:10])


# ---------- 1. 排行榜口径（按名字合并重复行） ----------
ana = json.load(open(ANA, encoding='utf-8'))
agg = {}
for r in ana['rows']:
    if (r.get('spend') or 0) <= 0:
        continue
    k = norm(r['name'])
    if k in agg:
        agg[k]['spend'] += r['spend']
        agg[k]['iap'] += r.get('iap') or 0
        agg[k]['adrev'] += r.get('adrev') or 0
    else:
        agg[k] = {'name': r['name'], 'kind': r.get('kind'), 'spend': r['spend'],
                  'iap': r.get('iap') or 0, 'adrev': r.get('adrev') or 0}
top = sorted(agg.values(), key=lambda r: -r['spend'])[:A.top]

# ---------- 2. 原始事件的逐日形态 ----------
MAXD = (day(EVENT_TO) - day(INST_FROM)).days
pur = collections.defaultdict(lambda: collections.defaultdict(float))
adv = collections.defaultdict(lambda: collections.defaultdict(float))

with open(RAW, encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        if (r.get('Media Source') or '') != 'Facebook Ads':
            continue
        it = (r.get('Install Time') or '')[:10]
        if not (INST_FROM <= it <= INST_TO):
            continue
        ad = norm(r.get('Ad'))
        if not ad or ad == 'none':
            continue
        try:
            n = (day(r.get('Event Time')) - day(it)).days
        except Exception:
            continue
        if n < 0 or n > MAXD:
            continue
        ev = r.get('Event Name')
        if ev == 'af_purchase':
            v = (r.get('Event Revenue USD') or '').strip()
            if v:
                pur[ad][n] += float(v)
        elif ev == 'af_ad_impression':
            try:
                adv[ad][n] += float(json.loads(r.get('Event Value') or '{}').get('eventRevenue') or 0)
            except Exception:
                pass

days_idx = list(range(0, MAXD + 1))


def forecast_roi(daily, spend, maxd, fc_to):
    """最近 3 个完整日的日均增量 × 0.7 线性外推，返回 D+1..fc_to 的 ROI 列表。"""
    cum = 0.0
    cum_by = []
    for d in days_idx:
        cum += daily.get(d, 0.0)
        cum_by.append(cum)
    end = max(maxd - 1, 0)          # 末日只有部分 cohort，跳过
    start = max(end - 2, 0)
    span = max(end - start, 1)
    step = max((cum_by[end] - cum_by[start]) / span, 0.0) * 0.7
    out, base = [], cum_by[-1]
    cur = base / spend
    for i in range(1, fc_to - maxd + 1):
        out.append(round(max((base + step * i) / spend, cur), 4))
    return out


mats = []
for t in top:
    k = norm(t['name'])
    raw_daily = {n: pur[k].get(n, 0.0) + adv[k].get(n, 0.0) for n in days_idx}
    raw_total = sum(raw_daily.values())
    target = t['iap'] + t['adrev']          # 与排行榜一致
    factor = (target / raw_total) if raw_total > 1e-6 else 0.0

    cum_rev = cum_p = cum_a = 0.0
    series = []
    for n in days_idx:
        day_raw = raw_daily[n]
        day_tot = day_raw * factor if factor else (target / len(days_idx))
        dp, da = pur[k].get(n, 0.0), adv[k].get(n, 0.0)
        base = dp + da
        if base > 1e-9:
            cum_p += day_tot * dp / base
            cum_a += day_tot * da / base
        else:
            share_p = (t['iap'] / target) if target else 0
            cum_p += day_tot * share_p
            cum_a += day_tot * (1 - share_p)
        cum_rev += day_tot
        series.append({'d': n, 'iap': round(cum_p, 2), 'adrev': round(cum_a, 2),
                       'rev': round(cum_rev, 2), 'roi': round(cum_rev / t['spend'], 4)})

    scaled_daily = {n: (raw_daily[n] * factor if factor else target / len(days_idx)) for n in days_idx}
    mats.append({'name': t['name'], 'kind': t['kind'], 'spend': round(t['spend'], 2),
                 'series': series,
                 'forecast_roi': forecast_roi(scaled_daily, t['spend'], MAXD, FC_TO),
                 'roi_now': series[-1]['roi'],
                 'iap_total': round(t['iap'], 2), 'adrev_total': round(t['adrev'], 2)})

tot_spend = sum(m['spend'] for m in mats)
port = []
port_daily = {n: sum((pur[norm(m['name'])].get(n, 0.0) + adv[norm(m['name'])].get(n, 0.0)) for m in top) for n in days_idx}
pfactor = (sum(m['iap_total'] + m['adrev_total'] for m in mats) / sum(port_daily.values())
           if sum(port_daily.values()) > 1e-6 else 0)
cum = 0.0
for n in days_idx:
    cum += port_daily[n] * pfactor if pfactor else 0
    port.append({'d': n, 'rev': round(cum, 2), 'roi': round(cum / tot_spend, 4)})
port_fc = forecast_roi({n: port_daily[n] * (pfactor or 1) for n in days_idx}, tot_spend, MAXD, FC_TO)

# ---------- 首日 ROI 预测：用组合的成熟度倍数 ----------
port_full = [p['roi'] for p in port] + list(port_fc)          # D0..D15
base0 = port_full[0] if port_full[0] else 1
mult = [r / base0 for r in port_full]

# 用本批素材做线性标定：Dmax_roi = A * D0_roi + B（比固定倍数准得多）
_ok = [m for m in mats if m['roi_now'] <= 1.25]
xs = [m['series'][0]['roi'] for m in _ok]
ys = [m['roi_now'] for m in _ok]
_n = len(xs)
_mx, _my = sum(xs) / _n, sum(ys) / _n
_den = sum((x - _mx) ** 2 for x in xs)
A = (sum((x - _mx) * (y - _my) for x, y in zip(xs, ys)) / _den) if _den else 0
B = _my - A * _mx
ratio = [k / mult[MAXD] for k in mult]        # 曲线形状（以 Dmax 归一）

for m in mats:
    d0 = m['series'][0]['roi']
    m['roi_d0'] = round(d0, 4)
    final = max(A * d0 + B, d0)               # 标定出的 Dmax ROI，且不低于首日
    curve, prev = [], 0.0
    for i, k in enumerate(ratio):
        v = final * k
        v = max(v, prev)                      # 只增不减
        prev = v
        curve.append(round(v, 4))
    m['pred_final'] = round(final, 4)
    m['pred_from_d0'] = curve
    m['pred_err_d8'] = round(curve[MAXD] - m['roi_now'], 4)

out = {
    'meta': {
        'inst_from': INST_FROM, 'inst_to': INST_TO, 'event_to': EVENT_TO,
        'max_d': MAXD, 'fc_to': FC_TO, 'days': days_idx,
        'fc_days': list(range(MAXD + 1, FC_TO + 1)),
        'tot_spend': round(tot_spend, 2),
        'mult': [round(k, 4) for k in mult],
        'calib': {'A': round(A, 4), 'B': round(B, 4)},
        'note': '收入总额取自排行榜口径（群组报表充值 + 原始广告收入），逐日形态取自原始事件按 Dn 分布；Dmax = 排行榜 ROI。',
    },
    'portfolio': port, 'portfolio_fc': port_fc,
    'materials': sorted(mats, key=lambda x: -x['spend']),
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print(f'花费 ${tot_spend:,.0f}')
print('D    累计收入      ROI')
for p in port:
    print(f'D{p["d"]}  {p["rev"]:10,.2f}   {p["roi"]*100:5.1f}%')
print(f'预测 D{MAXD+1}–D{FC_TO}:', [f'{v*100:.0f}%' for v in port_fc])
print('\n一致性检查（趋势 D8 vs 排行榜）：')
for m in out['materials'][:10]:
    b = agg[norm(m['name'])]
    board_roi = (b['iap'] + b['adrev']) / b['spend'] if b['spend'] else 0
    print(f'  {m["name"][:34]:36s} 排行 {board_roi*100:5.1f}%  趋势 {m["roi_now"]*100:5.1f}%  '
          f'{"✓" if abs(board_roi - m["roi_now"]) < 0.002 else "✗"}')
