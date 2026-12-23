# -*- coding: utf-8 -*-
"""把看板加密成可公开托管的静态站点（GitHub Pages 用）。

输出 site/：
  index.html                          加密后的落地页
  momo_material_board_2026-12-15.html 加密后的素材看板（其余旧看板同批加密）
  assets/…                            素材缩略图/片段（不加密，页面加密后才会拿到路径）
"""
import datetime, json, os, pathlib, re, shutil, subprocess, sys

af = pathlib.Path.home() / "appsflyer"
src = af / "site_src"
site = af / "site"
dash = af / "dashboard"
pw_file = af / "site_password.txt"

pw = os.environ.get("SITE_PASSWORD", "").strip()
if not pw and pw_file.exists():
    pw = pw_file.read_text(encoding="utf-8").strip()
if not pw:
    sys.exit("缺少密码：site_password.txt 或环境变量 SITE_PASSWORD")

cli = af / ".tools/node_modules/staticrypt/cli/index.js"
if not cli.exists():
    sys.exit(f"缺少 staticrypt：{cli}")

boards = [
    "momo_material_board_2026-12-15.html",
    "qianbei_producer.html",
    "momo_material_board_2026-12-21.html",
    "qianbei_producer_1221.html",
]

# 冷冻名单：数据固定在 12-20，刷新时不再重建（保留已加密的线上版本）
FROZEN = {"momo_material_board_2026-12-15.html", "qianbei_producer.html"}
# 静态托管版：隐藏刷新按钮（线上没有本地服务）
tmp = af / ".tools" / "static_src"
tmp.mkdir(parents=True, exist_ok=True)
def _gh_cfg():
    tok = os.environ.get("GH_PAT", "").strip()
    if not tok:
        f = af / "gh_pat.txt"
        tok = f.read_text(encoding="utf-8").strip() if f.exists() else ""
    repo = os.environ.get("GH_REPO", "yb1440466528-dot/mkt-boards")
    return json.dumps({"repo": repo, "wf": "refresh.yml", "token": tok}, ensure_ascii=False)

# 落地页：注入刷新配置（刷新按钮在落地页上）
idx_src = (src / "index.html").read_text(encoding="utf-8")
if "window.__GH_REFRESH__={" not in idx_src:
    idx_src = idx_src.replace("</head>", "<script>window.__GH_REFRESH__=" + _gh_cfg() + ";</script></head>", 1)
    (tmp / "index.html").write_text(idx_src, encoding="utf-8")

