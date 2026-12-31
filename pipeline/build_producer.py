# -*- coding: utf-8 -*-
"""用 AF 数据重建制作人复盘页的数据（不依赖 Excel），供本地和 GitHub Actions 共用。

输入：
  af_data/material/producer_consts.json      花费 / 付费设备（固定快照，来自 Meta 素材表与日报）
  af_data/material/af_cohort_window.csv      AF 群组报表：安装 12.07–12.12，Revenue D0–D9
  af_data/material/af_inst_by_source_date.csv AF 安装：媒体来源 × 日期
  af_data/raw/<最新>.csv                      AF 原始事件（逐日形态、广告回收、购买用户）
输出：
  af_data/material/producer_data.json
"""
import csv, json, os, glob, collections, datetime

BASE = os.path.expanduser('~/appsflyer')
MAT = os.path.join(BASE, 'af_data/material')
OUT = os.path.join(MAT, 'producer_data.json')
_FR = os.environ.get('CF_INST_FROM', '2026-12-07')


def _latest_raw_to():
    _c = sorted(glob.glob(os.path.join(BASE, f'af_data/raw/com.prismacloud.momo.tc_in_app_events_report_{_FR}_*.csv')),
                key=os.path.getmtime)
    if _c:
        try:
            return datetime.date.fromisoformat(os.path.basename(_c[-1]).rsplit('_', 1)[-1].replace('.csv', ''))
        except Exception:
            pass
    return datetime.date.today()


DATA_TO = _latest_raw_to()                 # 数据截止日：跟最新原始导出走
INST_FROM = _FR
INST_TO = os.environ.get('CF_INST_TO') or DATA_TO.isoformat()   # 安装区间：起点 ~ 终点（可固定）
MAXD = (DATA_TO - datetime.date.fromisoformat(os.environ.get('CF_INST_FROM', '2026-12-07'))).days   # 从首个安装日到数据截止，动态

consts = json.load(open(os.path.join(MAT, 'producer_consts.json'), encoding='utf-8'))
spend_by_day = consts['spend_by_day']
payers_by_day = consts['payers_by_day']
behavior_spend = consts['behavior_spend']
behavior_iap_const = consts['behavior_iap']

spend = sum(spend_by_day.values())
def _payers(d):
    v = payers_by_day.get(d)
    return v if v is not None else len(af_payers.get(d, ()))


def day(s):
    return datetime.date.fromisoformat(s[:10])


# ---------- 1. 群组报表：充值（按 Campaign 拆） ----------
iap_total = 0.0
iap_beh = collections.defaultdict(float)
iap_org = 0.0
def _load_iap(path):
    d = {}
    if not os.path.exists(path):
        return d
    for r in list(csv.reader(open(path, encoding='utf-8-sig')))[1:]:
        if len(r) < 4 or not r[0].strip():
            continue
        k = ((r[2] or '').strip(), (r[3] or '').strip())
        d[k] = d.get(k, 0.0) + float(r[1] or 0)
    return d


# 优先用精确窗口文件；没有就「全量 − tail」相减（与主看板同口径）
_f = os.path.join(MAT, 'af_cohort_window.csv')
if os.path.exists(_f):
    _pairs = _load_iap(_f)
else:
    _all = _load_iap(os.path.join(MAT, 'af_cohort_ad.csv'))
    _tail = _load_iap(os.path.join(MAT, 'af_cohort_ad_tail.csv'))
    _pairs = {k: v - _tail.get(k, 0.0) for k, v in _all.items()}

rows = [[None, rev, ad, camp] for (ad, camp), rev in _pairs.items()]
for r in rows:
    ad, camp, rev = (r[2] or '').strip(), (r[3] or '').strip(), float(r[1] or 0)
    iap_total += rev
    if ad in ('', 'None', 'none'):
        iap_org += rev
    else:
        c = camp.lower()
        iap_beh['purchase' if 'purchase' in c else ('install' if 'install' in c else 'other')] += rev

# ---------- 2. 安装：媒体来源 × 日期 ----------
inst_paid_by_day = {}
_f = os.path.join(MAT, 'af_inst_by_source_date.csv')
if os.path.exists(_f):
    for r in csv.DictReader(open(_f, encoding='utf-8-sig')):
        if (r.get('Media source') or '').strip() != 'Facebook Ads':
            continue
        d = (r.get('Date') or '')[:10]
        inst_paid_by_day[d] = inst_paid_by_day.get(d, 0) + int(float(r.get('Installs appsflyer') or 0))
