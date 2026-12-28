# -*- coding: utf-8 -*-
"""素材 × 行为 归因分析：Excel(Meta 花费/安装) + AF(充值) + AF 原始数据(广告回收)"""
import csv, json, re, os, collections

BASE = os.path.expanduser('~/appsflyer')
import glob as _glob
MAT = os.path.join(BASE, 'af_data/material')
OUTDIR = os.path.join(BASE, 'af_data/material')

import argparse, datetime
_ap = argparse.ArgumentParser()
_ap.add_argument('--from', dest='df', default='2026-12-07')       # 安装 cohort 起点（固定）
_ap.add_argument('--to', dest='dt', default='2026-12-12')         # 安装 cohort 终点（固定）
_ap.add_argument('--event-to', dest='evto', default=None)         # 数据截止日（可选，默认今天）
_ap.add_argument('--raw-file', dest='raw', default=None)          # 指定原始导出文件
_a = _ap.parse_args()
if _a.raw:
    RAW = _a.raw
else:
    _cands = sorted(_glob.glob(os.path.join(BASE, 'af_data/raw/com.prismacloud.momo.tc_in_app_events_report_*.csv')),
                    key=os.path.getmtime)
    RAW = _cands[-1] if _cands else ''
INST_FROM, INST_TO = _a.df, _a.dt                 # 安装 cohort 窗口（写死，跟素材表一致）
EVENT_TO = _a.evto or datetime.date.today().isoformat()
SPEND_WINDOW = os.environ.get('CF_SPEND_WINDOW') or f'{INST_FROM}~{INST_TO}'   # 素材表（Meta 花费）覆盖范围
SPEND_MATCH = True

def norm(n):
    n = (n or '').strip().lower()
    n = re.sub(r'\.(mp4|mov|jpg|jpeg|png|gif|webp)$', '', n)
    n = re.sub(r'[\s_]+', '', n)
    return n

def behavior(camp):
    c = (camp or '').lower()
    if 'purchase' in c: return 'purchase'
    if 'install' in c: return 'install'
    return 'organic'

def is_video(name):
    return bool(re.search(r'\.(mp4|mov)$', (name or '').lower())) or '-vid' in (name or '').lower()

# ---------- 1. 原始数据 ----------
rows = list(csv.DictReader(open(RAW, encoding='utf-8-sig')))
iap = collections.defaultdict(float)      # (key, behavior) -> IAP
adrev = collections.defaultdict(float)    # (key, behavior) -> 广告回收
imp_n = collections.Counter()
inst = collections.Counter()              # (key, behavior) -> AF 安装数
iap_organic = 0.0
iap_fb_total = 0.0
adrev_by_day = collections.defaultdict(float)
adrev_by_instday = collections.defaultdict(float)
d0_iap = collections.defaultdict(float)      # 安装当天(D0)充值
d0_adrev = collections.defaultdict(float)    # 安装当天(D0)广告回收
iap_by_day = collections.defaultdict(float)

seen_install = set()
for r in rows:
    ev = r['Event Name']; it = (r['Install Time'] or '')[:10]
    ad = r['Ad'] or ''; camp = r['Campaign'] or ''
    bh = behavior(camp)
    ms = r['Media Source'] or ''
    k = norm(ad)
    et = (r['Event Time'] or '')[:10]
    if ev == 'af_install' and INST_FROM <= it <= INST_TO:
        uid = r['AppsFlyer ID']
        if uid and uid in seen_install:   # 同一用户去重
            pass
        else:
            seen_install.add(uid)
            inst[(k, bh)] += 1
    elif ev == 'af_purchase':
        v = r.get('Event Revenue USD', '').strip()
        if not v: continue
        v = float(v)
        iap_by_day[et] += v
        if ms == 'Facebook Ads': iap_fb_total += v
        else: iap_organic += v
        if INST_FROM <= it <= INST_TO and ms == 'Facebook Ads':
            iap[(k, bh)] += v
            if et == it:                     # D0 = 安装当天
                d0_iap[(k, bh)] += v
    elif ev == 'af_ad_impression':
        try:
            j = json.loads(r['Event Value'] or '{}')
            v = float(j.get('eventRevenue') or 0)
        except Exception:
            v = 0.0
        adrev_by_day[et] += v
        if INST_FROM <= it <= INST_TO and ms in ('Facebook Ads', 'restricted'):
            adrev[(k, bh)] += v
            adrev_by_instday[it] += v
            imp_n[(k, bh)] += 1
            if et == it:
                d0_adrev[(k, bh)] += v

