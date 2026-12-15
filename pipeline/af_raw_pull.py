#!/usr/bin/env python3
"""AppsFlyer 原始数据导出（Pull API raw-data v5）— 应用内事件 / 广告回收。

用法:
  python af_raw_pull.py --app-id com.prismacloud.momo.tc --from 2026-12-07 --to 2026-12-11
  # 默认拉 in_app_events_report，过滤 af_ad_impression，解析 Event Value 里的 eventRevenue

输出:
  af_data/raw/<app>_in_app_events_<from>_<to>.csv      原始导出（全事件）
  af_data/raw/ad_revenue_detail_<from>_<to>.csv        广告回收逐条明细
  af_data/raw/ad_revenue_daily_<from>_<to>.csv         按 事件日期×媒体×地区×系列 汇总

Token: 环境变量 APPSFLYER_TOKEN 或同目录 af_token.txt（# 开头行忽略）。
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

BASE = "https://hq1.appsflyer.com/api/raw-data/export/app/{app_id}/{report}/v5"
HERE = Path(__file__).resolve().parent
REPORTS = ["in_app_events_report", "installs_report", "sessions_report",
           "uninstalls_report", "reinstalls_report", "re_attribution_report"]


def get_token() -> str:
    tok = os.environ.get("APPSFLYER_TOKEN", "").strip()
    if not tok:
        f = HERE / "af_token.txt"
        if f.exists():
            for line in f.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    tok = line
                    break
    if not tok:
        sys.exit(f"缺少 token：存入 {HERE / 'af_token.txt'} 或设环境变量 APPSFLYER_TOKEN")
    return tok


def valid_date(s: str) -> str:
    try:
        date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"日期格式应为 yyyy-mm-dd: {s!r}")
    return s


def fetch(url: str, token: str, retries: int = 3) -> bytes:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "text/csv",
        "User-Agent": "hermes-af-raw/1.0",
    })
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = 10 * attempt
                print(f"HTTP {e.code}，{wait}s 后重试 ({attempt}/{retries-1})…", file=sys.stderr)
                time.sleep(wait)
                continue
            if "maximum number of in-app event reports" in body.lower():
                sys.exit("原始导出额度已用完：AF 限制每 app 每天 12 份 in_app_events 报告，今天的份额用尽了。
"
                         "群组报表（聚合）额度不受影响，明天再跑即可。")
            hint = {
                401: "token 无效或过期（需 V2.0 token）",
                403: "token 有效但无原始数据导出权限（检查账户权限/套餐）",
                404: "app_id 或报表类型不存在",
                400: "参数错误（日期范围/格式）",
            }.get(e.code, "")
            sys.exit(f"HTTP {e.code} {hint}\n服务端返回: {body}")
        except urllib.error.URLError as e:
            if attempt < retries:
                time.sleep(10 * attempt)
                continue
            sys.exit(f"网络错误: {e.reason}")
    sys.exit("重试次数用尽")


def pick(row: dict, *names):
    """按候选列名取值（原始报表列名大小写/空格可能略有差异）。"""
    lower = {k.strip().lower(): v for k, v in row.items()}
    for n in names:
        if n.lower() in lower:
            return lower[n.lower()]
    return ""


def main():
    p = argparse.ArgumentParser(description="AppsFlyer 原始数据导出（广告回收）")
    p.add_argument("--app-id", required=True)
    p.add_argument("--report", default="in_app_events_report", choices=REPORTS)
    p.add_argument("--from", dest="dfrom", required=True, type=valid_date)
    p.add_argument("--to", dest="dto", required=True, type=valid_date)
    p.add_argument("--event", default="af_ad_impression", help="只解析该事件（默认广告展示）")
    p.add_argument("--timezone", help="默认 UTC")
    p.add_argument("--keep-all", action="store_true", help="不过滤事件，解析全部带 revenue 的事件")
    a = p.parse_args()
    if a.dfrom > a.dto:
        p.error("--from 不能晚于 --to")

    token = get_token()
    params = {"from": a.dfrom, "to": a.dto}
    if a.timezone:
        params["timezone"] = a.timezone
    url = BASE.format(app_id=urllib.parse.quote(a.app_id, safe=""), report=a.report) + "?" + urllib.parse.urlencode(params)
    print(f"GET {url}")
    data = fetch(url, token)
    if not data.strip():
        print("接口返回 200 但内容为空：该范围内没有数据。")
        return

    rawdir = HERE / "af_data" / "raw"
    rawdir.mkdir(parents=True, exist_ok=True)
    rawp = rawdir / f"{a.app_id}_{a.report}_{a.dfrom}_{a.dto}.csv"
    rawp.write_bytes(data)
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig", "replace"))))
    print(f"原始导出已保存: {rawp}  （{len(rows)} 行）")
    if len(rows) >= 200000:
        print("警告: 达到 20 万行上限，数据可能被截断！请按天分段重拉。", file=sys.stderr)
    if not rows:
        return
    print("列名:", ", ".join(list(rows[0].keys())[:30]))

    # 解析广告回收
    detail = []
    agg = defaultdict(lambda: {"impressions": 0, "revenue": 0.0, "currencies": set()})
    n_target = 0
    for r in rows:
        ev = pick(r, "Event Name", "event_name")
        if not a.keep_all and ev != a.event:
            continue
        n_target += 1
        evval = pick(r, "Event Value", "event_value")
        rev = None
        cur = ""
        extra = {}
        try:
            j = json.loads(evval) if evval else {}
            if isinstance(j, dict):
                rev = j.get("eventRevenue", j.get("af_revenue"))
                cur = j.get("revenueCurrency", j.get("af_currency", ""))
                extra = {k: j.get(k) for k in ("AdUnitName", "adUnitName", "precision",
                                               "adNetworkName", "adPlacementName", "adType") if k in j}
        except (json.JSONDecodeError, TypeError):
            pass
        # 报表自带的收入列优先（已换算 USD 的列）
        rev_usd_col = pick(r, "Event Revenue USD", "event_revenue_usd")
        rev_col = pick(r, "Event Revenue", "event_revenue")
        cur_col = pick(r, "Event Revenue Currency", "event_revenue_currency")
        if rev_usd_col not in ("", None):
            try:
                rev = float(rev_usd_col); cur = "USD"
            except ValueError:
                pass
        elif rev is None and rev_col not in ("", None):
            try:
                rev = float(rev_col); cur = cur_col or cur
            except ValueError:
                pass
        if rev is None:
            continue
        rev = float(rev)
        et = pick(r, "Event Time", "event_time")
        it = pick(r, "Install Time", "install_time")
        ms = pick(r, "Media Source", "media_source", "pid")
        geo = pick(r, "Country Code", "country_code", "Geo", "geo")
        camp = pick(r, "Campaign", "campaign", "c")
        adset = pick(r, "Adset", "adset", "af_adset")
        ad = pick(r, "Ad", "ad", "af_ad")
        day = et[:10]
        detail.append([et, it, ms, geo, camp, adset, ad, f"{rev:.9f}", cur or cur_col,
                       extra.get("AdUnitName") or extra.get("adUnitName", ""),
                       extra.get("precision", ""), extra.get("adNetworkName", ""),
                       extra.get("adPlacementName", ""), extra.get("adType", "")])
        k = (day, ms, geo, camp)
        agg[k]["impressions"] += 1
        agg[k]["revenue"] += rev
        agg[k]["currencies"].add(cur or cur_col or "?")

    detp = rawdir / f"ad_revenue_detail_{a.dfrom}_{a.dto}.csv"
    with open(detp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Event Time", "Install Time", "Media Source", "Geo", "Campaign", "Adset", "Ad",
                    "Revenue", "Currency", "AdUnitName", "precision", "adNetworkName", "adPlacementName", "adType"])
        w.writerows(detail)
    aggp = rawdir / f"ad_revenue_daily_{a.dfrom}_{a.dto}.csv"
    with open(aggp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "媒体", "地区", "广告系列", "展示次数", "广告收入", "币种"])
        for (day, ms, geo, camp), v in sorted(agg.items()):
            w.writerow([day, ms, geo, camp, v["impressions"], f"{v['revenue']:.6f}", "/".join(sorted(v["currencies"]))])

    print(f"\n事件 {a.event}: {n_target} 行，其中带收入 {len(detail)} 行")
    print(f"明细: {detp}\n汇总: {aggp}")
    by_day = defaultdict(lambda: [0, 0.0])
    for (day, ms, geo, camp), v in agg.items():
        by_day[day][0] += v["impressions"]
        by_day[day][1] += v["revenue"]
    print("\n按日合计:")
    for day in sorted(by_day):
        n, rev = by_day[day]
        print(f"  {day}  展示 {n:>7,}  收入 ${rev:,.4f}")
    tot_rev = sum(v[1] for v in by_day.values())
    tot_n = sum(v[0] for v in by_day.values())
    print(f"  合计    展示 {tot_n:>7,}  收入 ${tot_rev:,.4f}")
    curs = set().union(*(v["currencies"] for v in agg.values())) if agg else set()
    if curs - {"USD", ""}:
        print(f"注意: 存在非 USD 币种 {curs}，上面金额未做汇率换算！")


if __name__ == "__main__":
    main()