inst_paid = sum(inst_paid_by_day.values())

# 按计划类型拆分安装数（AF 群组报表，自然量剔除）
inst_beh = collections.Counter()
def _beh_by_ad(path):
    out = collections.Counter()
    if not os.path.exists(path):
        return out
    _rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    if not _rows:
        return out
    _h = _rows[0]
    _ii = next(i for i, h in enumerate(_h) if h.startswith('Installs'))
    _ai = _h.index('Ad'); _ci = _h.index('Campaign')
    for _r in _rows[1:]:
        if len(_r) <= max(_ii, _ai, _ci):
            continue
        if not (_r[_ai] or '').strip():
            continue                      # 无广告名的行（自然量）不计
        _c = (_r[_ci] or '').lower()
        _b = 'purchase' if 'purchase' in _c else ('install' if 'install' in _c else 'other')
        out[((_r[_ai] or '').strip(), _b)] += int(float(_r[_ii] or 0))
    return out

_b_all = _beh_by_ad(os.path.join(MAT, 'af_cohort_ad.csv'))
_b_tail = _beh_by_ad(os.path.join(MAT, 'af_cohort_ad_tail.csv'))   # 安装日超出窗口的部分要减掉
for (_ad, _b), _v in _b_all.items():
    inst_beh[_b] += _v - _b_tail.get((_ad, _b), 0)


# ---------- 3. 原始事件：逐日形态 + 广告回收 ----------
cands = sorted(glob.glob(os.path.join(BASE, f'af_data/raw/com.prismacloud.momo.tc_in_app_events_report_{INST_FROM}_*.csv')),
               key=os.path.getmtime)
RAW = cands[-1]

af_payers = collections.defaultdict(set)
af_payers_ids = set()
pur = collections.defaultdict(float)      # (date, dn)
adv = collections.defaultdict(float)
pur_b = collections.defaultdict(float)    # (beh, date, dn)
adv_b = collections.defaultdict(float)
adv_beh_raw = collections.defaultdict(float)
adv_other = 0.0
pur_beh_raw = collections.defaultdict(float)
pur_all = 0.0
act_by_n = collections.defaultdict(set)

for r in csv.DictReader(open(RAW, encoding='utf-8-sig', newline='')):
    it = (r.get('Install Time') or '')[:10]
    if not (INST_FROM <= it <= INST_TO):
        continue
    try:
        n = (day(r.get('Event Time')) - day(it)).days
    except Exception:
        continue
    if n < 0 or n > MAXD:
        continue
    c = (r.get('Campaign') or '').lower()
    bh = 'purchase' if 'purchase' in c else ('install' if 'install' in c else 'other')
    ev = r.get('Event Name')
    act_by_n[n].add(r.get('AppsFlyer ID') or r.get('Advertising ID') or '')
    if ev == 'af_purchase':
        if (r.get('Media Source') or '') == 'Facebook Ads':
            _uid = r.get('AppsFlyer ID') or r.get('Advertising ID') or ''
            af_payers[it].add(_uid)
            af_payers_ids.add(_uid)
        v = (r.get('Event Revenue USD') or '').strip()
        if not v:
            continue
        val = float(v)
        pur[(it, n)] += val
        pur_b[(bh, it, n)] += val
        pur_beh_raw[bh] += val
        pur_all += val
    elif ev == 'af_ad_impression':
        if (r.get('Media Source') or '') == 'organic':   # 只剔除自然量；restricted 属 AF 归因，计入
            continue
        try:
            val = float(json.loads(r.get('Event Value') or '{}').get('eventRevenue') or 0)
        except Exception:
            continue
        adv[(it, n)] += val
        adv_b[(bh, it, n)] += val
        if bh == 'other':
            adv_other += val
        else:
            adv_beh_raw[bh] += val

# 广告回收（FB Ads 口径，剔除自然量）
adv_fb = sum(v for (bh, d, n), v in adv_b.items())
adv_beh = {'purchase': adv_beh_raw.get('purchase', 0.0), 'install': adv_beh_raw.get('install', 0.0)}
adv_total = sum(adv_beh.values()) + adv_other

scale = iap_total / pur_all if pur_all else 1.0

# 日期序列 = 有花费的 + 有安装的（覆盖到截止日）
dates = sorted(set(spend_by_day) | set(inst_paid_by_day) | {DATA_TO.isoformat()})
payers = sum(_payers(d) for d in dates)
payers_unique = len(af_payers_ids)

