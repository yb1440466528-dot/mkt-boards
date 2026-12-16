# -*- coding: utf-8 -*-
"""把看板加密成可公开托管的静态站点（GitHub Pages 用）。

输出 site/：
  index.html                          加密后的落地页
  momo_material_board_2026-12-15.html 加密后的素材看板（其余旧看板同批加密）
  assets/…                            素材缩略图/片段（不加密，页面加密后才会拿到路径）
"""
import json, os, pathlib, re, shutil, subprocess, sys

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
    "momo_dashboard.html",
]
# 静态托管版：隐藏刷新按钮（线上没有本地服务）
tmp = af / ".tools" / "static_src"
tmp.mkdir(parents=True, exist_ok=True)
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
    (tmp / b).write_text(html, encoding="utf-8")
    # 预览副本放到 dashboard/ 里（旁边就有 assets/，图片路径才有效；不会被推送）
    if "momo_material_board" in b:
        (dash / "preview_static.html").write_text(html, encoding="utf-8")

inputs = [str(src / "index.html")] + [str(tmp / b) for b in boards if (tmp / b).exists()]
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
           "Total revenue", "fb_hk_grow_streak_18"]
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