for b in boards:
    srcf = dash / b
    if not srcf.exists():
        continue
    html = srcf.read_text(encoding="utf-8", errors="replace")
    if "momo_material_board" in b:
        # 注入静态标记 + GitHub 触发配置（token 来自环境变量或 gh_pat.txt，不写进仓库明文）
        tok = os.environ.get("GH_PAT", "").strip()
        if not tok:
            f = af / "gh_pat.txt"
            tok = f.read_text(encoding="utf-8").strip() if f.exists() else ""
        repo = os.environ.get("GH_REPO", "yb1440466528-dot/mkt-boards")
        cfg = json.dumps({"repo": repo, "wf": "refresh.yml", "token": tok}, ensure_ascii=False)
        inject = ("<script>window.__STATIC_DEPLOY__=true;"
                  f"window.__GH_REFRESH__={cfg};</script></head>")
        html = html.replace("</head>", inject, 1)
    if b == "qianbei_producer.html":
        # 悬停脚本内联进 HTML，保证线上单文件可用
        hj = dash / "producer_hover.js"
        if hj.exists():
            html = html.replace('<script src="producer_hover.js"></script>',
                                "<script>\n" + hj.read_text(encoding="utf-8") + "\n</script>")
    if "momo_material_board" in b:
        # 刷新功能已挪到落地页：直接删掉素材看板里的按钮（不是隐藏），并让脚本容错
        import re as _re
        html = _re.sub(r'<button class="rfbtn" id="rfBtn">.*?</button>', '', html, count=1, flags=_re.S)
        # 日期控件（安装窗口 + 数据至）也整个删掉，日期跟着刷新自动走
        html = _re.sub(r'<div class="daterange">[\s\S]*?</div>\s*', '', html, count=1)
        html = html.replace("document.getElementById('dTo')", "(document.getElementById('dTo')||{value:''})")
        html = html.replace(
            "const btn=document.getElementById('rfBtn'), rm=document.getElementById('rm');",
            "const btn=document.getElementById('rfBtn')||{classList:{add(){},remove(){}},style:{},"
            "set textContent(v){},get textContent(){return ''},set onclick(v){}}, rm=document.getElementById('rm');")
        html = html.replace("const b=document.getElementById('rfBtn');",
                            "const b=document.getElementById('rfBtn')||{classList:{add(){},remove(){}},style:{},"
                            "set textContent(v){},get textContent(){return ''},set onclick(v){}};")
        html = html.replace('</head>', '<style>.rfbtn{display:none!important}</style></head>', 1)
    # 数据更新时间戳（右下角小胶囊，超过 26 小时变黄提醒）
    _frozen = b in FROZEN
    _ts = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime('%Y-%m-%d %H:%M')
    _iso = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime('%Y-%m-%dT%H:%M:%S+08:00')
    STAMP = ('<div class="hermes-stamp" id="hermesStamp" data-ts="' + _iso + '"' + (' data-frozen="1"' if _frozen else '') + '>'
             '数据更新于 ' + _ts + (' · <b>已冻结</b>' if _frozen else '') + '</div>'
             '<style>.hermes-stamp{position:fixed;right:18px;bottom:18px;z-index:9000;'
             'background:rgba(255,255,255,.92);color:#6e6e73;border:1px solid #e5e5ea;border-radius:99px;'
             'padding:7px 14px;font:500 11.5px/1 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;'
             'box-shadow:0 2px 10px rgba(0,0,0,.06);backdrop-filter:blur(6px)}'
             '.hermes-stamp.stale{background:#fff7e6;color:#b26a00;border-color:#ffd591;font-weight:600}'
             '@media(max-width:640px){.hermes-stamp{right:12px;bottom:12px;font-size:11px;padding:6px 11px}}'
             '</style>'
             '<script>(function(){var e=document.getElementById("hermesStamp");if(!e)return;'
             'if(e.dataset.frozen==="1"){e.style.color="#1d1d1f";return;}'
             'var t=new Date(e.dataset.ts).getTime();if(!t)return;var h=(Date.now()-t)/36e5;'
             'if(h>26){e.classList.add("stale");e.textContent="数据已 " + Math.floor(h) + " 小时未更新，建议点落地页刷新";}})();</script>')
    if '</body>' in html:
        html = html.replace('</body>', STAMP + '</body>', 1)

    # 每个看板加一个显眼的「返回」按钮
    BACK = ('<a class="hermes-back" href="index.html" title="返回看板列表">'
            '<span class="hb-arrow">←</span> 返回看板</a>'
            '<style>.hermes-back{position:fixed;left:24px;bottom:24px;z-index:9999;'
            'display:inline-flex;align-items:center;gap:8px;'
            'background:#1d1d1f;color:#fff;border:1px solid rgba(255,255,255,.18);border-radius:14px;'
            'padding:13px 20px;min-height:48px;'
            'font:600 14px/1 -apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif;'
            'text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.28);'
            'transition:transform .14s,background .14s}'
            '.hermes-back:hover{background:#000;transform:translateY(-2px)}'
            '.hermes-back:active{transform:translateY(0)}'
            '.hermes-back .hb-arrow{font-size:16px;line-height:1}'
            '@media(max-width:640px){.hermes-back{left:14px;bottom:14px;padding:11px 16px;font-size:13px}}'
            '</style>')
    if '</body>' in html:
        html = html.replace('</body>', BACK + '</body>', 1)
    (tmp / b).write_text(html, encoding="utf-8")
    # 预览副本放到 dashboard/ 里（旁边就有 assets/，图片路径才有效；不会被推送）
    if "momo_material_board" in b:
        (dash / "preview_static.html").write_text(html, encoding="utf-8")

# 落地页带刷新令牌，只能在本机加密；CI 直接沿用仓库里已加密的那份
_keep_index = os.environ.get("CI", "").lower() == "true" and (site / "index.html").exists()
if _keep_index:
    print("CI 模式：沿用已有 index.html（含刷新令牌），不重新加密")
    inputs = [str(tmp / b) for b in boards if (tmp / b).exists() and b not in FROZEN]
else:
    inputs = [str((tmp / "index.html") if (tmp / "index.html").exists() else (src / "index.html"))] +              [str(tmp / b) for b in boards if (tmp / b).exists() and b not in FROZEN]
missing = [b for b in boards if not (dash / b).exists()]
if missing:
    print("跳过不存在的看板：", missing)

site.mkdir(exist_ok=True)
env = os.environ.copy()
env["STATICRYPT_PASSWORD"] = pw
args = ["node", str(cli), *inputs, "-d", str(site), "--remember", "30", "--short",
        "--template-title", "千倍返還 · 内部数据",
        "--template-instructions", "本页含商业数据，请输入团队访问密码（向 Lubin 获取）。",
        "--template-button", "进入",
        "--template-placeholder", "访问密码",
        "--template-color-primary", "#0071e3",
        "--template-color-secondary", "#f5f5f7"]
r = subprocess.run(args, cwd=str(af), env=env, capture_output=True, text=True)
out = (r.stdout + r.stderr).replace(pw, "***")
print("staticrypt 退出码", r.returncode)
print(out[-600:])
if r.returncode != 0:
    sys.exit("加密失败")