# ---------- 4. 组合曲线 ----------
curve, cum = [], 0.0
for n in range(MAXD + 1):
    r_ = sum(pur.get((d, n), 0.0) for d in dates) * scale + sum(adv.get((d, n), 0.0) for d in dates)
    cum += r_
    curve.append({'d': n, 'rev': round(cum, 2), 'roi': round(cum / spend, 4)})

# ---------- 4b. 文档方法预测：留存幂函数 r=a·t^-b × ARPDAU 滚动加权（40% 去极值均值 + 60% 上一天），外推到 D30 ----------
import math
forecast_doc, doc_info = [], {}
try:
    _A1 = len(act_by_n.get(0, ()))
    _rv = [sum(pur.get((d, n), 0.0) for d in dates) * scale + sum(adv.get((d, n), 0.0) for d in dates)
           for n in range(MAXD + 1)]
    if _A1 >= 20 and len(_rv) >= 7:
        _rs = [len(act_by_n.get(n, set())) / _A1 for n in range(1, 7)]
        _lx = [math.log(t) for t in range(2, 8)]
        _ly = [math.log(max(x, 1e-6)) for x in _rs]
        _mx = sum(_lx) / len(_lx); _my = sum(_ly) / len(_ly)
        _sl = sum((x - _mx) * (y - _my) for x, y in zip(_lx, _ly)) / sum((x - _mx) ** 2 for x in _lx)
        _b = -_sl; _a = math.exp(_my + _b * _mx)
        _p = {}
        for _t in range(1, 8):
            _an = len(act_by_n.get(_t - 1, set()))
            _p[_t] = _rv[_t - 1] / _an if _an else 0.0
        _pp = dict(_p)
        _cum = sum(_rv[:7])
        _cums = [0.0] * 31
        _run = 0.0
        for _d in range(0, 7):
            _run += _rv[_d]
            _cums[_d] = _run
        for _t in range(8, 32):   # d=30 对应 t=31（D1 = 安装当天）
            _win = [_pp[k] for k in range(_t - 7, _t)]
            _ws = sorted(_win)[1:-1]
            _pp[_t] = 0.4 * (sum(_ws) / len(_ws)) + 0.6 * _pp[_t - 1]
            _cum += _A1 * (_a * _t ** (-_b)) * _pp[_t]
            _cums[_t - 1] = _cum
        forecast_doc = [{'d': _d, 'rev': round(_cums[_d], 2), 'roi': round(_cums[_d] / spend, 4) if spend else 0}
                        for _d in range(0, 31)]
        doc_info = {'a': round(_a, 5), 'b': round(_b, 5), 'A1': _A1, 'd30_roi': round(_cums[30] / spend, 4) if spend else 0}
except Exception as _e:
    forecast_doc, doc_info = [], {}

# ---------- 5. 每个安装日 ----------
cohorts = []
for d in [x for x in dates if (spend_by_day.get(x) or 0) > 0]:
    sp = spend_by_day.get(d) or 0
    md = min(MAXD, (DATA_TO - day(d)).days)
    acc, vals = 0.0, []
    for n in range(md + 1):
        acc += pur.get((d, n), 0.0) * scale + adv.get((d, n), 0.0)
        vals.append(round(acc / sp, 4) if sp else 0)
    cohorts.append({'date': d[5:], 'spend': round(sp, 2), 'max_day': md, 'roi': vals})

# ---------- 6. purchase 计划 ----------
pur_c = []
for d in [x for x in dates if (spend_by_day.get(x) or 0) > 0]:
    sp = 0.0
    # 用当日花费占比分摊 purchase 计划花费
    sp = 0.0
    md = min(MAXD, (DATA_TO - day(d)).days)
    acc, vals = 0.0, []
    for n in range(md + 1):
        acc += pur_b.get(('purchase', d, n), 0.0) * scale + adv_b.get(('purchase', d, n), 0.0)
        vals.append(acc)
    pur_c.append({'date': d[5:], 'revs': vals, 'max_day': md})

# purchase 计划的每日花费：按 purchase 计划总收入占比反推不合理，改用日报分摊系数
pur_spend_by_day = consts.get('purchase_spend_by_day') or {}
for c, d in zip(pur_c, dates):
    sp = pur_spend_by_day.get(d, 0) or (spend_by_day.get(d, 0) * (behavior_spend.get('purchase', 0) / spend if spend else 0))
    c['spend'] = round(sp, 2)
    c['roi'] = [round(v / sp, 4) if sp else 0 for v in c['revs']]
    c.pop('revs', None)

