# -*- coding: utf-8 -*-
"""素材效果看板（Apple 风格版）：读取 material_analysis.json + asset_map.json → 自包含 HTML"""
import json, os

BASE = os.path.expanduser('~/appsflyer')
J = os.path.join(BASE, 'af_data/material/material_analysis.json')
A = os.path.join(BASE, 'af_data/material/asset_map.json')
OUT = os.path.join(BASE, 'dashboard/momo_material_board_2026-12-15.html')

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

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>千倍返還 · 素材效果复盘</title>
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
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:22px}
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
.tblwrap{overflow-x:auto;border:1px solid var(--line2);border-radius:18px;background:#fff}
table{width:100%;border-collapse:collapse;font-size:13px}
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
.rrow{display:grid;grid-template-columns:46px minmax(0,1fr) 48px;gap:11px;align-items:center;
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
.rroi{font-size:14px}
.rroi small{display:block;font-size:9px;color:var(--ink3);font-weight:400;margin-top:3px;white-space:nowrap}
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
.rroi{font-size:13px;font-weight:600;text-align:right;font-variant-numeric:tabular-nums}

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
  <div class="brand">千倍返還 <span>· 素材效果复盘</span></div>
  <div class="navlinks">
    <a href="#overview" class="on">概览</a><a href="#types">类型对比</a><a href="#wall">素材墙</a><a href="#rank">排行</a><a href="#detail">明细</a>
  </div>
  <div class="daterange">
    <span class="fixwin">安装 12.07–12.12</span>
    <span class="sep"></span>
    <span class="dl">数据至</span>
    <input type="date" id="dTo">
  </div>
  <button class="rfbtn" id="rfBtn">↻ 刷新数据</button>
</div></nav>

<div class="wrap">
  <section class="hero" id="overview">
    <p class="eyebrow">AppsFlyer · Creative Review</p>
    <h1>这套素材，<br><em>到底赚不赚。</em></h1>
    <p class="lede">__NS__ 条素材，花费 __SPEND__，到 __EVTO__ 回收&nbsp;__TOTAL__。充值取自 AF 群组报表，广告回收取自原始数据导出。</p>
    <div class="verdict" id="verdict"></div>
    <div class="warnbar" id="warnbar"></div>
    <div class="heronums" id="hero">
      <div><div class="n">$7,458</div><div class="l">总花费</div></div>
      <div><div class="n">$6,623</div><div class="l">总收入</div></div>
      <div><div class="n hl">0.89</div><div class="l">整体 ROI</div></div>
      <div><div class="n">2,376</div><div class="l">AF 归因安装</div></div>
      <div><div class="n">$3.14</div><div class="l">平均 CPI</div></div>
    </div>
  </section>
</div>

<section class="tight" style="background:var(--bg-alt)" id="types"><div class="wrap">
  <h2>视频还是图片？</h2>
  <p class="sub">同一批素材投两种行为。视频赢在付费，图片赢在买量成本 —— 但真正拉开差距的是系列目标。</p>
  <div class="grid2">
    <div class="card">
      <h3>视频 vs 图片</h3>
      <div class="cd">收入结构（充值 + 广告回收），右侧 ROI</div>
      <div class="legend"><span><span class="dot" style="background:#0071e3"></span>充值</span><span><span class="dot" style="background:#34c759"></span>广告回收</span></div>
      <div id="chartKind"></div>
    </div>
    <div class="card">
      <h3>purchase 系 vs install 系</h3>
      <div class="cd">install 系列几乎只剩广告收入</div>
      <div class="legend"><span><span class="dot" style="background:#0071e3"></span>充值</span><span><span class="dot" style="background:#34c759"></span>广告回收</span></div>
      <div id="chartBh"></div>
    </div>
  </div>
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
        <span><i style="background:#248a3d"></i>ROI ≥ 1 已回本</span>
        <span><i style="background:#b86e00"></i>0.5 – 1 接近回本</span>
        <span><i style="background:#ff3b30"></i>&lt; 0.5 明显亏</span>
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
        <span><i style="background:#248a3d"></i>ROI ≥ 1 已回本</span>
        <span><i style="background:#b86e00"></i>0.5 – 1 接近回本</span>
        <span><i style="background:#ff3b30"></i>&lt; 0.5 明显亏</span>
      </div>
      <div id="chartSpend" class="ranklist"></div>
    </div>
  </div>

  <div class="card" style="margin-top:22px">
    <h3>花费 vs ROI</h3>
    <div class="cd">横轴花费（对数），纵轴 ROI，红色虚线为回本线 ROI = 1；越靠右下越像「花钱多但回不来」</div>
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
  <h2>全部素材</h2>
  <p class="sub">点缩略图可直接预览原素材。金额均为 USD。</p>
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
      <th>花费</th><th>安装 Meta</th><th>安装 AF</th><th>CPI</th>
      <th>充值</th><th>广告回收</th><th>总收入</th><th>ROI</th><th>CPM</th><th>CTR</th>
    </tr></thead>
    <tbody></tbody><tfoot></tfoot>
  </table></div>
</div></section>

<footer><div class="wrap"><div class="fn" id="foot"></div></div></footer>

<div class="rm" id="rm">
  <div class="rm-box">
    <h3>刷新数据</h3>
    <p>安装窗口固定 <b>12.07–12.12</b>（与素材表一致）。在导航栏选「数据至」，AF 的群组报表和原始数据都会拉到那一天，再重算看板。每次刷新消耗 AF 报告额度，已按额度上限约 38% 设了每日次数保护。</p>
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
const D = __DATA__, AMAP = __AMAP__;
const AV = (location.protocol==='http:'||location.protocol==='https:') ? '?v=__AV__' : '';
const rows = D.rows, T = D.totals, M = D.meta;
const usd=(n,d=0)=>n===null||n===undefined?'—':'$'+Number(n).toLocaleString('en-US',{maximumFractionDigits:d});
const int=n=>n===null||n===undefined||n===0?'—':Math.round(n).toLocaleString('en-US');
const pct=n=>n===null||n===undefined?'—':(n*100).toFixed(0)+'%';
const esc=s=>String(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

// hero 数字（跟随数据）
document.getElementById('hero').innerHTML = [
 [usd(T.spend),'总花费',''],
 [usd(T.total),'总收入',''],
 [T.roi.toFixed(2),'整体 ROI · '+(T.roi>=1?'已回本':'未回本'), T.roi>=1?'hl':'warn'],
 [int(T.af_inst),'AF 归因安装','sec'],
 [usd(T.spend/T.af_inst,2),'平均 CPI','sec']
].map(k=>`<div class="${k[2]}"><div class="n">${k[0]}</div><div class="l">${k[1]}</div></div>`).join('');
const gap=Math.abs(T.spend-T.total);
const vd=document.getElementById('verdict');
vd.className='verdict'+(T.roi>=1?' ok':'');
const r=T.roi;
vd.innerHTML=`<div class="v1"><span class="dotr"></span>${r>=1?'已经回本，多赚':'尚未回本，还差'} <b>$${gap.toFixed(0)}</b></div>
  <div class="v2">已回收 ${usd(T.total)} ＝ 充值 ${usd(T.iap)} + 广告回收 ${usd(T.adrev)}</div>
  <div class="v3"><span class="track"><i class="fill" style="width:${Math.min(r,1)*100}%"></i></span>
    <span class="pc">花费回收 ${(r*100).toFixed(0)}%</span></div>`;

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
  const W=560, rowH=76, H=rowH*groups.length+10, PL=78, PR=70, PT=8;
  const iw=W-PL-PR, maxV=Math.max(...groups.map(g=>g.iap+g.adrev))||1;
  const s=svg(W,H);
  groups.forEach((g,i)=>{
    const y=PT+i*rowH, w1=iw*g.iap/maxV, w2=iw*g.adrev/maxV;
    s.appendChild(el('text',{x:0,y:y+16,fill:'#1d1d1f','font-size':13,'font-weight':600})).textContent=g.label;
    s.appendChild(el('text',{x:0,y:y+32,fill:'#86868b','font-size':11})).textContent='花 $'+g.spend.toFixed(0)+' · 装 '+Math.round(g.fb_inst);
    s.appendChild(el('text',{x:0,y:y+47,fill:'#86868b','font-size':11})).textContent='CPI $'+(g.spend/g.fb_inst).toFixed(2);
    s.appendChild(el('rect',{x:PL,y:y+6,width:iw,height:20,rx:10,fill:'#f5f5f7'}));
    s.appendChild(el('rect',{x:PL,y:y+6,width:Math.max(w1,2),height:20,rx:10,fill:'#0071e3'}));
    s.appendChild(el('rect',{x:PL+w1,y:y+6,width:Math.max(w2,2),height:20,rx:10,fill:'#34c759'}));
    s.appendChild(el('text',{x:W-2,y:y+21,fill:roi(g)>=1?'#0071e3':'#ff3b30','font-size':14,'font-weight':600,'text-anchor':'end'})).textContent=roi(g).toFixed(2);
    s.appendChild(el('text',{x:PL,y:y+44,fill:'#6e6e73','font-size':11})).textContent='充值 $'+g.iap.toFixed(0)+'　广告 $'+g.adrev.toFixed(0);
  });
  host.innerHTML='';host.appendChild(s);
}
incomeBars(document.getElementById('chartKind'),[{label:'视频',...V},{label:'图片',...P}]);
incomeBars(document.getElementById('chartBh'),[{label:'purchase 系',...PU},{label:'install 系',...IN}]);

// ---------- 排行榜（收入 / 花费 共用渲染） ----------
const roiCls0 = v => v>=1?'roi-good':(v>=0.5?'roi-mid':'roi-bad');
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
      <div class="rroi ${roiCls0(r.roi||0)}">${(r.roi||0).toFixed(2)}<small>ROI · 花 $${r.spend.toLocaleString('en-US',{maximumFractionDigits:0})}</small></div>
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
    s.appendChild(el('text',{x:PL-7,y:yOf(v)+4,fill:'#86868b','font-size':11,'text-anchor':'end'})).textContent=v===CAP?'3+':v.toFixed(1);
  });
  s.appendChild(el('text',{x:PL-7,y:PT-2,fill:'#86868b','font-size':10,'text-anchor':'end'})).textContent='ROI';
  const ticks=[];
  for(let p=x0;p<=x1;p++)[1,3].forEach(m=>{const v=m*Math.pow(10,p);if(v>=1&&v<=Math.pow(10,x1))ticks.push(v);});
  ticks.forEach(v=>{
    const x=xOf(v);
    s.appendChild(el('text',{x:x,y:H-18,fill:'#86868b','font-size':11,'text-anchor':'middle'})).textContent='$'+(v>=1000?(v/1000)+'k':v);
  });
  s.appendChild(el('line',{x1:PL,y1:yOf(1),x2:W-PR,y2:yOf(1),stroke:'#ff3b30','stroke-dasharray':'4 4','stroke-width':1}));
  s.appendChild(el('text',{x:W-PR,y:yOf(1)-5,fill:'#ff3b30','font-size':10,'text-anchor':'end'})).textContent='ROI = 1';
  s.appendChild(el('text',{x:PL+iw/2,y:H-2,fill:'#86868b','font-size':11,'text-anchor':'middle'})).textContent='素材花费（USD，对数轴）';
  const mx=Math.max(...pts.map(p=>p.total_rev));
  pts.forEach(r=>{
    const c=r.kind==='视频'?'#af52de':'#0071e3';
    const dot=el('circle',{cx:xOf(r.spend),cy:yOf(r.roi||0),r:3+13*Math.sqrt(r.total_rev/mx),
      fill:c,opacity:.35,stroke:c,'stroke-width':.8,style:'cursor:pointer'});
    dot.setAttribute('data-name', r.name);
    const tt=el('title'); tt.textContent=`${r.name||'自然量'}\nROI ${(r.roi||0).toFixed(2)} · 花费 $${r.spend.toFixed(0)} · 收入 $${r.total_rev.toFixed(0)}`;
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
    <div class="badge ${rv>=1?'good':'bad'}">${rv.toFixed(2)}</div>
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
  if(a.kind==='视频'&&a.clip){
    LBM.innerHTML = `<div class="lb-vwrap">
      <video src="${a.clip}${AV}" poster="${a.thumb}${AV}" controls autoplay loop muted playsinline></video>
      <div class="lb-hint">8 秒预览片段 · <a href="${fileUrl(a.source)}" target="_blank">打开原始视频 ↗</a></div></div>`;
  } else {
    LBM.innerHTML = a.full?`<img src="${a.full}${AV}" alt="">`:'';
  }
  LBC.textContent=r.name;
  LBT.innerHTML=`花费 $${r.spend.toLocaleString()} · 充值 $${r.iap.toLocaleString()} · 广告 $${r.adrev.toLocaleString()} · 总收入 $${r.total_rev.toLocaleString()} · ROI ${(r.roi||0).toFixed(2)}`;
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
const roiCls=v=>v>=1?'roi-good':(v>=0.5?'roi-mid':'roi-bad');
function cellThumb(r){
  const a=AMAP[r.name]||{};
  if(!a.thumb) return `<div class="thumb-wrap empty"><div class="thumb">—</div></div>`;
  return `<div class="thumb-wrap"><img class="thumb" src="${a.thumb}${AV}" alt=""
    data-name="${esc(r.name)}" onerror="this.style.visibility='hidden'">${r.kind==='视频'?'<span class="mini-play">▶</span>':''}</div>`;
}
function render(){
  let l=rows.filter(r=>(!Q||r.name.toLowerCase().includes(Q.toLowerCase()))&&(!FK||r.kind===FK)&&(!FB||r.behavior===FB));
  l.sort((a,b)=>{const av=a[S.k]??-1,bv=b[S.k]??-1;return (av>bv?1:av<bv?-1:0)*S.d;});
  tbody.innerHTML=l.map(r=>`<tr>
    <td class="l"><div class="cell">${cellThumb(r)}<span class="mname" title="${esc(r.name)}">${r.name||'（自然量 / 未归因投放）'}</span></div></td>
    <td class="l"><span class="kind ${r.kind==='视频'?'v':''}">${r.kind}</span></td>
    <td class="l"><span class="pill ${r.behavior}">${r.behavior}</span></td>
    <td>${usd(r.spend,2)}</td><td>${int(r.fb_inst)}</td><td>${int(r.af_inst)}</td>
    <td>${r.cpi?usd(r.cpi,2):'—'}</td>
    <td>${usd(r.iap,2)}</td><td>${usd(r.adrev,2)}</td>
    <td><b>${usd(r.total_rev,2)}</b></td>
    <td class="${roiCls(r.roi||0)}">${r.roi?r.roi.toFixed(2):'—'}</td>
    <td>${r.cpm?usd(r.cpm,2):'—'}</td><td>${r.ctr?r.ctr.toFixed(2)+'%':'—'}</td></tr>`).join('');
  const t=k=>l.reduce((s,r)=>s+(r[k]||0),0);
  tfoot.innerHTML=`<tr><td class="l">合计 ${l.length} 条</td><td></td><td></td>
    <td>${usd(t('spend'),2)}</td><td>${int(t('fb_inst'))}</td><td>${int(t('af_inst'))}</td><td></td>
    <td>${usd(t('iap'),2)}</td><td>${usd(t('adrev'),2)}</td><td>${usd(t('total_rev'),2)}</td>
    <td>${t('spend')?(t('total_rev')/t('spend')).toFixed(2):'—'}</td><td></td><td></td></tr>`;
}
const keys=['name','kind','behavior','spend','fb_inst','af_inst','cpi','iap','adrev','total_rev','roi','cpm','ctr'];
document.querySelectorAll('#tb thead th').forEach((th,i)=>th.onclick=()=>{
  const k=keys[i]; if(S.k===k)S.d*=-1; else S={k,d:-1}; render();
});
document.getElementById('q').oninput=e=>{Q=e.target.value;render();};
document.getElementById('fk').onchange=e=>{FK=e.target.value;render();};
document.getElementById('fb').onchange=e=>{FB=e.target.value;render();};
document.getElementById('ord').onchange=e=>{const v=e.target.value;S={k:v,d:v==='cpi'?1:-1};render();};
document.getElementById('csv').onclick=()=>{
  const head=['素材','类型','行为','花费','安装Meta','安装AF','CPI','充值','广告回收','总收入','ROI','CPM','CTR'];
  const lines=[head.join(',')].concat(rows.map(r=>[`"${r.name}"`,r.kind,r.behavior,r.spend,r.fb_inst,r.af_inst,r.cpi??'',r.iap,r.adrev,r.total_rev,r.roi??'',r.cpm??'',r.ctr??''].join(',')));
  const b=new Blob(['\ufeff'+lines.join('\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='千倍素材分析_12.7-12.12.csv';a.click();
};
tbody.addEventListener('click',e=>{
  const img=e.target.closest('.thumb[data-name]'); if(!img)return;
  const r=rows.find(x=>x.name===img.dataset.name); if(!r)return;
  list=rows.filter(x=>AMAP[x.name]); cur=list.indexOf(r); openLB(r);
});
render();

document.getElementById('foot').innerHTML=`
<b>口径</b>　花费 / 安装(Meta) 取自素材表（Meta 导出，12.7–12.12）；安装(AF) 与充值取 <b>AF 群组报表</b>（Revenue D0–D8 cumulative，安装日 ${M.inst_from || '12.7'}–${M.inst_to || '12.12'}，观察至 ${M.event_to || '12.15'}）；
广告回收取 AF 原始数据 <code>af_ad_impression</code> 的 Event Value → <code>eventRevenue</code>。总收入 = 充值 + 广告回收，ROI = 总收入 / 花费。<br>
<b>对照</b>　同窗口若用原始数据 <code>af_purchase</code> 汇总，充值只有 ${usd(T.iap_raw,2)}（安装 ${int(T.inst_raw)}），比群组口径少 ${usd(T.iap-T.iap_raw,2)} —— 所以充值一律以群组报表为准。<br>
<b>注意</b>　花费只到 12.12，12.13–12.15 没有花费数据；低花费素材的 ROI 会被单个大额付费用户放大，别当稳定结论。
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
    stat.textContent = '将拉取 12.07–12.12 的安装、数据截止 ' + dt + ' 的群组报表与原始数据';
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

// 发布到静态托管（GitHub Pages）时：隐藏刷新按钮，改为快照标记
if(window.__STATIC_DEPLOY__){
  const b=document.getElementById('rfBtn');
  if(b){ const tag=document.createElement('span'); tag.className='staticsnap';
    tag.textContent='静态快照 · 数据截至 '+(M.event_to||'');
    b.replaceWith(tag); }
}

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
</script>
</body></html>"""

_T = D['totals']
_ev = D['meta'].get('event_to') or '2026-12-15'
_lede = {'__NS__': str(len([r for r in D['rows'] if r['name']])),
         '__SPEND__': '$%s' % format(round(_T['spend']), ','),
         '__TOTAL__': '$%s' % format(round(_T['total']), ','),
         '__EVTO__': _ev[5:].replace('-', '.')}
html = (HTML.replace('__DATA__', json.dumps(D, ensure_ascii=False))
            .replace('__AMAP__', json.dumps(amap, ensure_ascii=False))
            .replace('__QUOTA__', json.dumps(Q, ensure_ascii=False))
            .replace('__AV__', ASSET_VER))
for _k, _v in _lede.items():
    html = html.replace(_k, _v)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write(html)
print('WROTE', OUT, len(html), 'bytes · 素材资源', len(amap), '条')
