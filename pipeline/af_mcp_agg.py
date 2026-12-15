# -*- coding: utf-8 -*-
"""最小 MCP 客户端：直接调 AppsFlyer MCP 的 analytics_fetch_aggregated_data，把结果落 CSV。

用法:
  python af_mcp_agg.py --out af_data/material/af_cohort_ad.csv \
      --from 2026-12-07 --to 2026-12-15 --groupings Ad Campaign \
      --metrics 'Installs' 'Revenue:8:cumulative'
Token: 环境变量 APPSFLYER_MCP_TOKEN，或 %LOCALAPPDATA%/hermes/.env 里的同名键。
"""
import argparse, json, os, sys, urllib.request, urllib.error
from pathlib import Path

URL = "https://mcp.appsflyer.com/auth/mcp"
APP_ID = "com.prismacloud.momo.tc"
PROTO = "2025-06-18"


def token() -> str:
    t = os.environ.get("APPSFLYER_MCP_TOKEN", "").strip()
    if t:
        return t
    for p in (Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / ".env",
              Path.home() / ".env"):
        if p.exists():
            for line in p.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line.startswith("APPSFLYER_MCP_TOKEN="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("缺少 APPSFLYER_MCP_TOKEN")


def rpc(payload, sid=None, tok=""):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
         "Authorization": f"Bearer {tok}"}
    if sid:
        h["Mcp-Session-Id"] = sid
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        body = r.read().decode("utf-8", "replace")
        sid2 = r.headers.get("Mcp-Session-Id") or sid
    # 兼容 SSE (data: {...}) 与纯 JSON
    out = []
    for chunk in body.split("\n\n"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith("event:") or chunk.startswith("data:"):
            data = "\n".join(l[5:].strip() for l in chunk.splitlines() if l.startswith("data:"))
        else:
            data = chunk
        if not data:
            continue
        try:
            out.append(json.loads(data))
        except json.JSONDecodeError:
            pass
    return (out[-1] if out else {}), sid2


def call_tool(name, arguments, tok):
    _, sid = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": PROTO, "capabilities": {},
                             "clientInfo": {"name": "hermes-af", "version": "1.0"}}}, None, tok)
    rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid, tok)
    res, _ = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                  "params": {"name": name, "arguments": arguments}}, sid, tok)
    if "error" in res:
        sys.exit("MCP 错误: " + json.dumps(res["error"], ensure_ascii=False)[:500])
    content = res.get("result", {}).get("content", [])
    return "".join(c.get("text", "") for c in content)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--app-id", default=APP_ID)
    p.add_argument("--from", dest="df", required=True)
    p.add_argument("--to", dest="dt", required=True)
    p.add_argument("--groupings", nargs="+", default=["Ad", "Campaign"])
    p.add_argument("--metrics", nargs="+", default=["Installs", "Revenue:8:cumulative"])
    p.add_argument("--rows", type=int, default=300)
    p.add_argument("--out", default="af_data/material/af_agg.csv")
    a = p.parse_args()

    metrics = []
    for m in a.metrics:
        bits = m.split(":")
        d = {"metric_name": bits[0]}
        if len(bits) > 1 and bits[1]:
            d["period"] = bits[1]
        if len(bits) > 2 and bits[2]:
            d["aggregation_type"] = bits[2]
        metrics.append(d)

    q = {"app_ids": [a.app_id], "start_date": a.df, "end_date": a.dt,
         "groupings": a.groupings, "metrics": metrics, "row_count": a.rows}
    txt = call_tool("analytics_fetch_aggregated_data", {"query": q}, token())
    data, _, meta = txt.partition("## Metadata:")
    csv_part = data.split("## Data:", 1)[-1].strip().rstrip(";").strip()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(csv_part, encoding="utf-8-sig")
    import json as _json
    (_meta := out.parent / (out.stem + "_meta.json")).write_text(
        _json.dumps({"from": a.df, "to": a.dt, "groupings": a.groupings,
                     "metrics": metrics, "metadata": meta.strip()}, ensure_ascii=False),
        encoding="utf-8")
    n = len([l for l in csv_part.splitlines() if l.strip()])
    print(f"WROTE {out}  ({n} 行含表头)")
    print("metadata:", meta.strip()[:400])


if __name__ == "__main__":
    main()
