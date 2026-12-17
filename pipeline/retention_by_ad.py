# -*- coding: utf-8 -*-
"""按素材（Ad）算两套留存，产出 af_data/material/retention_by_ad.json

• 次留 / 3日 / 7日  ：AppsFlyer 官方留存（Retention rate, on-period）
• 付费次留 / 3日 / 7日：用原始事件的 af_login 近似（AF 接口不支持按事件筛留存）

用法：python retention_by_ad.py [--from 2026-12-07] [--to 2026-12-17]
"""
import argparse, csv, collections, datetime, glob, json, os, subprocess, sys

BASE = os.path.expanduser('~/appsflyer')
MAT = os.path.join(BASE, 'af_data/material')
OUT = os.path.join(MAT, 'retention_by_ad.json')
APP = 'com.prismacloud.momo.tc'
TODAY = datetime.date.today()


def d(s):
    return datetime.date.fromisoformat(str(s)[:10])


def norm(name):
    n = (name or '').strip().lower()
    for ext in ('.mp4', '.mov', '.jpg', '.jpeg', '.png', '.webp'):
        if n.endswith(ext):
            n = n[:-len(ext)]
    return n.replace(' ', '').replace('_', '')


def latest_raw(fr, to):
    c = sorted(glob.glob(os.path.join(BASE, f'af_data/raw/{APP}_in_app_events_report_{fr}_{to}.csv')), key=os.path.getmtime)
    return c[-1] if c else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='fr', default='2026-12-07')
    ap.add_argument('--to', dest='to', default=datetime.date.today().isoformat())
    a = ap.parse_args()
    fr, to = a.fr, a.to

    # ---------- 1. AF 官方留存（按素材） ----------
    tmp = os.path.join(MAT, 'af_retention_ad.csv')
    cmd = [sys.executable, os.path.join(BASE, 'af_mcp_agg.py'),
           '--from', fr, '--to', to, '--groupings', 'Ad',
           '--metrics', 'Installs', 'Retention rate:1', 'Retention rate:3', 'Retention rate:7',
           '--rows', '300', '--out', tmp]
    r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print('AF 留存拉取失败：', (r.stderr or '')[:300])

    def pick(row, key):
        for c in row:
            if c.startswith(key):
                v = row[c]
                return float(v) if v not in ('', None) else None
        return None

    official = {}
    if os.path.exists(tmp):
        for row in csv.DictReader(open(tmp, encoding='utf-8-sig')):
            ad = (row.get('Ad') or '').strip()
            if not ad:
                continue
            official[norm(ad)] = {
                'inst': int(float(row.get('Installs appsflyer') or 0)),
                'd1': pick(row, 'Retention rate days 1'),
                'd3': pick(row, 'Retention rate days 3'),
                'd7': pick(row, 'Retention rate days 7'),
            }

    # ---------- 2. 付费用户留存（原始事件 + af_login 近似） ----------
    raw = latest_raw(fr, to)
    payers = collections.defaultdict(set)      # norm(ad) -> uids
    inst = {}
    logins = collections.defaultdict(set)
    if raw:
        for row in csv.DictReader(open(raw, encoding='utf-8-sig', newline='')):
            if (row.get('Media Source') or '') != 'Facebook Ads':
                continue
            it = (row.get('Install Time') or '')[:10]
            if not (fr <= it <= to):
                continue
            uid = row.get('AppsFlyer ID') or ''
            if not uid:
                continue
            k = norm(row.get('Ad'))
            if not k:
                continue
            inst[uid] = it
            ev = row.get('Event Name')
            et = (row.get('Event Time') or '')[:10]
            if ev == 'af_purchase':
                payers[k].add(uid)
            elif ev == 'af_login' and et:
                logins[uid].add(et)

    def rate(uids, n):
        ok = tot = 0
        for u in uids:
            due = d(inst[u]) + datetime.timedelta(days=n)
            if due > TODAY:
                continue
            tot += 1
            if due.isoformat() in logins[u]:
                ok += 1
        return (ok / tot) if tot else None

    out = {}
    for k, v in official.items():
        ppl = payers.get(k, set())
        out[k] = {
            'inst': v['inst'],
            'ret_d1': v['d1'], 'ret_d3': v['d3'], 'ret_d7': v['d7'],
            'payers': len(ppl),
            'pay_d1': rate(ppl, 1), 'pay_d3': rate(ppl, 3), 'pay_d7': rate(ppl, 7),
        }
    # 只有付费留存、没进官方表（极少）
    for k, ppl in payers.items():
        if k in out:
            continue
        out[k] = {'inst': 0, 'ret_d1': None, 'ret_d3': None, 'ret_d7': None,
                  'payers': len(ppl), 'pay_d1': rate(ppl, 1), 'pay_d3': rate(ppl, 3), 'pay_d7': rate(ppl, 7)}

    json.dump({'meta': {'from': fr, 'to': to, 'built': datetime.datetime.now().isoformat(timespec='seconds')},
               'by_ad': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'WROTE {OUT} · {len(out)} 个素材 · 数据 {fr}~{to}')


if __name__ == '__main__':
    main()
