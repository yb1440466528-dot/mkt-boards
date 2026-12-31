# -*- coding: utf-8 -*-
"""素材效果看板（Apple 风格版）：读取 material_analysis.json + asset_map.json → 自包含 HTML"""
import json, os

BASE = os.path.expanduser('~/appsflyer')
J = os.path.join(BASE, 'af_data/material/material_analysis.json')
A = os.path.join(BASE, 'af_data/material/asset_map.json')
OUT = os.path.join(BASE, os.environ.get('CF_OUT_MB', 'dashboard/momo_material_board_2026-12-15.html'))
SUF = os.environ.get('CF_SUFFIX', '')

D = json.load(open(J, encoding='utf-8'))
_thumbs = os.path.join(BASE, 'dashboard/assets/thumb')
ASSET_VER = str(int(max([os.path.getmtime(os.path.join(_thumbs, f)) for f in os.listdir(_thumbs)] or [0])))

# 今日刷新额度（与 refresh_data.py 同一份状态）
import datetime
Q = {'used': 0, 'max': 3, 'costAgg': 3, 'costRaw': 1, 'limAgg': 24, 'limRaw': 12}
_st = os.path.join(BASE, 'af_data/refresh_state.json')
if os.path.exists(_st):
    try:
        _s = json.load(open(_st, encoding='utf-8'))
        if _s.get('date') == datetime.date.today().isoformat():
            Q['used'] = int(_s.get('used', 0))
    except Exception:
        pass
amap = json.load(open(A, encoding='utf-8')) if os.path.exists(A) else {}

# 留存（AF 官方按素材 + 付费用户近似）
_RETJ = os.path.join(BASE, 'af_data/material/retention_by_ad.json')
RET = {}
if os.path.exists(_RETJ):
    try:
        RET = json.load(open(_RETJ, encoding='utf-8')).get('by_ad', {})
    except Exception:
        RET = {}


def _norm_asset(n):
    n = (n or '').strip().lower()
    for ext in ('.mp4', '.mov', '.jpg', '.jpeg', '.png', '.webp'):
        if n.endswith(ext):
            n = n[:-len(ext)]
    return n.replace(' ', '').replace('_', '')


for _r in D.get('rows', []):
    _k = _norm_asset(_r.get('name'))
    _v = RET.get(_k)
    if _v:
        _r['pay_d1'] = _v.get('pay_d1')
        _r['pay_d3'] = _v.get('pay_d3')
        _r['pay_d7'] = _v.get('pay_d7')
        _r['ret_d1'] = _v.get('ret_d1')
        _r['ret_d3'] = _v.get('ret_d3')
        _r['ret_d7'] = _v.get('ret_d7')

_meta = D.get('meta', {})
def _md(x):
    return (x or '')[5:].replace('-', '.')
FMT_WIN = f"{_md(_meta.get('inst_from'))}–{_md(_meta.get('inst_to'))}"
_sw = str(_meta.get("spend_window") or "").replace("~", "–").split("–")
FMT_SPEND = (f"{_md(_sw[0])}–{_md(_sw[1])}" if len(_sw) == 2 and _sw[0] else FMT_WIN)
FMT_TO = _md(_meta.get('event_to'))

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>千倍返還 · 素材效果复盘{SUF}</title>
<style>
:root{
  --bg:#fff; --bg-alt:#f5f5f7; --ink:#1d1d1f; --ink2:#6e6e73; --ink3:#86868b;
  --line:#d2d2d7; --line2:#e8e8ed; --blue:#0071e3; --green:#34c759; --orange:#ff9500;
  --red:#ff3b30; --purple:#af52de; --black:#000;
}
*{box-sizing:border-box;-webkit-font-smoothing:antialiased}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Segoe UI Variable Display","Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
  font-size:16px;line-height:1.5;letter-spacing:-0.01em}
.num{font-variant-numeric:tabular-nums;letter-spacing:-0.03em}
a{color:var(--blue);text-decoration:none}

/* ---------- 导航 ---------- */
.nav{position:sticky;top:0;z-index:60;background:rgba(255,255,255,.78);
  backdrop-filter:saturate(180%) blur(20px);-webkit-backdrop-filter:saturate(180%) blur(20px);
  border-bottom:1px solid rgba(0,0,0,.08)}