# ---------- 2. AF 群组口径（MCP 报表：安装 + cohort 充值） ----------
# 取 12-07~12-15 全量减去 12-13~12-15 的部分，得到「安装日 12-07~12-12」的群组充值
def load_mcp(path):
    if not os.path.exists(path):
        return {}
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    if not rows:
        return {}
    cols = list(rows[0].keys())
    rc = [c for c in cols if c.startswith('Revenue')][0]
    ic = [c for c in cols if c.startswith('Installs')][0]
    d = {}
    for r in rows:
        ad = r['Ad'] if r['Ad'] not in ('None', '', None) else ''
        k = (norm(ad), behavior(r['Campaign']))
        a = d.setdefault(k, [0.0, 0.0])
        a[0] += float(r[ic] or 0)
        a[1] += float(r[rc] or 0)
    return d

mcp_all = load_mcp(os.path.join(MAT, 'af_cohort_ad.csv'))
mcp_tail = load_mcp(os.path.join(MAT, 'af_cohort_ad_tail.csv'))
mcp = {}
for k, v in mcp_all.items():
    t = mcp_tail.get(k, [0.0, 0.0])
    mcp[k] = (v[0] - t[0], v[1] - t[1])
mcp_inst = {k: v[0] for k, v in mcp.items()}
mcp_iap = {k: v[1] for k, v in mcp.items()}

# 按安装日的群组充值（MCP 报表 [Date] 维）
day_iap, day_inst = {}, {}
for r in csv.DictReader(open(os.path.join(MAT, 'af_cohort_day.csv'), encoding='utf-8-sig')):
    d = r['Date']
    _rk = [c for c in r.keys() if c.startswith('Revenue')]
    day_iap[d] = float(r.get(_rk[0]) or 0) if _rk else 0
    day_inst[d] = float(r.get('Installs appsflyer') or 0)
print('AF 群组口径: 安装 %.0f  充值 %.2f  (剔除 12.13-15 tail: 安装 %.0f 充值 %.2f)'
      % (sum(mcp_inst.values()), sum(mcp_iap.values()),
         sum(v[0] for v in mcp_tail.values()), sum(v[1] for v in mcp_tail.values())))
print('原始数据汇总对照: 安装 %d  充值 %.2f' % (sum(inst.values()), sum(iap.values())))

# ---------- 2b. Excel 素材表 ----------
def load(f):
    return list(csv.DictReader(open(os.path.join(MAT, f), encoding='utf-8-sig')))

mat = {}
for f in ('mat_img.csv', 'mat_vid.csv'):
    for r in load(f):
        name = r['素材名称'].strip()
        if not name: continue
        bh = (r['行为'] or '').strip().lower()
        k = (norm(name), bh)
        d = mat.setdefault(k, dict(name=name, behavior=bh,
                                   spend=0.0, fb_inst=0.0, fb_pur=0.0, fb_val=0.0,
                                   imp=0.0, clicks=0.0, v3s=0.0))
        d['spend'] += float(r['花费金额'] or 0)
        d['fb_inst'] += float(r['安装'] or 0)
        d['fb_pur'] += float(r['购物数'] or 0)
        d['fb_val'] += float(r['购物金额'] or 0)
        d['imp'] += float(r['展示次数'] or 0)
        d['clicks'] += float(r['点击量'] or 0)
        d['v3s'] += float(r.get('视频达 3 秒的次数') or 0)

