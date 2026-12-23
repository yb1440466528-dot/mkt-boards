# -*- coding: utf-8 -*-
"""一键刷新素材看板数据（带 AF 报告额度保护）。

额度依据（Business pkg）：
  · Pull API 聚合报表（日期范围 ≥3 天）：每 app 每天 24 次、每账号每天 120 次
  · Pull API 原始数据 In-app events：每 app 每天 12 份、每账号每天 60 份
本脚本每次刷新消耗：
  · 聚合报表 3 次（全窗口 / 尾段 / 按安装日）
  · 原始导出 1 份（in_app_events 12-07~今天）
为把消耗压在额度的 30–40% 以内，每日上限设为 3 次：
  · 聚合 3×3 = 9 次 = 24 次的 37.5%
  · 原始 3×1 = 3 份 = 12 份的 25%
"""
import argparse, json, os, subprocess, sys, datetime, glob

BASE = os.path.expanduser('~/appsflyer')
STATE = os.path.join(BASE, 'af_data/refresh_state.json')
APP = 'com.prismacloud.momo.tc'
INST_FROM = os.environ.get('CF_INST_FROM', '2026-12-07')   # 安装 cohort 起点（可用环境变量切换轮次）
INST_TO = None                # 安装 cohort 终点：跟随数据截止日（下面赋值）
MAX_PER_DAY = 3
COST_AGG, COST_RAW = 3, 1
LIM_AGG, LIM_RAW = 24, 12     # 每 app 每天额度


def yesterday():
    return (datetime.date.today() - datetime.timedelta(days=1)).isoformat()


def today():
    return datetime.date.today().isoformat()


def load_state():
    if os.path.exists(STATE):
        try:
            s = json.load(open(STATE, encoding='utf-8'))
        except Exception:
            s = {}
    else:
        s = {}
    if s.get('date') != today():
        s = {'date': today(), 'used': 0, 'log': []}
    s.setdefault('used', 0)
    s.setdefault('log', [])
    return s


def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def quota_table(used):
    left = max(0, MAX_PER_DAY - used)
    print()
    print('── AF 报告额度（Business pkg，每 app 每天）───────────')
    print(f'  聚合报表  {LIM_AGG} 次/天   本次刷新用 {COST_AGG} 次   今日已用 {used*COST_AGG} 次'
          f'（{used*COST_AGG/LIM_AGG*100:.0f}%）')
    print(f'  原始导出  {LIM_RAW} 份/天   本次刷新用 {COST_RAW} 份   今日已用 {used*COST_RAW} 份'
          f'（{used*COST_RAW/LIM_RAW*100:.0f}%）')
    print(f'  安全上限  {MAX_PER_DAY} 次/天（约 38% / 25% 额度）   今日剩余 {left} 次')
    print('─────────────────────────────────────────────')