.nav-in{max-width:1120px;margin:0 auto;padding:0 22px;height:52px;display:flex;align-items:center;gap:22px}
.brand{font-size:15px;font-weight:600;letter-spacing:-.01em}
.brand span{color:var(--ink3);font-weight:400}
.navlinks{display:flex;gap:20px;margin-left:auto}
.navlinks a{color:var(--ink2);font-size:12.5px;transition:color .2s}
.navlinks a:hover{color:var(--ink)}
.navlinks a.on{color:var(--ink);font-weight:600}
.tagpill{font-size:11.5px;color:var(--ink2);border:1px solid var(--line);border-radius:980px;padding:4px 11px;white-space:nowrap}
.daterange{display:flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:980px;
  padding:3px 10px 3px 12px;background:#fff}
.daterange .dl{font-size:10.5px;color:var(--ink3);white-space:nowrap}
.daterange input[type=date]{border:none;background:transparent;font-family:inherit;font-size:12px;color:var(--ink);
  padding:2px 0;width:116px;outline:none;font-variant-numeric:tabular-nums}
.daterange input[type=date]:focus{color:var(--blue)}
.daterange .dash{color:var(--ink3);font-size:11px}
.daterange .fixwin{font-size:11.5px;color:var(--ink2);white-space:nowrap}
.daterange .sep{width:1px;height:13px;background:var(--line2)}
@media(max-width:860px){.daterange .dl{display:none}}
.rfbtn{font-family:inherit;font-size:12px;color:#fff;background:var(--blue);border:none;border-radius:980px;
  padding:6px 14px;cursor:pointer;font-weight:500;transition:background .2s,transform .15s}
.rfbtn:hover{background:#0077ed}
.rfbtn:active{transform:scale(.97)}
.rfbtn.dim{background:#e8e8ed;color:#86868b;cursor:not-allowed}


.t10title{font-size:18px;margin:40px 0 6px;font-weight:650;letter-spacing:-.01em}
.t10sub{font-size:12.5px;color:var(--ink2);margin:0 0 14px;line-height:1.65}
.t10box{border:1px solid var(--line);border-radius:16px;padding:12px 8px 4px;background:#fff}
.t10box svg{width:100%;display:block}
.t10tip{position:fixed;pointer-events:none;background:#1d1d1f;color:#fff;font-size:12px;padding:8px 10px;border-radius:10px;opacity:0;transition:opacity .12s;z-index:99;line-height:1.5;white-space:nowrap;display:flex;align-items:center;gap:10px;box-shadow:0 8px 24px rgba(0,0,0,.28)}
.t10tip img{width:56px;height:56px;border-radius:8px;object-fit:cover;background:#3a3a3c;display:block}
.t10tip .tt-play{position:absolute;left:0;top:0;width:56px;height:56px;display:flex;align-items:center;justify-content:center;color:#fff;font-size:14px;text-shadow:0 1px 4px rgba(0,0,0,.8)}
.t10tip .tt-wrap{position:relative}
.t10box{position:relative}
.t10note{font-size:12px;color:var(--ink3);margin:8px 2px 0;line-height:1.7}

.score{margin:8px 0 10px}
.score-top{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;flex-wrap:wrap;margin-bottom:22px}
.score .big-n{font-size:clamp(56px,8vw,84px);line-height:.95;font-weight:700;letter-spacing:-.04em;font-variant-numeric:tabular-nums;color:var(--ink)}
.score .big-n.ok{color:#1d9d5a}
.score .big-l{font-size:13px;color:var(--ink2);margin-top:8px;letter-spacing:.02em}
.score .side{text-align:right;padding-bottom:6px}
.score .gap{font-size:19px;font-weight:600;letter-spacing:-.01em;color:#d0342c}
.score .gap.ok{color:#1d9d5a}
.score .gap-sub{font-size:12.5px;color:var(--ink3);margin-top:6px;font-variant-numeric:tabular-nums}
.bar{position:relative;display:flex;height:16px;border-radius:99px;background:#ececf0;overflow:hidden}
.bar i{display:block;height:100%}
.bar .s1{background:linear-gradient(90deg,#0a84ff,#0071e3)}
.bar .s2{background:linear-gradient(90deg,#34c759,#1d9d5a)}
.bar .mark{position:absolute;right:0;top:0;bottom:0;width:2px;background:#fff;opacity:.9}
.barleg{display:flex;gap:22px;flex-wrap:wrap;font-size:12.5px;color:var(--ink2);margin-top:12px;font-variant-numeric:tabular-nums}
.barleg i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:7px;vertical-align:1px}
.barleg .muted{color:var(--ink3)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:0;margin-top:30px;
 border-top:1px solid var(--line)}
.kpis>div{padding:18px 22px 0 0;border-right:1px solid var(--line)}
.kpis>div:last-child{border-right:none}
.kpis b{display:block;font-size:22px;font-weight:650;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.kpis span{display:block;font-size:12px;color:var(--ink2);margin-top:5px}

.h1s{font-size:clamp(24px,3vw,32px);line-height:1.1;letter-spacing:-.02em;margin:0 0 24px;font-weight:700}
.cards4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(min-width:760px){.cards4{grid-template-columns:repeat(4,minmax(0,1fr))}}
.card4{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 18px;
  box-shadow:0 1px 2px rgba(0,0,0,.04)}
.card4 .lab{font-size:12.5px;color:var(--ink2);margin-bottom:10px;display:flex;align-items:center;gap:6px}
.card4 .lab i{width:8px;height:8px;border-radius:3px;display:inline-block}
.card4 .lab i.ph{background:transparent}
.card4 .val{font-size:clamp(22px,2.6vw,28px);font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;color:var(--ink)}
.card4 .val.ok{color:#1d9d5a}
.card4 .val.warn{color:#d0342c}
.card4 .val.mid{color:#c77700}
.card4 .sub{font-size:12px;color:var(--ink3);margin-top:8px;font-variant-numeric:tabular-nums}
.staticsnap{font-size:11.5px;color:var(--ink3);border:1px dashed var(--line);border-radius:980px;padding:4px 12px;white-space:nowrap}
/* 刷新弹窗 */
.rm{position:fixed;inset:0;z-index:210;background:rgba(0,0,0,.42);display:none;align-items:center;justify-content:center;padding:24px;backdrop-filter:blur(6px)}
.rm.on{display:flex}
.rm-box{background:#fff;border-radius:22px;max-width:460px;width:100%;padding:28px 26px 22px;box-shadow:0 30px 70px rgba(0,0,0,.3)}
.rm-box h3{margin:0 0 6px;font-size:19px;letter-spacing:-.02em}
.rm-box p{margin:0 0 16px;font-size:13px;color:var(--ink2);line-height:1.6}
.rm-q{border:1px solid var(--line2);border-radius:14px;padding:14px 16px;margin-bottom:16px;font-size:12.5px}
.rm-q .l{display:flex;justify-content:space-between;padding:5px 0;color:var(--ink2)}
.rm-q .l b{color:var(--ink);font-variant-numeric:tabular-nums}
.rm-q .l.warn b{color:#ff3b30}
.rm-bar{height:6px;border-radius:99px;background:#f0f0f2;margin:10px 0 2px;overflow:hidden}
.rm-bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#0071e3,#34c759)}
.rm-act{display:flex;gap:10px;justify-content:flex-end;margin-top:18px}
.rm-act button{font-family:inherit;font-size:13px;border-radius:980px;padding:9px 18px;cursor:pointer;border:1px solid var(--line);background:#fff;color:var(--ink)}
.rm-act button.p{background:var(--blue);color:#fff;border-color:var(--blue)}
.rm-act button.p:hover{background:#0077ed}
.rm-cmd{margin-top:12px;background:#f5f5f7;border-radius:10px;padding:10px 12px;font-family:ui-monospace,"SF Mono",Consolas,monospace;
  font-size:11.5px;color:#1d1d1f;word-break:break-all;display:none}
.rm-cmd.on{display:block}
.rm-status{font-size:12.5px;color:var(--ink2);margin:4px 0 8px;display:flex;align-items:center;gap:9px;min-height:18px}
.rm-status .spin{width:13px;height:13px;border-radius:50%;border:2px solid #d2d2d7;border-top-color:#0071e3;
  animation:sp .8s linear infinite;display:none}
.rm-status.run .spin{display:inline-block}
@keyframes sp{to{transform:rotate(360deg)}}
.rm-log{font-family:ui-monospace,"SF Mono",Consolas,monospace;font-size:10.5px;line-height:1.55;color:var(--ink3);
  background:#f5f5f7;border-radius:10px;padding:10px 12px;max-height:150px;overflow:auto;display:none;white-space:pre-wrap}
.rm-log.on{display:block}
.rm-status.err{color:#ff3b30}
.rm-status.ok{color:#248a3d}
@media(max-width:720px){.navlinks{display:none}}

/* ---------- 版心 ---------- */
.wrap{max-width:1120px;margin:0 auto;padding:0 22px}
section{padding:90px 0}
section.tight{padding:64px 0}
section.dark{background:var(--black);color:#f5f5f7}
section.dark .eyebrow{color:#86868b}
section.dark h2{color:#f5f5f7}

/* ---------- Hero ---------- */
.hero{padding:96px 0 72px}
.eyebrow{font-size:13px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--blue);margin:0 0 14px}
h1{font-size:clamp(40px,6.2vw,76px);line-height:1.04;letter-spacing:-.035em;font-weight:700;margin:0 0 20px}
h1 em{font-style:normal;color:var(--ink3)}
.lede{font-size:clamp(17px,2vw,21px);line-height:1.45;color:var(--ink2);max-width:640px;margin:0 0 26px;letter-spacing:-.01em}
.verdict{margin:0 0 46px}
.verdict .v1{display:flex;align-items:center;gap:11px;font-size:clamp(23px,2.7vw,32px);
  font-weight:600;letter-spacing:-.025em;line-height:1.2;color:var(--ink)}
.verdict .v1 b{color:#ff3b30;font-variant-numeric:tabular-nums}
.verdict.ok .v1 b{color:#248a3d}
.verdict .dotr{width:9px;height:9px;border-radius:50%;background:#ff3b30;flex:none}
.verdict.ok .dotr{background:#34c759}
.verdict .v2{font-size:13px;color:var(--ink3);margin-top:9px;padding-left:20px;font-variant-numeric:tabular-nums}
.verdict .v3{display:flex;align-items:center;gap:12px;margin-top:14px;padding-left:20px}
.verdict .track{width:min(360px,60vw);height:6px;border-radius:99px;background:#e8e8ed;overflow:hidden}
.verdict .fill{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#ff9500,#ff3b30)}
.verdict.ok .fill{background:linear-gradient(90deg,#34c759,#248a3d)}
.verdict .pc{font-size:11.5px;color:var(--ink3);font-variant-numeric:tabular-nums;white-space:nowrap}
.heronums{display:flex;flex-wrap:wrap;gap:0 54px;border-top:1px solid var(--line2);padding-top:34px}
.warnbar{display:none;background:rgba(255,59,48,.06);border:1px solid rgba(255,59,48,.2);color:#c0392b;
  border-radius:14px;padding:12px 16px;font-size:12.5px;margin:0 0 26px;line-height:1.6;max-width:720px}
.warnbar.on{display:block}
.warnbar b{color:#a93226}
.heronums>div{padding:0 0 6px}
.heronums .n{font-size:clamp(30px,4vw,46px);font-weight:600;line-height:1.1;letter-spacing:-.035em;color:#1d1d1f}
.heronums .sec{margin-left:0;padding-left:0}
.heronums .sec:first-of-type{margin-left:22px;padding-left:22px;border-left:1px solid var(--line2)}
.heronums .sec .n{font-size:clamp(22px,2.4vw,28px);font-weight:500;color:var(--ink2)}
.heronums .sec .l{font-size:11.5px}
.heronums .n.hl{color:var(--blue)}
.heronums .n.warn{color:var(--red)}
.heronums .l{font-size:12.5px;color:var(--ink3);margin-top:6px}

/* ---------- 卡片/网格 ---------- */
h2{font-size:clamp(26px,3.4vw,40px);line-height:1.12;letter-spacing:-.03em;font-weight:700;margin:0 0 10px}
.sub{color:var(--ink2);font-size:15.5px;max-width:660px;margin:0 0 38px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
@media(min-width:0px) and (max-width:820px){.grid2{grid-template-columns:1fr}}
.card{background:#fff;border:1px solid var(--line2);border-radius:22px;padding:28px 26px 18px;
  box-shadow:0 1px 3px rgba(0,0,0,.04);transition:box-shadow .3s,transform .3s}
.card:hover{box-shadow:0 12px 34px rgba(0,0,0,.08)}
.card h3{margin:0 0 6px;font-size:16px;font-weight:600;letter-spacing:-.01em}
.card .cd{color:var(--ink3);font-size:12.5px;margin-bottom:14px}
.dark .card{background:#1d1d1f;border-color:#2b2b2e;box-shadow:none}
.legend{display:flex;gap:16px;font-size:12px;color:var(--ink3);margin-bottom:8px;flex-wrap:wrap}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:1px}

/* ---------- 素材墙 ---------- */
.wall{display:grid;grid-template-columns:repeat(auto-fill,minmax(178px,1fr));gap:18px;margin-top:34px}
.tile{position:relative;border-radius:18px;overflow:hidden;background:#1d1d1f;cursor:pointer;
  border:1px solid #2b2b2e;transition:transform .35s cubic-bezier(.2,.8,.2,1),box-shadow .35s}
.tile:hover{transform:translateY(-6px);box-shadow:0 22px 44px rgba(0,0,0,.5)}
.tile .ph{display:block;width:100%;aspect-ratio:4/5;object-fit:cover;background:#2b2b2e}
.tile .ph.empty{display:flex;align-items:center;justify-content:center;color:#6e6e73;font-size:11px;text-align:center;padding:14px}
.tile .ov{position:absolute;inset:auto 0 0 0;padding:34px 12px 12px;
  background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.82) 62%)}
.tile .tn{font-size:11.5px;line-height:1.35;color:#f5f5f7;height:2.7em;overflow:hidden}
.tile .tm{font-size:10.5px;color:#a1a1a6;margin-top:5px;font-variant-numeric:tabular-nums}
.tile .badge{position:absolute;top:10px;right:10px;font-size:11px;font-weight:600;padding:3px 8px;border-radius:980px;
  background:rgba(0,0,0,.55);backdrop-filter:blur(8px);color:#fff;font-variant-numeric:tabular-nums}
.tile .badge.good{background:rgba(52,199,89,.9);color:#00230c}
.tile .badge.bad{background:rgba(255,59,48,.85);color:#fff}
.tile .play{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);
  width:44px;height:44px;border-radius:50%;background:rgba(0,0,0,.45);backdrop-filter:blur(6px);
  display:flex;align-items:center;justify-content:center;color:#fff;font-size:14px;pointer-events:none}

/* ---------- 表格 ---------- */
.tools{display:flex;gap:10px;margin:26px 0 16px;flex-wrap:wrap}
input,select,button{font-family:inherit;font-size:13px;color:var(--ink);background:#fff;
  border:1px solid var(--line);border-radius:980px;padding:9px 16px;outline:none;transition:border-color .2s,box-shadow .2s}
input:focus,select:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(0,113,227,.15)}
input[type=search]{flex:1;min-width:200px}
button{cursor:pointer;font-weight:500}
button:hover{border-color:var(--ink3)}
.tblwrap{overflow-x:auto;border:1px solid var(--line2);border-radius:18px;background:#fff;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:12.5px}
#tb{min-width:1030px;font-variant-numeric:tabular-nums}
#tb th{text-align:center;white-space:nowrap;line-height:1.3;padding:10px 3px;font-weight:500;color:#6e6e73;background:#fff;border-bottom:1px solid #d2d2d7}
#tb td{text-align:center;white-space:nowrap;padding:9px 3px;font-size:11px}
#tb th{font-size:11px}
#tb th:first-child,#tb td:first-child{text-align:left;position:sticky;left:0;z-index:2;background:#fff}
#tb thead th:first-child{z-index:3}
#tb tbody tr:nth-child(even) td,#tb tbody tr:nth-child(even) td:first-child{background:#fbfbfd}
#tb tbody tr:hover td,#tb tbody tr:hover td:first-child{background:#f2f2f5}
#tb tfoot td{background:#fafafa;font-weight:600;border-top:1px solid #d2d2d7}
#tb td.l{white-space:normal}
#tb .mname{display:block;max-width:128px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
th,td{padding:11px 14px;text-align:right;border-bottom:1px solid var(--line2);white-space:nowrap;
  font-variant-numeric:tabular-nums}
th{background:#fbfbfd;color:var(--ink3);font-weight:500;font-size:11px;letter-spacing:.05em;text-transform:uppercase;
  position:sticky;top:0;cursor:pointer;z-index:2}
th:hover{color:var(--ink)}
th.l,td.l{text-align:left}
tbody tr{transition:background .15s}
tbody tr:hover{background:#f5f5f7}
tfoot td{font-weight:600;background:#fbfbfd;border-top:1px solid var(--line)}
.cell{display:flex;align-items:center;gap:10px;min-width:0}
.thumb{width:38px;height:38px;border-radius:9px;object-fit:cover;flex:none;background:#f5f5f7;
  border:1px solid var(--line2);cursor:zoom-in;transition:transform .2s,box-shadow .2s}
.thumb:hover{transform:scale(1.12);box-shadow:0 6px 16px rgba(0,0,0,.16)}
.thumb-wrap{position:relative;flex:none;width:38px;height:38px}
.thumb-wrap .mini-play{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  color:#fff;font-size:11px;text-shadow:0 1px 3px rgba(0,0,0,.8);pointer-events:none}
.thumb-wrap.empty .thumb{display:flex;align-items:center;justify-content:center;color:#c7c7cc;font-size:9px;cursor:default}
.mname{max-width:340px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kind{font-size:11px;color:var(--ink3)}
.kind.v{color:var(--purple)}
.pill{font-size:11px;padding:2px 9px;border-radius:980px;background:#f5f5f7;color:var(--ink2)}
.pill.purchase{background:rgba(0,113,227,.1);color:#0062c4}
.pill.install{background:rgba(255,149,0,.14);color:#b86e00}
.roi-good{color:#248a3d;font-weight:600}
.roi-mid{color:#b86e00;font-weight:600}
.roi-bad{color:var(--red);font-weight:600}
.roilegend{display:flex;gap:14px;flex-wrap:wrap;font-size:10.5px;color:var(--ink3);margin:2px 0 8px}
.roilegend i{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px;vertical-align:1px}

/* ---------- 排行榜 ---------- */
.ranklist{margin-top:2px}
.rrow{display:grid;grid-template-columns:46px minmax(0,1fr) 96px;gap:11px;align-items:center;
  padding:7px 4px;border-bottom:1px solid var(--line2);cursor:pointer;border-radius:8px;transition:background .15s}
.rrow:last-child{border-bottom:none}
.rrow:hover{background:#f5f5f7}
.rthumb{position:relative}
.rthumb img{width:46px;height:46px;border-radius:10px;object-fit:cover;border:1px solid var(--line2);display:block;
  box-shadow:inset 0 0 0 1px rgba(0,0,0,.05);
  transition:transform .18s,box-shadow .18s}
.rrow:hover .rthumb img{transform:scale(1.08);box-shadow:0 4px 12px rgba(0,0,0,.16)}
.rthumb.imgfail{background:#f5f5f7;border-radius:10px;border:1px dashed #d2d2d7}
.rthumb .vp{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  color:#fff;font-size:9px;text-shadow:0 1px 3px rgba(0,0,0,.85);pointer-events:none}
.rroi{font-size:13px}
.rroi small{display:block;font-size:9.5px;color:var(--ink3);font-weight:400;margin-top:3px;white-space:nowrap}
.note{font-size:10.5px;color:var(--ink3);margin:6px 0 2px;line-height:1.5}
.rthumb span:not(.vp){display:flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:10px;
  background:#f5f5f7;color:#c7c7cc;font-size:11px}
.rmain{min-width:0}
.rname{font-size:11.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rbar{display:flex;height:8px;border-radius:99px;overflow:hidden;background:transparent;margin:5px 0 4px}
.rbar i{display:block;height:100%}
.rbar .b1{background:#0071e3}
.rbar .b2{background:#34c759}
.rbar .b3{background:#1d1d1f}
.rsub{font-size:10.5px;color:var(--ink3);font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rsub b{color:var(--ink);font-weight:600}
.rroi{font-size:13px;font-weight:600;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}

/* ---------- 悬停预览 ---------- */
#hoverPrev{position:fixed;z-index:150;pointer-events:none;opacity:0;transform:translateY(8px) scale(.97);
  transition:opacity .18s cubic-bezier(.2,.8,.2,1),transform .18s cubic-bezier(.2,.8,.2,1);
  border-radius:16px;overflow:hidden;background:#000;box-shadow:0 22px 60px rgba(0,0,0,.4);width:212px}
#hoverPrev.on{opacity:1;transform:none}
#hoverPrev img{display:block;width:100%;height:auto;min-height:170px;max-height:290px;object-fit:cover}
#hoverPrev .lbl{position:absolute;left:0;right:0;bottom:0;padding:22px 10px 8px;font-size:10px;line-height:1.35;
  color:#fff;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.82) 55%);
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#hoverPrev .tagp{position:absolute;top:8px;left:8px;font-size:9.5px;padding:2px 7px;border-radius:99px;
  background:rgba(0,0,0,.55);color:#fff;backdrop-filter:blur(6px)}

/* ---------- 灯箱 ---------- */
.lb{position:fixed;inset:0;z-index:200;background:rgba(0,0,0,.92);display:none;
  align-items:center;justify-content:center;padding:32px;backdrop-filter:blur(14px)}
.lb.on{display:flex}
.lb-in{max-width:min(880px,94vw);width:100%;text-align:center}
.lb-media{max-height:68vh;display:flex;align-items:center;justify-content:center}
.lb-media img,.lb-media video{max-width:100%;max-height:68vh;border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,.6);background:#000}
.lb-vwrap{display:flex;flex-direction:column;align-items:center;gap:10px;max-width:100%}
.lb-vwrap video{max-height:62vh}
.lb-hint{font-size:11.5px;color:#86868b}
.lb-hint a{color:#2997ff}
.lb-cap{color:#f5f5f7;font-size:14px;margin-top:18px;font-weight:500}
.lb-meta{color:#86868b;font-size:12.5px;margin-top:8px;font-variant-numeric:tabular-nums}
.lb-x{position:fixed;top:22px;right:26px;width:40px;height:40px;border-radius:50%;border:none;
  background:rgba(255,255,255,.14);color:#fff;font-size:20px;cursor:pointer;line-height:1;backdrop-filter:blur(8px)}
.lb-x:hover{background:rgba(255,255,255,.26)}
.lb-nav{position:fixed;top:50%;transform:translateY(-50%);width:46px;height:46px;border-radius:50%;border:none;
  background:rgba(255,255,255,.12);color:#fff;font-size:18px;cursor:pointer}
.lb-nav:hover{background:rgba(255,255,255,.24)}
.lb-prev{left:20px}.lb-next{right:20px}

/* ---------- 入场动效 ---------- */
.rv{opacity:0;transform:translateY(16px);transition:opacity .8s cubic-bezier(.2,.8,.2,1),transform .8s cubic-bezier(.2,.8,.2,1)}
.rv.in{opacity:1;transform:none}
@media(prefers-reduced-motion:reduce){.rv{opacity:1;transform:none;transition:none}}

/* ---------- 页脚 ---------- */
footer{background:#fff;border-top:1px solid var(--line2);color:var(--ink2);font-size:12px;line-height:1.85;padding:52px 0 64px}
footer b{color:var(--ink);font-weight:600}
footer code{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:11.5px;color:var(--ink)}
.fn{max-width:760px}
</style></head><body>

<nav class="nav"><div class="nav-in">
  <div class="brand">千倍返還 <span>· 素材效果复盘{SUF}</span></div>
  <div class="navlinks">
    <a href="#overview" class="on">概览</a><a href="#types">类型对比</a><a href="#wall">素材墙</a><a href="#rank">排行</a><a href="#detail">明细</a>
  </div>
  <div class="daterange">
    <span class="fixwin">安装 __FMT_WIN__</span>
    <span class="sep"></span>
    <span class="dl">数据至</span>
    <input type="date" id="dTo">
  </div>
  <button class="rfbtn" id="rfBtn">↻ 刷新数据</button>
</div></nav>

<div class="wrap">
  <section class="hero" id="overview">
    <p class="eyebrow">素材复盘 · 投放 __FMT_SPEND__ · 数据至 __FMT_TO__</p>
    <h1 class="h1s">总览</h1>
    <div class="warnbar" id="warnbar"></div>
    <div class="score" id="score"></div>
  </section>
</div>

<section class="tight" style="background:var(--bg-alt)" id="types"><div class="wrap">
  <h2>视频还是图片？</h2>
  <div class="grid2">
    <div class="card">
      <h3>收入结构 · 视频 vs 图片</h3>
      <div class="legend"><span><span class="dot" style="background:#0071e3"></span>充值</span><span><span class="dot" style="background:#34c759"></span>广告回收</span></div>
      <div id="chartKind"></div>
    </div>
    <div class="card">
      <h3>收入结构 · purchase vs install</h3>
      <div class="legend"><span><span class="dot" style="background:#0071e3"></span>充值</span><span><span class="dot" style="background:#34c759"></span>广告回收</span></div>
      <div id="chartBh"></div>
    </div>
  </div>

  <h3 class="t10title">Top素材ROI趋势与预测</h3>
  <p class="t10sub">横轴是「安装后第几天」（D0＝安装当天）。实线＝已观察，虚线＝按最近几天日均收入外推。鼠标移到线上看是哪条素材，点一下就打开素材预览。每条素材的收入按它自己的全部广告系列汇总（充值 + 广告回收）；红色虚线是回本线 130%。</p>
  <div class="t10box"><svg id="tc10" viewBox="0 0 1040 460" preserveAspectRatio="none"></svg></div>
  <div class="t10tip" id="t10tip"></div>
  <h3 class="t10title" style="margin-top:34px">按首日 ROI 推测的曲线</h3>
  <p class="t10sub">只用 D0（安装当天）的 ROI 推测整条曲线：先按本批素材做线性标定 <b>D__MAXD__ ROI ≈ __CAL_A__ × D0 + __CAL_B__</b>，再套组合的成熟度形状（D1 ×__MULT_D1__、D2 ×__MULT_D2__…D__MAXD__ ×__MULT_D8__）展开。图中只画推测曲线；右侧标签给出「推测 D__MAXD__ / 实际 D__MAXD__」，平均偏差约 6 个百分点。</p>
  <div class="t10box"><svg id="tc10b" viewBox="0 0 1040 420" preserveAspectRatio="none"></svg></div>
</div></section>

<section class="dark" id="wall"><div class="wrap">
  <p class="eyebrow">Creative Wall</p>
  <h2>把素材摆出来看。</h2>
  <p class="sub" style="color:#86868b">按总收入排的前 12 条。点任意一张看大图 / 播放预览片段。</p>
  <div class="wall" id="wallGrid"></div>
</div></section>

<section id="rank"><div class="wrap">
  <p class="eyebrow">Ranking</p>
  <h2>收入榜与效率图。</h2>
  <p class="sub">左边是总收入 Top 15，条形按「充值 + 广告回收」拆分，长度＝总收入；右边看花费与 ROI —— 越靠右下越像「花钱多但回不来」。两边都能点素材看预览。</p>
  <div class="grid2">
    <div class="card">
      <h3>总收入 TOP 15</h3>
      <div class="cd">点缩略图可预览原素材，右侧数字为 ROI</div>
      <div class="legend">
        <span><span class="dot" style="background:#0071e3"></span>充值 IAP</span>
        <span><span class="dot" style="background:#34c759"></span>广告回收</span>
        <span style="color:#86868b">条形长度＝总收入</span>
      </div>
      <div class="roilegend">
        <span><i style="background:#248a3d"></i>ROI ≥ 130% 已回本</span>
        <span><i style="background:#b86e00"></i>65% – 130% 接近回本</span>
        <span><i style="background:#ff3b30"></i>&lt; 50% 明显亏</span>
      </div>
      <div id="chartTop" class="ranklist"></div>
    </div>
    <div class="card">
      <h3>花费 TOP 15</h3>
      <div class="cd">钱花在哪，回来的有多少</div>
      <div class="legend">
        <span><span class="dot" style="background:#1d1d1f"></span>花费</span>
        <span style="color:#86868b">条形长度＝花费</span>
      </div>
      <div class="roilegend">
        <span><i style="background:#248a3d"></i>ROI ≥ 130% 已回本</span>
        <span><i style="background:#b86e00"></i>65% – 130% 接近回本</span>
        <span><i style="background:#ff3b30"></i>&lt; 50% 明显亏</span>
      </div>
      <div id="chartSpend" class="ranklist"></div>
    </div>
  </div>

  <div class="card" style="margin-top:22px">
    <h3>花费 vs ROI</h3>
    <div class="cd">横轴花费（对数），纵轴 ROI，红色虚线为回本线 ROI = 1.3；越靠右下越像「花钱多但回不来」</div>
    <div class="legend">
      <span><span class="dot" style="background:#af52de"></span>视频</span>
      <span><span class="dot" style="background:#0071e3"></span>图片</span>
      <span style="color:#86868b">· 点圆点看素材</span>
    </div>
    <div id="chartScatter"></div>
    <div class="note">纵轴到 3 为止，ROI &gt; 3 的点压顶显示（刻度标 3+）；圆点大小＝总收入。</div>
  </div>
</div></section>

<section class="tight" style="background:var(--bg-alt);padding-bottom:96px" id="detail"><div class="wrap">
  <h2>素材明细</h2>
  <p class="sub">只列花费 ≥ $10 的素材（自然量不计入）。点缩略图可预览原素材，金额均为 USD。</p>
  <div class="tools">
    <input type="search" id="q" placeholder="搜索素材名…">
    <select id="fk"><option value="">全部类型</option><option value="视频">视频</option><option value="图片">图片</option></select>
    <select id="fb"><option value="">全部行为</option><option value="purchase">purchase</option><option value="install">install</option></select>
    <select id="ord">
      <option value="total_rev">按总收入</option><option value="spend">按花费</option>
      <option value="roi">按 ROI</option><option value="iap">按充值</option>
      <option value="adrev">按广告回收</option><option value="cpi">按 CPI</option>
    </select>
    <button id="csv">导出 CSV</button>
  </div>
  <div class="tblwrap"><table id="tb">
    <thead><tr>
      <th class="l">素材</th><th class="l">类型</th><th class="l">行为</th>
      <th>花费</th><th title="Meta 报告的安装数">Meta</th><th title="AF 归因安装数">AF</th><th>CPI</th>
      <th>充值</th><th>广告回收</th><th>总收入</th><th>ROI</th>
      <th title="付过钱的用户，安装后第 1 天仍活跃占比">付费次留 D1</th><th title="付过钱的用户，第 3 天">付费 D3</th><th title="付过钱的用户，第 7 天">付费 D7</th>
      <th title="该素材全部用户，安装后第 1 天仍活跃占比（AF 官方口径）">次留 D1</th><th title="全部用户，第 3 天">次留 D3</th><th title="全部用户，第 7 天">次留 D7</th>
      <th>CPM</th><th>CTR</th><th title="LTV = 累计收入 ÷ 第一天(D0)收入">LTV</th>
    </tr></thead>
    <tbody></tbody><tfoot></tfoot>
  </table></div>
  <p class="sub" id="tblNote" style="margin-top:12px"></p>
</div></section>

<footer><div class="wrap"><div class="fn" id="foot"></div></div></footer>

<div class="rm" id="rm">
  <div class="rm-box">
    <h3>刷新数据</h3>
    <p>安装窗口 <b>__FMT_WIN__</b>（跟着数据截止日走，每天自动延长）。在导航栏选「数据至」，AF 的群组报表和原始数据都会拉到那一天，再重算看板。每次刷新消耗 AF 报告额度，已按额度上限约 38% 设了每日次数保护。</p>
    <div class="rm-q" id="rmQ"></div>
    <div class="rm-status" id="rmStatus"></div>
    <div class="rm-log" id="rmLog"></div>
    <div class="rm-cmd" id="rmCmd">cd ~/appsflyer &amp;&amp; python refresh_data.py</div>
    <div class="rm-act">
      <button id="rmCancel">取消</button>
      <button class="p" id="rmGo">开始刷新</button>
    </div>
  </div>
</div>

<div class="lb" id="lb">
  <button class="lb-x" id="lbx">×</button>
  <button class="lb-nav lb-prev" id="lbp">‹</button>
  <button class="lb-nav lb-next" id="lbn">›</button>
  <div class="lb-in">
    <div class="lb-media" id="lbMedia"></div>
    <div class="lb-cap" id="lbCap"></div>
    <div class="lb-meta" id="lbMeta"></div>
  </div>
</div>

<script>
const D = __DATA__, AMAP = __AMAP__, PD = __PD__;
const AV = (location.protocol==='http:'||location.protocol==='https:') ? '?v=__AV__' : '';
const rows = D.rows, T = D.totals, M = D.meta;
const usd=(n,d=0)=>n===null||n===undefined?'—':'$'+Number(n).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const int=n=>n===null||n===undefined||n===0?'—':Math.round(n).toLocaleString('en-US');
const pct=n=>n===null||n===undefined?'—':(n*100).toFixed(0)+'%';
const roiPct=v=>'ROI '+Math.round((v||0)*100)+'%';
const fmtMD=v=>String(v||'').slice(5).replace('-','.');
const esc=s=>String(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

// 首屏卡片：与「海外测试复盘」完全同一口径（8 项）
(function(){
  const BE=1.3, spend=T.spend||1, r=T.roi, ok=r>=BE;
  const gap=Math.max(spend*BE-T.total,0);
  const paidInst=rows.filter(x=>x.name&&x.spend>0).reduce((a,b)=>a+(b.af_inst||0),0)||T.af_inst;
  const organicInst=Math.max(0,(T.af_inst||0)-paidInst);
  const iapPaid=rows.filter(x=>x.name&&x.spend>0).reduce((a,b)=>a+(b.iap||0),0);
  const iapOrg=Math.max(0,(T.iap||0)-iapPaid);
  const pt=(PD&&PD.totals)||{};
  const instPaid=pt.inst_af_paid!=null?pt.inst_af_paid:paidInst;
  const cpiP=pt.cpi_purchase!=null?pt.cpi_purchase:(spend/(instPaid||1));
  const cpiI=pt.cpi_install||0;
  const payRate=pt.pay_rate_unique!=null?pt.pay_rate_unique:null;
  const maxD=(PD&&PD.meta&&PD.meta.max_d)!=null?PD.meta.max_d:(M.max_d||0);
  document.getElementById('score').innerHTML=`
    <div class="cards4">
      <div class="card4">
        <div class="lab"><i class="ph"></i>总花费</div>
        <div class="val">${usd(spend)}</div>
        <div class="sub">付费安装 ${int(instPaid)} · CPI $${Number(cpiP).toFixed(2)}${organicInst>0?'（另有自然量 '+int(organicInst)+'）':''}</div>
      </div>
      <div class="card4">
        <div class="lab"><i style="background:#0071e3"></i>充值回收</div>
        <div class="val">${usd(T.iap)}</div>
        <div class="sub">占总回收 ${(T.iap/T.total*100).toFixed(0)}%${iapOrg>0.5?'（素材 '+usd(iapPaid)+' · 自然 '+usd(iapOrg)+'）':''}</div>
      </div>
      <div class="card4">
        <div class="lab"><i style="background:#34c759"></i>广告回收</div>
        <div class="val">${usd(T.adrev)}</div>
        <div class="sub">占总回收 ${(T.adrev/T.total*100).toFixed(0)}%</div>
      </div>
      <div class="card4">
        <div class="lab"><i class="ph"></i>广告新增（AF）</div>
        <div class="val">${int(instPaid)}</div>
        <div class="sub">付费安装（AF 归因）</div>
      </div>
      <div class="card4">
        <div class="lab"><i class="ph"></i>CPI · purchase</div>
        <div class="val">$${Number(cpiP).toFixed(2)}</div>
        <div class="sub">付费安装口径</div>
      </div>
      <div class="card4">
        <div class="lab"><i class="ph"></i>CPI · install</div>
        <div class="val">${cpiI?'$'+Number(cpiI).toFixed(2):'—'}</div>
        <div class="sub">${cpiI?'install 计划':'本轮无 install 计划'}</div>
      </div>
      <div class="card4">
        <div class="lab"><i class="ph"></i>付费率</div>
        <div class="val">${payRate!=null?(payRate*100).toFixed(1)+'%':'—'}</div>
        <div class="sub">付费用户 ÷ 付费安装</div>
      </div>
      <div class="card4">
        <div class="lab"><i class="ph"></i>累计 ROI（D${maxD}）</div>
        <div class="val ${r>=BE?'ok':(r>=0.65?'mid':'warn')}">${(r*100).toFixed(1)}%</div>
        <div class="sub">${ok?'超 130% 回本线 +'+usd(T.total-spend*BE):'距 130% 回本线还差 '+usd(gap)}</div>
      </div>
    </div>`;
})();

// ---------- 共用 ----------
const byKind = D.by_kind, byBh = D.by_behavior;
const V = byKind['视频'], P = byKind['图片'], PU = byBh['purchase'], IN = byBh['install'];
const roi = o => (o.iap+o.adrev)/o.spend;
const cpi = o => o.spend/o.fb_inst;
const NS='http://www.w3.org/2000/svg';
function el(t,a={}){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;}
function svg(w,h){return el('svg',{viewBox:`0 0 ${w} ${h}`,width:'100%',style:'height:auto;display:block'});}

// ---------- 收入结构条 ----------
function incomeBars(host, groups){
  const W=560, rowH=92, H=rowH*groups.length+6, PL=92, PR=70, PT=6;
  const iw=W-PL-PR, maxV=Math.max(...groups.map(g=>g.iap+g.adrev))||1;
  const s=svg(W,H);
  groups.forEach((g,i)=>{
    const y=PT+i*rowH;
    const v1=(g.iap||0), v2=(g.adrev||0);
    const w1=iw*v1/maxV, w2=iw*v2/maxV;
    const tot=(v1+v2)||1;
    s.appendChild(el('text',{x:0,y:y+28,fill:'#1d1d1f','font-size':14,'font-weight':600})).textContent=g.label;
    if(!(g.spend>0)){
      s.appendChild(el('rect',{x:PL,y:y+10,width:iw,height:22,rx:11,fill:'#f5f5f7'}));
      s.appendChild(el('text',{x:PL+12,y:y+26,fill:'#86868b','font-size':12})).textContent='本轮未投放';
      s.appendChild(el('text',{x:W-2,y:y+26,fill:'#86868b','font-size':15,'font-weight':700,'text-anchor':'end'})).textContent='—';
      return;
    }
    s.appendChild(el('rect',{x:PL,y:y+10,width:iw,height:22,rx:11,fill:'#f5f5f7'}));
    s.appendChild(el('rect',{x:PL,y:y+10,width:Math.max(w1,2),height:22,rx:11,fill:'#0071e3'}));
    s.appendChild(el('rect',{x:PL+w1,y:y+10,width:Math.max(w2,2),height:22,rx:11,fill:'#34c759'}));
    const rr=roi(g);
    s.appendChild(el('text',{x:W-2,y:y+26,fill:rr>=BE?'#1d9d5a':(rr>=0.65?'#c77700':'#d0342c'),'font-size':15,'font-weight':700,'text-anchor':'end'})).textContent=isFinite(rr)?roiPct(rr):'—';
    // 收入构成写清楚：金额 + 占比
    const tx=el('text',{x:PL,y:y+52,'font-size':12,'font-weight':600});
    const t1=el('tspan',{fill:'#0071e3'});
    t1.textContent='充值 $'+Math.round(v1).toLocaleString();
    const t2=el('tspan',{fill:'#34c759',dx:12});
    t2.textContent='广告 $'+Math.round(v2).toLocaleString();
    const t3=el('tspan',{fill:'#86868b',dx:12,'font-weight':400});
    t3.textContent='合计 $'+Math.round(tot).toLocaleString();
    tx.appendChild(t1);tx.appendChild(t2);tx.appendChild(t3);
    s.appendChild(tx);
  });
  host.innerHTML='';host.appendChild(s);
}

incomeBars(document.getElementById('chartKind'),[{label:'视频',...V},{label:'图片',...P}]);
incomeBars(document.getElementById('chartBh'),[{label:'purchase 系',...PU},{label:'install 系',...IN}]);

// ---------- 排行榜（收入 / 花费 共用渲染） ----------
const roiCls0 = v => v>=1.3?'roi-good':(v>=0.65?'roi-mid':'roi-bad');
const incRows = [...rows].sort((a,b)=>b.total_rev-a.total_rev).slice(0,15);
const spendRows = [...rows].sort((a,b)=>b.spend-a.spend).slice(0,15);

function rankHTML(list, mode){
  const maxV = (mode==='spend'? list[0].spend : list[0].total_rev) || 1;
  return list.map(r=>{
    const a = AMAP[r.name]||{};
    const th = a.thumb
      ? `<img src="${a.thumb}${AV}" alt="" onerror="this.style.visibility='hidden';this.parentNode.classList.add('imgfail')">${r.kind==='视频'?'<span class="vp">▶</span>':''}`
      : `<span>—</span>`;
    let bar, sub;
    if(mode==='spend'){
      bar = `<i class="b3" style="width:${Math.max(100*r.spend/maxV,.5)}%"></i>`;
      sub = `收入 <b>$${r.total_rev.toFixed(0)}</b> · 充值 $${r.iap.toFixed(0)} · 广告 $${r.adrev.toFixed(0)}`;
    } else {
      const w1 = Math.max(100*r.iap/maxV,.5), w2 = Math.max(100*r.adrev/maxV,.5);
      bar = `<i class="b1" style="width:${w1}%"></i><i class="b2" style="width:${w2}%"></i>`;
      sub = `收入 <b>$${r.total_rev.toFixed(0)}</b> ＝ 充值 <b>$${r.iap.toFixed(0)}</b> + 广告 <b>$${r.adrev.toFixed(0)}</b>`;
    }
    return `<div class="rrow" data-name="${esc(r.name)}">
      <div class="rthumb">${th}</div>
      <div class="rmain">
        <div class="rname" title="${esc(r.name)}">${esc(r.name||'自然量')}</div>
        <div class="rbar">${bar}</div>
        <div class="rsub">${sub}</div>
      </div>
      <div class="rroi ${roiCls0(r.roi||0)}">${roiPct(r.roi)}<small>花 $${r.spend.toLocaleString('en-US',{maximumFractionDigits:0})}</small></div>
    </div>`;
  }).join('');
}
function wireRank(id, list){
  const box = document.getElementById(id);
  box.onclick = e => {
    const row = e.target.closest('.rrow'); if(!row) return;
    const r = rows.find(x=>x.name===row.dataset.name); if(!r || !AMAP[r.name]) return;
    list = list.filter(x=>AMAP[x.name]); cur = Math.max(0, list.indexOf(r)); openLB(r);
  };
}
// 悬停大图预览
const HP = document.createElement('div');
HP.id = 'hoverPrev';
document.body.appendChild(HP);
let hpName = null, hpX = 0, hpY = 0;
function showPrev(r, x, y){
  const a = AMAP[r.name];
  if(!a || !a.thumb) return;
  if(hpName !== r.name){
    hpName = r.name;
    HP.innerHTML = `<img src="${a.thumb}${AV}" alt="">
      <div class="tagp">${r.kind}</div>
      <div class="lbl">${esc(r.name)}</div>`;
  }
  hpX = x; hpY = y;
  HP.classList.add('on');
  placePrev(x, y);
  const im = HP.querySelector('img');
  if(im && !im.complete) im.onload = () => placePrev(hpX, hpY);
}
function placePrev(x, y){
  const w = 212, h = HP.offsetHeight || 270;
  const left = (x + w + 28 > window.innerWidth) ? x - w - 20 : x + 20;
  HP.style.left = Math.max(8, left) + 'px';
  HP.style.top  = Math.min(Math.max(10, y - h/2), window.innerHeight - h - 10) + 'px';
}
function hidePrev(){ HP.classList.remove('on'); hpName = null; }
['chartTop','chartSpend'].forEach(id=>{
  const box = document.getElementById(id);
  box.addEventListener('mousemove', e=>{
    const row = e.target.closest('.rrow');
    if(!row){ hidePrev(); return; }
    const r = rows.find(x=>x.name===row.dataset.name);
    if(r) showPrev(r, e.clientX, e.clientY);
  });
  box.addEventListener('mouseleave', hidePrev);
});
window.addEventListener('scroll', hidePrev, {passive:true});

document.getElementById('chartTop').innerHTML = rankHTML(incRows,'rev');
document.getElementById('chartSpend').innerHTML = rankHTML(spendRows,'spend');
wireRank('chartTop', incRows);
wireRank('chartSpend', spendRows);

// ---------- 散点 ----------
(function(){
  const pts=rows.filter(r=>r.spend>0&&r.fb_inst>0);
  const W=1120,H=400,PL=52,PR=22,PT=16,PB=42;
  const iw=W-PL-PR,ih=H-PT-PB,CAP=3;
  const xs=pts.map(r=>Math.log10(Math.max(r.spend,1)));
  const x0=Math.floor(Math.min(...xs)),x1=Math.ceil(Math.max(...xs));
  const xOf=v=>PL+iw*(Math.log10(Math.max(v,1))-x0)/(x1-x0);
  const yOf=r=>PT+ih-ih*Math.min(r||0,CAP)/CAP;
  const s=svg(W,H);
  [0,.5,1,1.5,2,2.5,3].forEach(v=>{
    s.appendChild(el('line',{x1:PL,y1:yOf(v),x2:W-PR,y2:yOf(v),stroke:'#f0f0f2'}));
    s.appendChild(el('text',{x:PL-7,y:yOf(v)+4,fill:'#86868b','font-size':11,'text-anchor':'end'})).textContent=v===CAP?'300%+':Math.round(v*100)+'%';
  });
  s.appendChild(el('text',{x:PL-7,y:PT-2,fill:'#86868b','font-size':10,'text-anchor':'end'})).textContent='ROI';
  const ticks=[];
  for(let p=x0;p<=x1;p++)[1,3].forEach(m=>{const v=m*Math.pow(10,p);if(v>=1&&v<=Math.pow(10,x1))ticks.push(v);});
  ticks.forEach(v=>{
    const x=xOf(v);
    s.appendChild(el('text',{x:x,y:H-18,fill:'#86868b','font-size':11,'text-anchor':'middle'})).textContent='$'+(v>=1000?(v/1000)+'k':v);
  });
  s.appendChild(el('line',{x1:PL,y1:yOf(1.3),x2:W-PR,y2:yOf(1.3),stroke:'#ff3b30','stroke-dasharray':'4 4','stroke-width':1}));
  s.appendChild(el('text',{x:W-PR,y:yOf(1.3)-5,fill:'#ff3b30','font-size':10,'text-anchor':'end'})).textContent='ROI = 130%';
  s.appendChild(el('text',{x:PL+iw/2,y:H-2,fill:'#86868b','font-size':11,'text-anchor':'middle'})).textContent='素材花费（USD，对数轴）';
  const mx=Math.max(...pts.map(p=>p.total_rev));
  pts.forEach(r=>{
    const c=r.kind==='视频'?'#af52de':'#0071e3';
    const dot=el('circle',{cx:xOf(r.spend),cy:yOf(r.roi||0),r:3+13*Math.sqrt(r.total_rev/mx),
      fill:c,opacity:.35,stroke:c,'stroke-width':.8,style:'cursor:pointer'});
    dot.setAttribute('data-name', r.name);
    const tt=el('title'); tt.textContent=`${r.name||'自然量'}\n${roiPct(r.roi)} · 花费 $${r.spend.toFixed(0)} · 收入 $${r.total_rev.toFixed(0)}`;
    dot.appendChild(tt);
    s.appendChild(dot);
  });
  s.addEventListener('click', e=>{
    const n = e.target.getAttribute && e.target.getAttribute('data-name');
    if(!n) return;
    const r = rows.find(x=>x.name===n);
    if(!r || !AMAP[r.name]) return;
    list = pts.filter(x=>AMAP[x.name]); cur = Math.max(0, list.indexOf(r)); openLB(r);
  });
  document.getElementById('chartScatter').innerHTML='';document.getElementById('chartScatter').appendChild(s);
})();

// ---------- 素材墙 ----------
const wallRows=[...rows].filter(r=>r.name).sort((a,b)=>b.total_rev-a.total_rev).slice(0,12);
document.getElementById('wallGrid').innerHTML=wallRows.map((r,i)=>{
  const a=AMAP[r.name]||{};
  const ph=a.thumb?`<img class="ph" src="${a.thumb}${AV}" alt="">`:`<div class="ph empty">原文件<br>未收录</div>`;
  const rv=r.roi||0;
  return `<div class="tile" data-i="${i}">
    ${ph}
    ${r.kind==='视频'?'<div class="play">▶</div>':''}
    <div class="badge ${rv>=1.3?'good':'bad'}">${rv.toFixed(2)}</div>
    <div class="ov"><div class="tn">${esc(r.name)}</div>
      <div class="tm">收入 $${Math.round(r.total_rev)} · 花费 $${Math.round(r.spend)}</div></div>
  </div>`;
}).join('');

// ---------- 灯箱 ----------
const LB=document.getElementById('lb'),LBM=document.getElementById('lbMedia'),
      LBC=document.getElementById('lbCap'),LBT=document.getElementById('lbMeta');
let cur=0, list=[];
function fileUrl(p){return 'file:///'+encodeURI(String(p||'').replace(/\\/g,'/'));}
function openLB(r){
  const a=AMAP[r.name]||{};
  if(!a.thumb) return;
  if(a.kind==='视频'&&(a.web||a.clip)){
    const vsrc=(a.web||a.clip)+AV;      // 默认播放完整视频
    LBM.innerHTML = `<div class="lb-vwrap">
      <video src="${vsrc}" poster="${a.thumb}${AV}" controls autoplay playsinline
             ${a.web?'':'loop muted'}></video>
      <div class="lb-hint">完整视频 · ${a.web
        ? `<a href="${a.web}${AV}" target="_blank">新窗口打开 ↗</a>`
        : `<a href="${fileUrl(a.source)}" target="_blank">打开原始视频（本机路径）↗</a>`}</div></div>`;
  } else {
    LBM.innerHTML = a.full?`<img src="${a.full}${AV}" alt="">`:'';
  }
  LBC.textContent=r.name;
  LBT.innerHTML=`花费 $${r.spend.toLocaleString()} · 充值 $${r.iap.toLocaleString()} · 广告 $${r.adrev.toLocaleString()} · 总收入 $${r.total_rev.toLocaleString()} · ${roiPct(r.roi)}`;
  LB.classList.add('on');document.body.style.overflow='hidden';
}
function closeLB(){LB.classList.remove('on');LBM.innerHTML='';document.body.style.overflow='';}
document.getElementById('lbx').onclick=closeLB;
LB.onclick=e=>{if(e.target===LB)closeLB();};
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeLB();});
document.getElementById('wallGrid').onclick=e=>{
  const t=e.target.closest('.tile'); if(!t)return;
  const r=wallRows[+t.dataset.i]; list=wallRows; cur=+t.dataset.i; openLB(r);
};
document.getElementById('lbp').onclick=e=>{e.stopPropagation();cur=(cur-1+list.length)%list.length;openLB(list[cur]);};
document.getElementById('lbn').onclick=e=>{e.stopPropagation();cur=(cur+1)%list.length;openLB(list[cur]);};

// ---------- 表格 ----------
const tbody=document.querySelector('#tb tbody'),tfoot=document.querySelector('#tb tfoot');
let S={k:'total_rev',d:-1},Q='',FK='',FB='';
const roiCls=v=>v>=1.3?'roi-good':(v>=0.65?'roi-mid':'roi-bad');
function cellThumb(r){
  const a=AMAP[r.name]||{};
  if(!a.thumb) return `<div class="thumb-wrap empty"><div class="thumb">—</div></div>`;
  return `<div class="thumb-wrap"><img class="thumb" src="${a.thumb}${AV}" alt=""
    data-name="${esc(r.name)}" onerror="this.style.visibility='hidden'">${r.kind==='视频'?'<span class="mini-play">▶</span>':''}</div>`;
}
const MIN_SPEND=10;   // 素材明细：花费低于 10 不展示（自然量行保留）
function render(){
  let l=rows.filter(r=>r.spend>=MIN_SPEND)
    .filter(r=>(!Q||r.name.toLowerCase().includes(Q.toLowerCase()))&&(!FK||r.kind===FK)&&(!FB||r.behavior===FB));
  l.sort((a,b)=>{const av=a[S.k]??-1,bv=b[S.k]??-1;return (av>bv?1:av<bv?-1:0)*S.d;});
  tbody.innerHTML=l.map(r=>`<tr>
    <td class="l"><div class="cell">${cellThumb(r)}<span class="mname" title="${esc(r.name)}">${r.name||'（自然量 / 未归因投放）'}</span></div></td>
    <td class="l"><span class="kind ${r.kind==='视频'?'v':''}">${r.kind}</span></td>
    <td class="l"><span class="pill ${r.behavior}">${r.behavior}</span></td>
    <td>${usd(r.spend,2)}</td><td>${int(r.fb_inst)}</td><td>${int(r.af_inst)}</td>
    <td>${r.cpi?usd(r.cpi,2):'—'}</td>
    <td>${usd(r.iap,2)}</td><td>${usd(r.adrev,2)}</td>
    <td><b>${usd(r.total_rev,2)}</b></td>
    <td class="${roiCls(r.roi||0)}">${r.roi?roiPct(r.roi):'—'}</td>
    <td>${pct(r.pay_d1)}</td><td>${pct(r.pay_d3)}</td><td>${pct(r.pay_d7)}</td>
    <td>${pct(r.ret_d1)}</td><td>${pct(r.ret_d3)}</td><td>${pct(r.ret_d7)}</td>
    <td>${r.cpm?usd(r.cpm,2):'—'}</td><td>${r.ctr?r.ctr.toFixed(2)+'%':'—'}</td>
    <td>${r.d0_rev?(r.total_rev/r.d0_rev).toFixed(2):'—'}</td></tr>`).join('');
  const t=k=>l.reduce((s,r)=>s+(r[k]||0),0);
  const org=rows.find(r=>!r.name);
  const orgRev=org?org.total_rev:0;
  const note=document.getElementById('tblNote');
  if(note) note.innerHTML = '本表合计不含自然量（未归因）收入 <b>'+usd(orgRev,0)+'</b>；'
    + '全站总收入（含自然量）见页面顶部。';

  tfoot.innerHTML=`<tr><td class="l">合计 ${l.length} 条</td><td></td><td></td>
    <td>${usd(t('spend'),2)}</td><td>${int(t('fb_inst'))}</td><td>${int(t('af_inst'))}</td><td></td>
    <td>${usd(t('iap'),2)}</td><td>${usd(t('adrev'),2)}</td><td>${usd(t('total_rev'),2)}</td>
    <td>${t('spend')?(t('total_rev')/t('spend')).toFixed(2):'—'}</td>
    <td colspan="6" style="text-align:right;color:#86868b">留存按素材单独计算，不做合计</td>
    <td></td><td></td><td></td></tr>`;
}
const keys=['name','kind','behavior','spend','fb_inst','af_inst','cpi','iap','adrev','total_rev','roi','pay_d1','pay_d3','pay_d7','ret_d1','ret_d3','ret_d7','cpm','ctr','ltv'];
document.querySelectorAll('#tb thead th').forEach((th,i)=>th.onclick=()=>{
  const k=keys[i]; if(S.k===k)S.d*=-1; else S={k,d:-1}; render();
});
document.getElementById('q').oninput=e=>{Q=e.target.value;render();};
document.getElementById('fk').onchange=e=>{FK=e.target.value;render();};
document.getElementById('fb').onchange=e=>{FB=e.target.value;render();};
document.getElementById('ord').onchange=e=>{const v=e.target.value;S={k:v,d:v==='cpi'?1:-1};render();};
document.getElementById('csv').onclick=()=>{
  const head=['素材','类型','行为','花费','安装Meta','安装AF','CPI','充值','广告回收','总收入','ROI',
              '付费次留D1','付费D3','付费D7','次留D1','次留D3','次留D7','CPM','CTR','LTV'];
  const nz=v=>v==null?'':v;
  const lines=[head.join(',')].concat(rows.map(r=>[
    `"${r.name}"`, r.kind, r.behavior, r.spend, r.fb_inst, r.af_inst, nz(r.cpi),
    r.iap, r.adrev, r.total_rev, nz(r.roi),
    nz(r.pay_d1), nz(r.pay_d3), nz(r.pay_d7), nz(r.ret_d1), nz(r.ret_d3), nz(r.ret_d7),
    nz(r.cpm), nz(r.ctr), (r.d0_rev ? (r.total_rev/r.d0_rev).toFixed(2) : '')
  ].join(',')));
  const b=new Blob([String.fromCharCode(0xFEFF)+lines.join('\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='千倍素材分析.csv';a.click();
};
tbody.addEventListener('click',e=>{
  const img=e.target.closest('.thumb[data-name]'); if(!img)return;
  const r=rows.find(x=>x.name===img.dataset.name); if(!r)return;
  list=rows.filter(x=>AMAP[x.name]); cur=list.indexOf(r); openLB(r);
});
render();

document.getElementById('foot').innerHTML=`
<b>口径</b>　花费 / 安装(Meta) 取自素材表（Meta 花费窗口 ${String(M.spend_window||'').replace(/-/g,'.').replace('~','–')}，之后无花费）；安装(AF) 与充值取 <b>AF 群组报表</b>（充值取 LTV 累计（截至数据截止日），安装日 ${fmtMD(M.inst_from)}–${fmtMD(M.inst_to)}，观察至 ${fmtMD(M.event_to)}）；
广告回收取 AF 原始数据 <code>af_ad_impression</code> 的 Event Value → <code>eventRevenue</code>。总收入 = 充值 + 广告回收，ROI = 总收入 / 花费。<br>
<b>对照</b>　同窗口若用原始数据 <code>af_purchase</code> 汇总，充值只有 ${usd(T.iap_raw,2)}（安装 ${int(T.inst_raw)}），比群组口径少 ${usd(T.iap-T.iap_raw,2)} —— 所以充值一律以群组报表为准。<br>
<b>注意</b>　花费只到 ${fmtMD(M.inst_to)}（素材表覆盖范围），之后没有花费数据；充值/广告回收会随观察日继续增长。低花费素材的 ROI 会被单个大额付费用户放大，别当稳定结论。
视频预览为 8 秒转码片段，非原始清晰度。素材原文件未收录的条目在缩略图位置显示「原文件未收录」。`;

// ---------- 数据截止日选择器 ----------
(function(){
  const t = document.getElementById('dTo');
  const today = new Date();
  const pad = n => String(n).padStart(2, '0');
  const iso = `${today.getFullYear()}-${pad(today.getMonth()+1)}-${pad(today.getDate())}`;
  t.value = M.event_to || iso;
  t.min = M.inst_to || '2026-12-12';
  t.max = iso;
})();

// ---------- 刷新按钮（额度提示 + 真刷新） ----------
const QUOTA = __QUOTA__;
(function(){
  const btn=document.getElementById('rfBtn'), rm=document.getElementById('rm');
  const stat=document.getElementById('rmStatus'), logEl=document.getElementById('rmLog'), go=document.getElementById('rmGo');
  const left = Math.max(0, QUOTA.max - QUOTA.used);
  const pctAgg = QUOTA.used*QUOTA.costAgg/QUOTA.limAgg*100, pctRaw = QUOTA.used*QUOTA.costRaw/QUOTA.limRaw*100;
  document.getElementById('rmQ').innerHTML = `
    <div class="l"><span>安装窗口（固定）</span><b>12.07 – 12.12</b></div>
    <div class="l"><span>今日剩余刷新次数</span><b>${left} / ${QUOTA.max} 次</b></div>
    <div class="l"><span>聚合报表额度（每 app 每天 ${QUOTA.limAgg} 次）</span><b>已用 ${QUOTA.used*QUOTA.costAgg} 次 · ${pctAgg.toFixed(0)}%</b></div>
    <div class="l"><span>原始导出额度（每 app 每天 ${QUOTA.limRaw} 份）</span><b>已用 ${QUOTA.used*QUOTA.costRaw} 份 · ${pctRaw.toFixed(0)}%</b></div>
    <div class="l"><span>每次刷新消耗</span><b>${QUOTA.costAgg} 次聚合 + ${QUOTA.costRaw} 份原始</b></div>`;
    if(left===0){ btn.classList.add('dim'); btn.textContent='今日刷新次数已用完'; }
  else { btn.textContent = `↻ 刷新数据（今日剩 ${left} 次）`; }

  btn.onclick = ()=>{
    rm.classList.add('on'); go.disabled = false;
    go.textContent = svcOK ? '开始刷新' : '复制刷新命令';
    const dt = document.getElementById('dTo').value;
    stat.className = 'rm-status';
    stat.textContent = `将拉取 ${fmtMD(M.inst_from)}–${fmtMD(M.inst_to)} 的安装、数据截止 ` + dt + ' 的群组报表与原始数据';
    logEl.classList.remove('on'); logEl.textContent = '';
  };

  // 本地服务是否可用（file:// 打开时不可用，降级为复制命令）
  let svcOK = false;
  if(location.protocol==='http:'||location.protocol==='https:'){
    fetch('/api/status').then(r=>r.json())
      .then(()=>{ svcOK=true; go.textContent='开始刷新'; })
      .catch(()=>{ svcOK=false; go.textContent='复制刷新命令'; });
  } else {
    go.textContent='复制刷新命令';
  }

  async function poll(){
    try{
      const st = await (await fetch('/api/status')).json();
      const tail = st.log.slice(-8).join('\n');
      logEl.textContent = tail; logEl.classList.add('on');
      logEl.scrollTop = logEl.scrollHeight;
      if(st.status==='running'){
        stat.className='rm-status run';
        stat.innerHTML='<span class="spin"></span>正在从 AF 拉数并重算，约 40–60 秒…';
        setTimeout(poll, 1500); return;
      }
      if(st.status==='done'){
        stat.className='rm-status ok';
        stat.innerHTML='✓ 刷新完成，正在重新载入页面…';
        setTimeout(()=>location.reload(), 1200); return;
      }
      stat.className='rm-status err';
      stat.innerHTML='✗ 刷新失败（退出码 '+st.rc+'），详情见下方日志';
      go.disabled=false; go.textContent='重新刷新';
    }catch(e){
      stat.className='rm-status err';
      stat.innerHTML='✗ 连不上本地服务（服务已停止）';
      logEl.classList.add('on'); logEl.textContent='在终端运行：cd ~/appsflyer && python server.py';
    }
  }

  go.onclick = async ()=>{
    if(!svcOK){
      try{ await navigator.clipboard.writeText('cd ~/appsflyer && python server.py'); }catch(e){}
      stat.className='rm-status err';
      stat.innerHTML='页面是从本地文件打开的，按钮无法执行脚本';
      logEl.classList.add('on');
      logEl.textContent='先在终端启动本地服务：\ncd ~/appsflyer && python server.py\n然后用 http://127.0.0.1:8765/ 打开看板，按钮就能点了。\n（命令已复制）';
      return;
    }
    go.disabled=true; go.textContent='刷新中…';
    stat.className='rm-status run';
    stat.innerHTML='<span class="spin"></span>已开始，正在拉数据…';
    try{
      const DRY = location.search.includes('dry=1');
      const dt = document.getElementById('dTo').value;
      if(!dt){
        stat.className = 'rm-status err';
        stat.textContent = '✗ 请先选一个数据截止日';
        go.disabled = false; go.textContent = '开始刷新'; return;
      }
      const qs = new URLSearchParams({to: dt});
      if(DRY) qs.set('dry', '1');
      const r = await fetch('/api/refresh?' + qs.toString(), {method:'POST'});
      if(!r.ok){ const j = await r.json().catch(()=>({})); stat.className='rm-status err';
        stat.textContent='✗ '+(j.msg||'已有任务在运行'); go.disabled=false; go.textContent='重新刷新'; return; }
      poll();
    }catch(e){
      stat.className='rm-status err'; stat.textContent='✗ 请求失败：'+e;
      go.disabled=false; go.textContent='重新刷新';
    }
  };
  document.getElementById('rmCancel').onclick = ()=> rm.classList.remove('on');
  rm.onclick = e => { if(e.target===rm) rm.classList.remove('on'); };
})();

// 导航当前项
(function(){
  const links=[...document.querySelectorAll('.navlinks a')];
  const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
  const spy=new IntersectionObserver(es=>{
    es.forEach(e=>{ if(e.isIntersecting){ links.forEach(l=>l.classList.remove('on')); const l=map.get(e.target.id); if(l)l.classList.add('on'); } });
  },{rootMargin:'-45% 0px -50% 0px'});
  document.querySelectorAll('section[id]').forEach(s=>spy.observe(s));
})();

// 静态托管（GitHub Pages）：刷新按钮改为触发 Actions 工作流
(function(){
  if(!window.__STATIC_DEPLOY__) return;
  const b = document.getElementById('rfBtn');
  const GH = window.__GH_REFRESH__ || null;
  if(!b) return;
  const rm = document.getElementById('rm');
  const stat = document.getElementById('rmStatus');
  const logEl = document.getElementById('rmLog');
  const go = document.getElementById('rmGo');
  // 线上只留一个刷新按钮：去掉日期控件
  const dr = document.querySelector('.daterange');
  if(dr) dr.remove();
  b.textContent = '↻ 刷新数据';
  if(!GH || !GH.token){                       // 没配 token：按钮仍在，点了给提示
    b.onclick = ()=>{
      rm.classList.add('on');
      stat.className = 'rm-status err';
      stat.textContent = '✗ 未配置刷新凭证，请联系维护人更新 token';
      logEl.classList.remove('on');
      go.style.display = 'none';
    };
    document.getElementById('rmCancel').onclick = ()=> rm.classList.remove('on');
    rm.onclick = e => { if(e.target===rm) rm.classList.remove('on'); };
    return;
  }
  b.onclick = ()=>{
    rm.classList.add('on');
    stat.className = 'rm-status';
    stat.textContent = `将重新拉取 AF 数据（安装窗口 ${fmtMD(M.inst_from)}–${fmtMD(M.inst_to)}，数据截止 ${fmtMD(M.event_to)}），约 1–2 分钟，完成后本页自动更新。`;
    logEl.classList.remove('on'); logEl.textContent = '';
    go.disabled = false; go.textContent = '开始刷新';
  };
  document.getElementById('rmCancel').onclick = ()=> rm.classList.remove('on');
  rm.onclick = e => { if(e.target===rm) rm.classList.remove('on'); };

  const api = (path, opt={}) => fetch('https://api.github.com' + path, {
    ...opt,
    headers: {
      'Authorization': 'Bearer ' + GH.token,
      'Accept': 'application/vnd.github+json',
      'Content-Type': 'application/json'
    }
  });

  go.onclick = async ()=>{
    go.disabled = true; go.textContent = '刷新中…';
    stat.className = 'rm-status run';
    stat.innerHTML = '<span class="spin"></span>正在触发 GitHub Actions…';
    logEl.classList.add('on'); logEl.textContent = '';
    try{
      const r = await api(`/repos/${GH.repo}/actions/workflows/${GH.wf}/dispatches`, {
        method: 'POST', body: JSON.stringify({ ref: 'main' })
      });
      if(!r.ok){
        const t = await r.text();
        throw new Error(r.status + ' ' + t.slice(0,120));
      }
      const started = Date.now();
      stat.innerHTML = '<span class="spin"></span>已提交，等待 GitHub 开始执行…';
      const tick = async ()=>{
        const mins = Math.round((Date.now()-started)/1000);
        try{
          const j = await (await api(`/repos/${GH.repo}/actions/runs?event=workflow_dispatch&per_page=1`)).json();
          const run = j.workflow_runs && j.workflow_runs[0];
          if(run){
            const st = run.status; // queued / in_progress / completed
            const cn = {queued:'排队中', in_progress:'执行中', completed:'已完成'}[st] || st;
            stat.innerHTML = `<span class="spin"></span>${cn}（已 ${mins} 秒）· 拉数 → 重算 → 加密 → 发布`;
            if(st === 'completed'){
              if(run.conclusion === 'success'){
                stat.className = 'rm-status ok';
                stat.innerHTML = '✓ 刷新完成，正在重新载入页面…';
                setTimeout(()=>location.reload(), 2500);
                return;
              }
              stat.className = 'rm-status err';
              stat.innerHTML = '✗ 刷新失败（' + (run.conclusion||'') + '），请稍后重试或联系维护人';
              go.disabled = false; go.textContent = '重新刷新';
              return;
            }
          }
        }catch(e){ /* 轮询失败就继续 */ }
        if(mins > 240){
          stat.className = 'rm-status err';
          stat.innerHTML = '✗ 超过 4 分钟仍未完成，请到 Actions 页面查看';
          go.disabled = false; go.textContent = '重新刷新';
          return;
        }
        setTimeout(tick, 6000);
      };
      setTimeout(tick, 6000);
    }catch(e){
      stat.className = 'rm-status err';
      stat.textContent = '✗ 触发失败：' + e.message;
      go.disabled = false; go.textContent = '重试';
    }
  };
})();

// 入场动效
if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches){
  const io=new IntersectionObserver(es=>es.forEach(e=>{
    if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}
  }),{threshold:.08,rootMargin:'0px 0px -8% 0px'});
  document.querySelectorAll('section .card').forEach(n=>{ n.classList.add('rv'); io.observe(n); });
  setTimeout(()=>document.querySelectorAll('.rv').forEach(n=>n.classList.add('in')),1500);
}

// 锚点平滑（键盘可访问）
document.querySelectorAll('.navlinks a').forEach(a=>a.addEventListener('click',e=>{
  const t=document.querySelector(a.getAttribute('href'));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth',block:'start'});}
}));


/* ===== Top素材 ROI 趋势（按安装后天数，支持悬停） ===== */
(function(){
  const T = __COHORT10__;
  if(!T || !T.materials || !T.materials.length) return;
  const NS='http://www.w3.org/2000/svg';
  const mk=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;};
  const M=T.meta, MS=T.materials;
  const nAct=M.days.length, nFc=M.fc_days.length, total=nAct+nFc;
  const xlabs=M.days.map(d=>'D'+d).concat(M.fc_days.map(d=>'D'+d));
  const C={green:'#1d9d5a',red:'#d0342c',grid:'#ececf0'};
  const pal=['#0071e3','#1d9d5a','#c77700','#d0342c','#5e5ce6','#00a3a3','#af52de','#8e8e93','#8b6f00','#0b7285'];
  const dp=pts=>pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  const shortName=n=>n.replace(/\.(mp4|jpg|jpeg|png)$/i,'').split('-').slice(0,2).join('-');
  const CAP=1.25;
  const shown=MS.filter(m=>m.roi_now<=CAP);

  const svg=document.getElementById('tc10'),W=1040,H=460,pad={l:58,r:210,t:20,b:38};
  const yMax=1.5;
  const X=i=>pad.l+i*(W-pad.l-pad.r)/(total-1);
  const Y=v=>H-pad.b-(v/yMax)*(H-pad.t-pad.b);
  const tip=document.getElementById('t10tip');

  for(let v=0;v<=yMax+1e-9;v+=0.25){
    svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:C.grid,'stroke-width':1}));
    const t=mk('text',{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }
  {const step=Math.ceil(xlabs.length/9); const idxs=[];
   for(let i=0;i<xlabs.length;i+=step) idxs.push(i);
   const last=xlabs.length-1;
   if(idxs[idxs.length-1]!==last){ if(last-idxs[idxs.length-1]===1) idxs.pop(); idxs.push(last); }
   idxs.forEach(i=>{
     const t=mk('text',{x:X(i),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'});
     t.textContent=xlabs[i];svg.appendChild(t);
   });}
  svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:H-pad.b,y2:H-pad.b,stroke:'#d2d2d7','stroke-width':1}));

  svg.appendChild(mk('rect',{x:X(nAct-1),y:pad.t-6,width:W-pad.r-X(nAct-1)+6,height:H-pad.b-pad.t+6,fill:'#f5f5f7','fill-opacity':.75}));
  svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:C.red,'stroke-opacity':.55,'stroke-width':1.5,'stroke-dasharray':'6 4'}));
  const rl=mk('text',{x:pad.l+4,y:Y(1.3)-7,'font-size':11,fill:C.red,'font-weight':600});
  rl.textContent='回本线 130%';svg.appendChild(rl);
  svg.appendChild(mk('line',{x1:X(nAct-1),x2:X(nAct-1),y1:pad.t-6,y2:H-pad.b,stroke:'#c7c7cc','stroke-width':1,'stroke-dasharray':'4 4'}));

  const ends=[], groups=[];
  shown.slice().sort((a,b)=>a.roi_now-b.roi_now).forEach(m=>{
    const color=pal[MS.indexOf(m)%pal.length];
    const grp=mk('g',{});
    const pts=[]; let clipped=false, firstOver=-1;
    m.series.forEach((s,i)=>{
      if(s.roi<=yMax) pts.push([X(i),Y(s.roi)]);
      else { clipped=true; if(firstOver<0) firstOver=i; }
    });
    if(pts.length>1){
      grp.appendChild(mk('path',{d:dp(pts),fill:'none',stroke:color,'stroke-width':2.2,'stroke-linecap':'round','stroke-linejoin':'round'}));
    }
    const fpts=[[X(nAct-1),Y(m.series[nAct-1].roi)]];
    (m.forecast_roi||[]).forEach((v,k)=>{ if(v<=yMax) fpts.push([X(nAct+k),Y(v)]); });
    if(fpts.length>1){
      grp.appendChild(mk('path',{d:dp(fpts),fill:'none',stroke:color,'stroke-width':2.1,'stroke-dasharray':'7 5','stroke-opacity':.85}));
    }
    if(clipped){
      const cx=X(firstOver);
      grp.appendChild(mk('path',{d:'M'+(cx-5)+','+(pad.t+9)+' L'+(cx+5)+','+(pad.t+9)+' L'+cx+','+(pad.t-1)+' Z',fill:color}));
    } else {
      grp.appendChild(mk('circle',{cx:X(nAct-1),cy:Y(m.series[nAct-1].roi),r:3.2,fill:color}));
    }
    // 透明加粗命中区（方便鼠标悬停）
    const all=pts.concat(fpts.slice(1));
    if(all.length>1){
      const hit=mk('path',{d:dp(all),fill:'none',stroke:'transparent','stroke-width':16,style:'cursor:pointer'});
      hit.addEventListener('mouseenter',e=>{
        groups.forEach(o=>o.style.opacity = (o===grp?1:.18));
        tip.style.opacity=1;
        const a=AMAP[m.name]||{};
        const img=a.thumb? '<div class="tt-wrap"><img src="'+a.thumb+AV+'" alt="">'+(m.kind==='视频'?'<span class="tt-play">▶</span>':'')+'</div>' : '';
        const fEnd=Math.max((m.forecast_roi||[m.roi_now]).slice(-1)[0],m.roi_now);
        tip.innerHTML=img+'<div>'+m.name+'<br>当前 '+Math.round(m.roi_now*100)+'% · D15 预测 '+Math.round(fEnd*100)+'%</div>';
      });
      hit.addEventListener('mousemove',e=>{
        tip.style.left=(e.clientX+14)+'px'; tip.style.top=(e.clientY-10)+'px';
      });
      hit.addEventListener('mouseleave',()=>{
        groups.forEach(o=>o.style.opacity=1); tip.style.opacity=0;
      });
      // 点击打开素材大图 / 视频预览
      hit.addEventListener('click',()=>{
        const rr=rows.find(x=>x.name===m.name);
        if(!rr || !AMAP[rr.name]) return;
        list=rows.filter(x=>AMAP[x.name]); cur=list.indexOf(rr);
        openLB(rr);
      });
      grp.appendChild(hit);
    }
    svg.appendChild(grp);
    groups.push(grp);

    const fEnd=(m.forecast_roi && m.forecast_roi.length) ? m.forecast_roi[m.forecast_roi.length-1] : m.roi_now;
    const fClip=fEnd>yMax;
    let yEnd;
    if(fClip||clipped){ yEnd=pad.t+11; }
    else {
      svg.appendChild(mk('circle',{cx:X(total-1),cy:Y(fEnd),r:3.2,fill:'#fff',stroke:color,'stroke-width':2}));
      yEnd=Y(fEnd)+4;
    }
    const curPc=Math.round(m.roi_now*100), fut=Math.round(Math.max(fEnd,m.roi_now)*100);
    ends.push({y:yEnd,color:color,
      txt:curPc+'%→'+fut+'%'+((fClip||clipped)?' ↑':'')+'  '+shortName(m.name).slice(0,14)});
  });

  ends.sort((a,b)=>a.y-b.y);
  let prev=-1e9;
  ends.forEach(e=>{
    let y=Math.max(e.y, prev+15.5); prev=y;
    const x0=W-pad.r;
    svg.appendChild(mk('path',{d:'M'+x0+','+e.y+' L'+(x0+5)+','+e.y+' L'+(x0+11)+','+y,
      fill:'none',stroke:e.color,'stroke-opacity':.65,'stroke-width':1}));
    const t=mk('text',{x:x0+15,y:y,'font-size':11.5,fill:e.color,'font-weight':600});
    t.textContent=e.txt;svg.appendChild(t);
  });
})();

/* ===== 按首日 ROI 推测的曲线（只画推测） ===== */
(function(){
  const T = __COHORT10__;
  if(!T || !T.materials) return;
  const NS='http://www.w3.org/2000/svg';
  const mk=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;};
  const M=T.meta, MS=T.materials.filter(m=>m.roi_now<=1.25 && m.pred_from_d0);
  const svg=document.getElementById('tc10b');
  if(!svg || !MS.length) return;
  const nAct=M.days.length, nFc=M.fc_days.length, total=nAct+nFc;
  const xlabs=M.days.map(d=>'D'+d).concat(M.fc_days.map(d=>'D'+d));
  const C={red:'#d0342c',grid:'#ececf0'};
  const pal=['#0071e3','#1d9d5a','#c77700','#d0342c','#5e5ce6','#00a3a3','#af52de','#8e8e93','#8b6f00','#0b7285'];
  const dp=pts=>pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  const shortName=n=>n.replace(/\.(mp4|jpg|jpeg|png)$/i,'').split('-').slice(0,2).join('-');
  const tip=document.getElementById('t10tip');

  const W=1040,H=420,pad={l:58,r:214,t:20,b:38};
  const yMax=1.5;
  const X=i=>pad.l+i*(W-pad.l-pad.r)/(total-1);
  const Y=v=>H-pad.b-(Math.min(v,yMax)/yMax)*(H-pad.t-pad.b);

  for(let v=0;v<=yMax+1e-9;v+=0.2){
    svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v),stroke:C.grid,'stroke-width':1}));
    const t=mk('text',{x:pad.l-12,y:Y(v)+4,'text-anchor':'end','font-size':11.5,fill:'#86868b'});
    t.textContent=Math.round(v*100)+'%';svg.appendChild(t);
  }
  {const step=Math.ceil(xlabs.length/9); const idxs=[];
   for(let i=0;i<xlabs.length;i+=step) idxs.push(i);
   const last=xlabs.length-1;
   if(idxs[idxs.length-1]!==last){ if(last-idxs[idxs.length-1]===1) idxs.pop(); idxs.push(last); }
   idxs.forEach(i=>{
     const t=mk('text',{x:X(i),y:H-pad.b+20,'text-anchor':'middle','font-size':11.5,fill:'#86868b'});
     t.textContent=xlabs[i];svg.appendChild(t);
   });}
  svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:H-pad.b,y2:H-pad.b,stroke:'#d2d2d7','stroke-width':1}));
  svg.appendChild(mk('line',{x1:pad.l,x2:W-pad.r,y1:Y(1.3),y2:Y(1.3),stroke:C.red,'stroke-opacity':.55,'stroke-width':1.5,'stroke-dasharray':'6 4'}));
  const rl=mk('text',{x:pad.l+4,y:Y(1.3)-7,'font-size':11,fill:C.red,'font-weight':600});
  rl.textContent='回本线 130%';svg.appendChild(rl);

  const ends=[], groups=[];
  MS.slice().sort((a,b)=>a.roi_now-b.roi_now).forEach(m=>{
    const color=pal[T.materials.indexOf(m)%pal.length];
    const grp=mk('g',{});
    const pre=[];
    m.pred_from_d0.forEach((v,i)=>{ if(v<=yMax) pre.push([X(i),Y(v)]); });
    if(pre.length>1){
      grp.appendChild(mk('path',{d:dp(pre),fill:'none',stroke:color,'stroke-width':2.1,'stroke-dasharray':'6 5','stroke-opacity':.9}));
    }
    const d8p=m.pred_from_d0[nAct-1];
    let yEnd;
    if(d8p>yMax){ yEnd=pad.t+11; }
    else {
      grp.appendChild(mk('circle',{cx:X(nAct-1),cy:Y(d8p),r:3.2,fill:'#fff',stroke:color,'stroke-width':2}));
      yEnd=Y(d8p)+4;
    }
    // 命中区 + 悬停 / 点击
    if(pre.length>1){
      const hit=mk('path',{d:dp(pre),fill:'none',stroke:'transparent','stroke-width':16,style:'cursor:pointer'});
      hit.addEventListener('mouseenter',()=>{
        groups.forEach(o=>o.style.opacity=(o===grp?1:.18));
        const a=AMAP[m.name]||{};
        const img=a.thumb?'<div class="tt-wrap"><img src="'+a.thumb+AV+'" alt="">'+(m.kind==='视频'?'<span class="tt-play">▶</span>':'')+'</div>':'';
        if(tip){
          tip.innerHTML=img+'<div>'+m.name+'<br>推测 D8 '+Math.round(d8p*100)+'% · 实际 '+Math.round(m.roi_now*100)+'%</div>';
          tip.style.opacity=1;
        }
      });
      hit.addEventListener('mousemove',e=>{ if(tip){tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY-10)+'px';} });
      hit.addEventListener('mouseleave',()=>{ groups.forEach(o=>o.style.opacity=1); if(tip) tip.style.opacity=0; });
      hit.addEventListener('click',()=>{
        const rr=rows.find(x=>x.name===m.name);
        if(!rr || !AMAP[rr.name]) return;
        list=rows.filter(x=>AMAP[x.name]); cur=list.indexOf(rr); openLB(rr);
      });
      grp.appendChild(hit);
    }
    svg.appendChild(grp);
    groups.push(grp);
    ends.push({y:yEnd,color:color,
      txt:'推测 '+Math.round(d8p*100)+'% / 实际 '+Math.round(m.roi_now*100)+'%'+(d8p>yMax?' ↑':'')+'  '+shortName(m.name).slice(0,12)});
  });

  ends.sort((a,b)=>a.y-b.y);
  let prev=-1e9;
  ends.forEach(e=>{
    let y=Math.max(e.y, prev+15.5); prev=y;
    const x0=W-pad.r;
    svg.appendChild(mk('path',{d:'M'+x0+','+e.y+' L'+(x0+5)+','+e.y+' L'+(x0+11)+','+y,
      fill:'none',stroke:e.color,'stroke-opacity':.65,'stroke-width':1}));
    const t=mk('text',{x:x0+15,y:y,'font-size':11.5,fill:e.color,'font-weight':600});
    t.textContent=e.txt;svg.appendChild(t);
  });
})();
</script>
</body></html>"""

_T = D['totals']
_ev = D['meta'].get('event_to') or '2026-12-15'
_lede = {'__NS__': str(len([r for r in D['rows'] if r['name']])),
         '__SPEND__': '$%s' % format(round(_T['spend']), ','),
         '__TOTAL__': '$%s' % format(round(_T['total']), ','),
         '__EVTO__': _ev[5:].replace('-', '.')}
# ROI 趋势数据（缺口时给空对象，页面自动跳过该区块）
try:
    TREND = json.load(open(os.path.join(BASE, 'af_data/material/roi_trend.json'), encoding='utf-8'))
except Exception:
    TREND = {}

try:
    PDJ = json.load(open(os.path.join(BASE, 'af_data/material/producer_data.json'), encoding='utf-8'))
    if not isinstance(PDJ, dict) or 'totals' not in PDJ:
        PDJ = {}
except Exception:
    PDJ = {}

try:
    TREND10 = json.load(open(os.path.join(BASE, 'af_data/material/roi_cohort_top10.json'), encoding='utf-8'))
except Exception:
    TREND10 = {}
_tm = TREND10.get('meta', {})
_cal = _tm.get('calib', {})
_mult = _tm.get('mult') or [1] * 16
_calA = f"{_cal.get('A', 0):.2f}"
_calB = f"{_cal.get('B', 0) * 100:.1f}%"
_m1 = f"{_mult[1]:.2f}" if len(_mult) > 1 else '—'
_m2 = f"{_mult[2]:.2f}" if len(_mult) > 2 else '—'
_m8 = f"{_mult[8]:.2f}" if len(_mult) > 8 else '—'

html = (HTML.replace('__PD__', json.dumps(PDJ, ensure_ascii=False)).replace('__DATA__', json.dumps(D, ensure_ascii=False))
            .replace('__TREND__', json.dumps(TREND, ensure_ascii=False))
            .replace('__COHORT10__', json.dumps(TREND10, ensure_ascii=False))
            .replace('{SUF}', SUF).replace('__FMT_SPEND__', FMT_SPEND).replace('__FMT_WIN__', FMT_WIN).replace('__FMT_TO__', FMT_TO)
            .replace('__CAL_A__', _calA).replace('__CAL_B__', _calB)
            .replace('__MULT_D1__', _m1).replace('__MULT_D2__', _m2).replace('__MULT_D8__', _m8).replace('__MAXD__', str(TREND10.get('meta',{}).get('max_d', 8)))
            .replace('__AMAP__', json.dumps(amap, ensure_ascii=False))
            .replace('__QUOTA__', json.dumps(Q, ensure_ascii=False))
            .replace('__AV__', ASSET_VER))
for _k, _v in _lede.items():
    html = html.replace(_k, _v)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write(html)
print('WROTE', OUT, len(html), 'bytes · 素材资源', len(amap), '条')
