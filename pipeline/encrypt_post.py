"""加密页外壳后处理：按项目隔离「记住密码」的存储键 + Cookie 兜底。

两个项目同域部署（yb1440466528-dot.github.io/mkt-boards 与 /roi-forecast），
静态密码用 staticrypt 默认键会互相覆盖：A 项目的哈希被 B 项目读到 → 解密失败 →
staticrypt 会清空存储 → 两边来回要求输密码。这里给每个项目一套独立键名。
"""
import pathlib

REM_CSS = (
    "<style>.staticrypt-remember{font-size:13.5px!important;color:#1d1d1f!important;"
    "gap:8px;display:flex;align-items:center;margin:2px 0 14px}"
    ".staticrypt-remember input{width:16px!important;height:16px!important;accent-color:#0071e3;margin:0}"
    "</style>"
)

_SHIMMY = """<script>
/* 免密存储兜底：localStorage 不可用（微信/无痕）时改用 Cookie，同样 30 天 */
(function(){
  var PASS='__PASS__', EXP='__EXP__', MAX=30*24*60*60;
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
    clear: function(){ try { if (LS) LS.clear(); } catch(e){} cDel(PASS); cDel(EXP); },
    key: function(){ return null; },
    get length(){ return 0; }
  };
  try { Object.defineProperty(window, 'localStorage', { configurable: true, get: function(){ return shim; } }); } catch(e){}
})();
</script>"""


def postprocess(out_dir, prefix, log=print):
    """prefix: 例如 'mkb_' / 'wolf_'，用来生成项目独立的存储键。"""
    out = pathlib.Path(out_dir)
    pass_key = prefix + "passphrase"
    exp_key = prefix + "expiration"
    shim = _SHIMMY.replace("__PASS__", pass_key).replace("__EXP__", exp_key)
    n = 0
    for f in sorted(out.glob("*.html")):
        t = f.read_text(encoding="utf-8")
        o = t
        # 1) 存储键按项目隔离
        t = t.replace('rememberExpirationKey: "staticrypt_expiration"', f'rememberExpirationKey: "{exp_key}"')
        t = t.replace('rememberPassphraseKey: "staticrypt_passphrase"', f'rememberPassphraseKey: "{pass_key}"')
        # 2) Cookie 兜底（localStorage 被禁用时仍可 30 天免密）
        if "免密存储兜底" not in t and "<head>" in t:
            t = t.replace("<head>", "<head>" + shim, 1)
        # 3) 勾选框默认勾选 + 中文
        t = t.replace('type="checkbox" name="remember" />', 'type="checkbox" name="remember" checked />')
        t = t.replace("Remember me", "记住密码 · 30 天内免密")
        if REM_CSS not in t and "</head>" in t:
            t = t.replace("</head>", REM_CSS + "</head>", 1)
        if t != o:
            f.write_text(t, encoding="utf-8")
            n += 1
    log(f"密码页后处理：{n} 个文件 · 存储键 {pass_key} / {exp_key}")
    return n