# ---------- 3. 合并 ----------
merged = []
allkeys = set(mat) | set(iap) | set(adrev) | set(inst)
for k in allkeys:
    key, bh = k
    m = mat.get(k, {})
    name = m.get('name') or key
    merged.append(dict(
        name=name, behavior=bh or 'organic',
        kind='视频' if is_video(name) else '图片',
        spend=round(m.get('spend', 0.0), 2),
        fb_inst=m.get('fb_inst', 0),
        fb_pur=m.get('fb_pur', 0),
        fb_val=round(m.get('fb_val', 0.0), 2),
        imp=m.get('imp', 0), clicks=m.get('clicks', 0), v3s=m.get('v3s', 0),
        af_inst=round(mcp_inst.get(k, 0)),
        iap=round(mcp_iap.get(k, 0.0), 2),
        iap_raw=round(iap.get(k, 0.0), 2),
        d0_iap_raw=round(d0_iap.get(k, 0.0), 2),
        d0_adrev=round(d0_adrev.get(k, 0.0), 2),
        inst_raw=inst.get(k, 0),
        adrev=round(adrev.get(k, 0.0), 2),
        imp_ad=imp_n.get(k, 0),
        matched=bool(m),
    ))

for d in merged:
    d['total_rev'] = round(d['iap'] + d['adrev'], 2)
    _sc = (d['iap'] / d['iap_raw']) if d.get('iap_raw') else 1.0
    d['d0_rev'] = round((d.get('d0_iap_raw') or 0) * _sc + (d.get('d0_adrev') or 0), 2)
    d['cpi'] = round(d['spend'] / d['fb_inst'], 2) if d['fb_inst'] else None
    d['roi'] = round(d['total_rev'] / d['spend'], 3) if d['spend'] else None
    d['iap_per_inst'] = round(d['iap'] / d['af_inst'], 2) if d['af_inst'] else None
    d['adrev_per_inst'] = round(d['adrev'] / d['af_inst'], 3) if d['af_inst'] else None
    d['cpm'] = round(d['spend'] / d['imp'] * 1000, 2) if d['imp'] else None
    d['ctr'] = round(d['clicks'] / d['imp'] * 100, 2) if d['imp'] else None

merged.sort(key=lambda d: -(d['spend'] or 0))