# ---------- 7. 两种投放行为曲线 ----------
beh_curves = {}
for typ in ('install', 'purchase'):
    sp = behavior_spend.get(typ) or 0
    if not sp:
        continue
    shape_p = [sum(pur_b.get((typ, d, n), 0.0) for d in dates) for n in range(MAXD + 1)]
    shape_a = [sum(adv_b.get((typ, d, n), 0.0) for d in dates) for n in range(MAXD + 1)]
    tp, ta = sum(shape_p), sum(shape_a)
    kp = (iap_beh.get(typ, 0.0) / tp) if tp else 0
    ka = (adv_beh.get(typ, 0.0) / ta) if ta else 0
    acc, arr = 0.0, []
    for n in range(MAXD + 1):
        acc += shape_p[n] * kp + shape_a[n] * ka
        arr.append({'d': n, 'roi': round(acc / sp, 4)})
    beh_curves[typ] = arr

# ---------- 8. 每日明细 ----------
cmap = {c['date']: c['roi'][-1] for c in cohorts}
daily = []
for d in dates:
    sp = spend_by_day.get(d, 0)
    inst = inst_paid_by_day.get(d, 0)
    pay = _payers(d)
    r_now = cmap.get(d[5:], 0)
    daily.append({
        'date': d, 'spend': sp, 'inst_paid': inst,
        'cpi_paid': round(sp / inst, 2) if (inst and sp) else 0,
        'payers': pay, 'pay_rate_paid': round(pay / inst, 4) if inst else 0,
        'roi_now': round(r_now, 4), 'd0_roi': round(r_now, 4),
    })

# ---------- 9. 汇总 ----------
totals = {
    'spend': round(spend, 2), 'iap': round(iap_total, 2), 'adrev': round(adv_total, 2),
    'total': round(iap_total + adv_total, 2),
    'roi': round((iap_total + adv_total) / spend, 4),
    'gap': round(spend - iap_total - adv_total, 2),
    'inst_af_paid': inst_paid, 'payers': payers,
    'pay_rate': round(payers / inst_paid, 4) if inst_paid else 0,
    'cpi_paid': round(spend / inst_paid, 2) if inst_paid else 0,
    'cpi_purchase': round(behavior_spend.get('purchase', 0) / inst_beh['purchase'], 2) if inst_beh['purchase'] else 0,
    'cpi_install': round(behavior_spend.get('install', 0) / inst_beh['install'], 2) if inst_beh['install'] else 0,
    'inst_purchase': inst_beh['purchase'],
    'inst_install': inst_beh['install'],
    'payers_unique': payers_unique,
    'pay_rate_unique': round(payers_unique / inst_paid, 4) if inst_paid else 0,
}

out = {
    'arpu': round((iap_total + adv_total) / inst_paid, 2) if inst_paid else 0,
    'arppu': round((iap_total + adv_total) / payers, 2) if payers else 0,
    'meta': {'data_to': DATA_TO.isoformat(), 'inst_from': INST_FROM, 'inst_to': INST_TO,
             'spend_from': min([d for d, v in spend_by_day.items() if v] or [INST_FROM]),
             'spend_to': max([d for d, v in spend_by_day.items() if v] or [INST_TO]),
             'region': '港澳台', 'channel': 'FB', 'max_d': MAXD},
    'totals': totals,
    'daily': daily,
    'curveB': curve,
    'cohorts': cohorts,
    'purchase_cohorts': [{k: v for k, v in c.items() if k != 'cpi'} for c in pur_c],
    'behavior_curves': beh_curves,
    'forecast_doc': forecast_doc,
    'doc_info': doc_info,
    'behavior_spend': behavior_spend,
    'iap_beh': {k: round(v, 2) for k, v in iap_beh.items()},
    'adv_beh': {k: round(v, 2) for k, v in adv_beh.items()},
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('花费 %.2f · 充值 %.2f · 广告 %.2f · ROI %.2f%% · 付费安装 %d'
      % (spend, iap_total, adv_total, (iap_total + adv_total) / spend * 100, inst_paid))
_p = beh_curves.get('purchase') or []
_i = beh_curves.get('install') or []
print('purchase %s  install %s'
      % (('%.2f%%' % (_p[-1]['roi'] * 100)) if _p else '—',
         ('%.2f%%' % (_i[-1]['roi'] * 100)) if _i else '—'))
print('cohort:', [(c['date'], 'D%d' % c['max_day'], round(c['roi'][-1] * 100)) for c in cohorts])