# 记住密码：默认勾选 + 中文标签 + 放大点击区（对已冻结的页面也只改外壳，不动内容）

_SHIM = """<script>
/* 免密存储兜底：localStorage 不可用（微信/无痕）时改用 Cookie，同样是 30 天 */
(function(){
  var MAX = 30*24*60*60;
  function cGet(k){
    var parts = document.cookie ? document.cookie.split('; ') : [];
    for (var i=0;i<parts.length;i++){
      var idx = parts[i].indexOf('=');
      if (parts[i].slice(0,idx) === k) return decodeURIComponent(parts[i].slice(idx+1));
    }
    return null;
  }
  function cSet(k,v){ document.cookie = k+'='+encodeURIComponent(v)+'; path=/; max-age='+MAX+'; SameSite=Lax'; }
  function cDel(k){ document.cookie = k+'=; path=/; max-age=0'; }
  var LS = null;
  try { LS = window.localStorage; LS.setItem('__t','1'); LS.removeItem('__t'); } catch(e) { LS = null; }
  var shim = {
    getItem: function(k){ var v=null; try { if (LS) v = LS.getItem(k); } catch(e){} return (v===null||v===undefined||v==='') ? cGet(k) : v; },
    setItem: function(k,v){ try { if (LS) LS.setItem(k,v); } catch(e){} cSet(k,v); },
    removeItem: function(k){ try { if (LS) LS.removeItem(k); } catch(e){} cDel(k); },
    clear: function(){ try { if (LS) LS.clear(); } catch(e){} cDel('staticrypt_passphrase'); cDel('staticrypt_expiration'); },
    key: function(){ return null; },
    get length(){ return 0; }
  };
  try { Object.defineProperty(window, 'localStorage', { configurable: true, get: function(){ return shim; } }); } catch(e){}
})();
</script>"""

_REM_CSS = ('<style>.staticrypt-remember{font-size:13.5px!important;color:#1d1d1f!important;'
            'gap:8px;display:flex;align-items:center;margin:2px 0 14px}'
            '.staticrypt-remember input{width:16px!important;height:16px!important;accent-color:#0071e3;margin:0}'
            '</style>')
_n = 0
for _f in sorted(site.glob("*.html")):
    _t = _f.read_text(encoding="utf-8")
    _o = _t
    _t = _t.replace('type="checkbox" name="remember" />', 'type="checkbox" name="remember" checked />')
    _t = _t.replace("Remember me", "记住密码 · 30 天内免密")
    if "免密存储兜底" not in _t and "<head>" in _t:
        _t = _t.replace("<head>", "<head>" + _SHIM, 1)
    if _REM_CSS not in _t and "</head>" in _t:
        _t = _t.replace("</head>", _REM_CSS + "</head>", 1)
    if _t != _o:
        _f.write_text(_t, encoding="utf-8")
        _n += 1
print("记住密码已应用页面数：", _n)

# 素材目录（图片/片段本身不加密；数据在 HTML 里）
dst_assets = site / "assets"
if dst_assets.exists():
    shutil.rmtree(dst_assets)
shutil.copytree(dash / "assets", dst_assets)
# 删掉已下线页面（保留 index 与当前 boards）
keep = {"index.html"} | set(boards)
for f in site.glob("*.html"):
    if f.name not in keep:
        f.unlink()
        print("下线：", f.name)
(site / ".nojekyll").write_text("", encoding="utf-8")

# ---- 密文校验：这些明文绝不能出现在 site/*.html ----
needles = ["千倍返还_TW", "com.prismacloud", "弟子冒险-vid6", "$7,458", "eyJ", "recharge_report",
           "Total revenue", "fb_hk_grow_streak_18", "广告新增", "累计 ROI（至 12-16）"]
leaks = {}
for f in sorted(site.glob("*.html")):
    txt = f.read_text(encoding="utf-8", errors="replace")
    hit = [n for n in needles if n in txt]
    if hit:
        leaks[f.name] = hit
print("\n== 密文校验 ==")
print("site/*.html:", ", ".join(f.name for f in sorted(site.glob("*.html"))))
if leaks:
    print("✗ 发现明文泄露：", leaks)
    sys.exit("有明文泄露，停止发布")
print("✓ 无明文泄露")

# 源文件对照（证明校验有意义）
src_txt = (dash / "momo_material_board_2026-12-15.html").read_text(encoding="utf-8", errors="replace")
print("源明文命中（应 >0）：", [n for n in needles if n in src_txt])

print("\n== 产物 ==")
total = 0
for f in sorted(site.rglob("*")):
    if f.is_file():
        total += f.stat().st_size
print(f"site/ 共 {sum(1 for f in site.rglob('*') if f.is_file())} 个文件，{total/1e6:.1f} MB")