with open(os.path.join(OUTDIR, 'material_merged.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(merged[0].keys()))
    w.writeheader(); w.writerows(merged)

# ---------- 4. 诊断 ----------
tot_spend = sum(d['spend'] for d in merged)
tot_fb_inst = sum(d['fb_inst'] for d in merged)
tot_iap = sum(d['iap'] for d in merged)
tot_adrev = sum(d['adrev'] for d in merged)
tot_af_inst = sum(d['af_inst'] for d in merged)
unmatched = [d for d in merged if not d['matched'] and (d['af_inst'] or d['iap'] or d['adrev'])]
print('== 合并结果 ==')
print('行数', len(merged), ' Excel 素材行', len(mat), ' AF 有数据行', len(allkeys) - len(mat))
print('花费 %.2f  安装(FB) %.0f  安装(AF) %.0f  充值(AF cohort) %.2f  广告回收 %.2f  总收入 %.2f'
      % (tot_spend, tot_fb_inst, tot_af_inst, tot_iap, tot_adrev, tot_iap + tot_adrev))
print('整体 ROI %.3f' % ((tot_iap + tot_adrev) / tot_spend))
print()
print('原始数据口径校验: IAP(FB 全部事件日) %.2f  自然量/其他 %.2f  广告回收 %.2f'
      % (iap_fb_total, iap_organic, sum(adrev_by_day.values())))
print()
print('== 未匹配到 Excel 但有 AF 数据的素材 (前 10) ==')
for d in unmatched[:10]:
    print('  ', d['kind'], d['behavior'], d['name'][:60], 'AF安装', d['af_inst'], '充值', d['iap'], '广告', d['adrev'])
print('  合计 %d 条，AF安装 %d，充值 %.2f，广告 %.2f'
      % (len(unmatched), sum(d['af_inst'] for d in unmatched),
         sum(d['iap'] for d in unmatched), sum(d['adrev'] for d in unmatched)))
print()
by_kind = collections.defaultdict(lambda: collections.Counter())
for d in merged:
    if d['behavior'] == 'organic':
        continue                      # 自然量不参与视频/图片对比
    b = by_kind[d['kind']]
    for f_ in ('spend', 'fb_inst', 'af_inst', 'iap', 'adrev'):
        b[f_] += d[f_]
for k, v in by_kind.items():
    print(k, '花费 %.2f 安装FB %.0f 安装AF %.0f 充值 %.2f 广告 %.2f 总收入 %.2f ROI %.3f'
          % (v['spend'], v['fb_inst'], v['af_inst'], v['iap'], v['adrev'],
             v['iap'] + v['adrev'], (v['iap'] + v['adrev']) / v['spend']))
by_bh = collections.defaultdict(lambda: collections.Counter())
for d in merged:
    b = by_bh[d['behavior']]
    for f_ in ('spend', 'fb_inst', 'af_inst', 'iap', 'adrev'):
        b[f_] += d[f_]
for k, v in by_bh.items():
    print(k, '花费 %.2f 安装FB %.0f 安装AF %.0f 充值 %.2f 广告 %.2f 总收入 %.2f ROI %.3f'
          % (v['spend'], v['fb_inst'], v['af_inst'], v['iap'], v['adrev'],
             v['iap'] + v['adrev'], (v['iap'] + v['adrev']) / v['spend'] if v['spend'] else 0))
print()
print('按安装日 cohort: 日 | 安装 | 充值(群组) | 广告回收')
for day in sorted(set(list(day_iap) + list(adrev_by_instday))):
    print(' ', day, '%4.0f' % day_inst.get(day, 0), '%.2f' % day_iap.get(day, 0),
          '%.2f' % adrev_by_instday.get(day, 0))
print('  合计   %4.0f  %.2f  %.2f' % (sum(day_inst.values()), sum(day_iap.values()),
                                      sum(adrev_by_instday.values())))

# ---------- 5. 输出 JSON 包给看板 ----------
bundle = dict(
    meta=dict(app='千倍返還：弟子冒險我變強', app_id='com.prismacloud.momo.tc',
              spend_window=SPEND_WINDOW, spend_match=SPEND_MATCH,
              cohort_window=f'{INST_FROM}~{INST_TO}', inst_from=INST_FROM, inst_to=INST_TO,
              event_to=EVENT_TO, pulled='2026-12-15', currency='USD',
              source=f'花费/安装(Meta)=素材表（花费窗口 {SPEND_WINDOW}）；安装(AF)与充值=AF 群组报表（cohort LTV，截至数据截止日的累计充值，安装日 {INST_FROM}~{INST_TO}）；广告回收=AF 原始数据 af_ad_impression eventRevenue',
              raw_rows=len(rows), impressions=sum(imp_n.values())),
    rows=merged,
    daily=[dict(date=d, iap=round(day_iap.get(d, 0), 2), adrev=round(adrev_by_instday.get(d, 0), 2),
                inst=round(day_inst.get(d, 0)))
           for d in sorted(set(list(day_iap) + list(adrev_by_instday)))
           if INST_FROM <= d <= INST_TO],
    totals=dict(spend=round(tot_spend, 2), fb_inst=tot_fb_inst, af_inst=tot_af_inst,
                iap=round(tot_iap, 2), adrev=round(tot_adrev, 2),
                total=round(tot_iap + tot_adrev, 2),
                roi=round((tot_iap + tot_adrev) / tot_spend, 3),
                iap_all=round(iap_fb_total, 2), organic_iap=round(iap_organic, 2),
                iap_raw=round(sum(d['iap_raw'] for d in merged), 2),
                inst_raw=sum(d['inst_raw'] for d in merged),
                adrev_all=round(sum(adrev_by_day.values()), 2)),
    by_kind={k: {f_: round(v[f_], 2) for f_ in v} for k, v in by_kind.items()},
    by_behavior={k: {f_: round(v[f_], 2) for f_ in v} for k, v in by_bh.items()},
)
with open(os.path.join(OUTDIR, 'material_analysis.json'), 'w', encoding='utf-8') as f:
    json.dump(bundle, f, ensure_ascii=False)
print('\nJSON 包: material_analysis.json')