def run(cmd, label):
    print(f'▶ {label}')
    r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '').strip().splitlines()
    for line in out[-6:]:
        print('   ', line)
    if r.returncode != 0:
        print('   ✗ 失败：', (r.stderr or '').strip()[:400])
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--to', dest='evto', default=yesterday(),
                    help='数据截止到哪天（默认今天）')
    ap.add_argument('--dry-run', action='store_true')
    a, _unknown = ap.parse_known_args()
    dry = a.dry_run
    event_to = a.evto
    global INST_TO
    INST_TO = os.environ.get('CF_INST_TO') or event_to   # 安装区间终点：可固定（投放已结束的轮次）
    if event_to < INST_FROM:
        sys.exit(f'数据截止日不能早于安装窗口结束日 {INST_TO}')
    if event_to > today():
        sys.exit('数据截止日不能晚于今天')
    tail_from = (datetime.date.fromisoformat(INST_TO) + datetime.timedelta(days=1)).isoformat()
    tail_to = event_to
    s = load_state()
    used = s['used']
    if used >= MAX_PER_DAY:
        quota_table(used)
        print(f'\n✗ 今日刷新次数已用完（{used}/{MAX_PER_DAY}）。为了不把 AF 报告额度用穿，明天再刷。')
        sys.exit(2)

    d = event_to
    py = sys.executable
    print(f'刷新素材看板 · 安装窗口 {INST_FROM} ~ {INST_TO} · 数据截止 {event_to} · 第 {used+1} 次\n')

    raw_file = os.path.join(BASE, 'af_data/raw',
                            f'{APP}_in_app_events_report_{INST_FROM}_{event_to}.csv')
    steps = [
        ([py, 'af_mcp_agg.py', '--from', INST_FROM, '--to', event_to,
          '--groupings', 'Ad', 'Campaign', '--metrics', 'Installs', 'Revenue:ltv',
          '--out', 'af_data/material/af_cohort_ad.csv'], '拉群组报表（安装日起到截止日）'),
        ([py, 'af_mcp_agg.py', '--from', tail_from, '--to', tail_to,
          '--groupings', 'Ad', 'Campaign', '--metrics', 'Installs', 'Revenue:ltv',
          '--out', 'af_data/material/af_cohort_ad_tail.csv'], '拉群组报表（窗口外尾段剔除）'),
        ([py, 'af_mcp_agg.py', '--from', INST_FROM, '--to', event_to,
          '--groupings', 'Date', '--metrics', 'Installs', 'Revenue:ltv',
          '--out', 'af_data/material/af_cohort_day.csv'], '拉群组报表（按安装日）'),
        ([py, 'af_mcp_agg.py', '--from', INST_FROM, '--to', INST_TO,
          '--groupings', 'Media source', 'Date', '--metrics', 'Installs', '--rows', '300',
          '--out', 'af_data/material/af_inst_by_source_date.csv'], '拉广告新增（媒体来源 × 日期）'),
        ([py, 'af_raw_pull.py', '--app-id', APP, '--from', INST_FROM, '--to', event_to],
         '导出原始数据（广告回收到截止日）'),
        ([py, 'merge_material.py', '--from', INST_FROM, '--to', INST_TO,
          '--event-to', event_to, '--raw-file', raw_file], '合并计算'),
    ]
    if tail_from > tail_to:      # 安装窗口已经到数据截止日 → 没有尾段要剔除
        steps[1] = (['__EMPTY_TAIL__'], '安装窗口已覆盖到截止日，无需剔除尾段')

    for cmd, label in steps:
        if cmd == ['__EMPTY_TAIL__']:
            p_ = os.path.join(BASE, 'af_data/material/af_cohort_ad_tail.csv')
            if not dry:
                with open(p_, 'w', encoding='utf-8-sig', newline='') as f:
                    f.write('Installs appsflyer,Revenue days 8 cumulative appsflyer,Ad,Campaign\n')
            print(f'▶ {label}')
            continue
        if dry:
            print(f'▶ [dry-run] {label}')
            print('   ', ' '.join(cmd))
            continue
        if not run(cmd, label):
            print('\n✗ 刷新中断，额度未扣减。修好后重跑本脚本。')
            sys.exit(1)

    if dry:
        quota_table(used)
        print()
        print('(dry-run：只打印命令，未执行、未扣减额度)')
        return
    s['used'] = used + 1
    s['log'].append({'ts': datetime.datetime.now().isoformat(timespec='seconds'),
                     'agg': COST_AGG, 'raw': COST_RAW})
    save_state(s)
    run([py, 'roi_cohort.py'], '重算 TOP10 的 D0–D8 曲线（含首日预测）')
    run([py, 'retention_by_ad.py', '--from', INST_FROM, '--to', event_to],
        '拉素材留存（次留/3留/7留 + 付费用户留存）')
    run([py, 'build_producer.py'], '重算制作人页数据')
    run([py, 'gen_producer.py'], '生成制作人页')
    run([py, 'gen_material_board.py'], '生成看板（含最新剩余次数）')
    run([py, 'build_site.py'], '重新加密并生成预览副本')
    quota_table(s['used'])
    print('\n✓ 刷新完成：看板已重新生成，浏览器刷新页面即可看到最新数据。')


if __name__ == '__main__':
    main()
