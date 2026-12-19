"""Put a client review site behind a username and password.

The public preview is a static site, so there is no server to check a password. Instead every HTML page
of a locked client site is encrypted at build time (AES-256-GCM, key from PBKDF2-SHA256 of the username
and password) and replaced with a sign-in page. The browser derives the same key from what the reviewer
types and decrypts the page with Web Crypto. A wrong username or password fails the GCM check, so nothing
is shown. After a sign-in the key is kept in sessionStorage for that client, so moving between its pages
does not ask again; closing the tab or pressing "Sign out" forgets it.

The credentials never go in the repository. `outfall pages` reads them from the environment variable
OUTFALL_LOGIN_<CLIENT_ID> (upper case, dashes as underscores), as "username:password". The Pages workflow
fills it from a repository secret of the same name. With no credentials the site fails closed: its pages
are removed and only a "locked" notice is published.

What this protects: the built review pages. What it does not: the source files in a public repository,
and shared course images, fonts and scripts, which are not client-specific.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import shutil
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ITERATIONS = 600_000   # PBKDF2-SHA256, OWASP's current minimum; runs once per sign-in, the key is then kept for the tab
SALT_BYTES = 16


def env_name(client_id: str) -> str:
    return "OUTFALL_LOGIN_" + client_id.upper().replace("-", "_")


def credentials(client_id: str, environ=None) -> tuple[str, str] | None:
    raw = (environ if environ is not None else os.environ).get(env_name(client_id), "")
    user, sep, password = raw.partition(":")
    if not sep or not user.strip() or not password:
        return None
    return user, password


def _secret(user: str, password: str) -> bytes:
    # Usernames are not case sensitive; passwords are.
    return (user.strip().lower() + "\n" + password).encode("utf-8")


def derive_key(user: str, password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", _secret(user, password), salt, iterations, dklen=32)


def encrypt_page(text: str, key: bytes) -> tuple[str, str]:
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, text.encode("utf-8"), None)
    return base64.b64encode(iv).decode(), base64.b64encode(ct).decode()


def decrypt_page(iv: str, ct: str, key: bytes) -> str:
    """For tests: the same check the browser does."""
    return AESGCM(key).decrypt(base64.b64decode(iv), base64.b64decode(ct), None).decode("utf-8")


STYLE = """
:root{--ink:#13294B;--muted:#4A6283;--line:#C9DCE8;--ground:#F2FAFD;--accent:%(accent)s;--bad:#C2452A}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--ground);color:var(--ink);
font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:17px;line-height:1.5;padding:24px}
main{width:100%%;max-width:420px;background:#fff;border:2px solid var(--ink);border-radius:20px;padding:32px 28px;
box-shadow:6px 6px 0 var(--ink)}
.lock{width:44px;height:44px;border-radius:50%%;background:var(--accent);display:grid;place-items:center;margin-bottom:14px}
h1{font-size:24px;line-height:1.2;margin:0 0 8px}
p{margin:0 0 18px;color:var(--muted);font-size:15px}
label{display:block;font-weight:700;margin:14px 0 6px}
input{width:100%%;font:inherit;padding:10px 12px;border:2px solid var(--line);border-radius:10px;color:var(--ink)}
input:focus{outline:3px solid var(--accent);outline-offset:1px;border-color:var(--ink)}
button{margin-top:22px;width:100%%;font:inherit;font-weight:700;padding:12px;border:2px solid var(--ink);border-radius:999px;
background:var(--accent);color:#fff;cursor:pointer}
button[disabled]{opacity:.6;cursor:progress}
.err{color:var(--bad);font-weight:600;margin:14px 0 0;min-height:1.5em;font-size:15px}
.foot{margin:22px 0 0;font-size:14px}
a{color:var(--ink)}
"""

LOCK_ICON = ('<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2" '
             'fill="#fff"/><path d="M8 11V8a4 4 0 0 1 8 0v3" fill="none" stroke="#fff" stroke-width="2.4"/></svg>')

# The decrypted page replaces this page's <html>, then its own scripts are re-added so they run, in order.
SCRIPT = r"""
(function(){
var C=window.__LOCK__, KEY="outfall-lock:"+C.client, f=document.getElementById("lock-form"),
    err=document.getElementById("lock-err"), btn=f.querySelector("button");
function b64(s){var b=atob(s),a=new Uint8Array(b.length);for(var i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return a;}
function hex(a){return Array.prototype.map.call(new Uint8Array(a),function(x){return("0"+x.toString(16)).slice(-2);}).join("");}
function unhex(h){var a=new Uint8Array(h.length/2);for(var i=0;i<a.length;i++)a[i]=parseInt(h.substr(i*2,2),16);return a;}
function open(raw){
  return crypto.subtle.importKey("raw",raw,"AES-GCM",false,["decrypt"]).then(function(k){
    return crypto.subtle.decrypt({name:"AES-GCM",iv:b64(C.iv)},k,b64(C.ct));
  }).then(function(pt){
    var doc=new DOMParser().parseFromString(new TextDecoder().decode(pt),"text/html");
    document.replaceChild(document.adoptNode(doc.documentElement),document.documentElement);
    // Parsed scripts do not run; copy each one in page order so it does (an external one finishes first).
    var list=Array.prototype.slice.call(document.querySelectorAll("script"));
    var run=function(i){
      if(i>=list.length){document.dispatchEvent(new Event("DOMContentLoaded",{bubbles:true}));return;}
      var old=list[i],ty=(old.type||"").toLowerCase();
      if(ty&&ty!=="text/javascript"&&ty!=="module"&&ty!=="application/javascript"){run(i+1);return;}
      var s=document.createElement("script");
      for(var a=0;a<old.attributes.length;a++)s.setAttribute(old.attributes[a].name,old.attributes[a].value);
      if(old.src){s.onload=s.onerror=function(){run(i+1);};s.async=false;old.parentNode.replaceChild(s,old);}
      else{s.text=old.text;old.parentNode.replaceChild(s,old);run(i+1);}
    };
    run(0);
    // Sign out sits on <html>, outside <body>, so a page script that redraws the body cannot remove it.
    var d=document.createElement("div");d.id="lock-out";d.style.cssText="position:fixed;right:12px;bottom:12px;z-index:9999";
    var b=document.createElement("button");b.type="button";b.textContent="Sign out";
    b.style.cssText="font:600 13px system-ui,sans-serif;padding:6px 12px;border:2px solid #13294B;border-radius:999px;background:#fff;color:#13294B;cursor:pointer";
    b.onclick=function(){try{sessionStorage.removeItem(KEY);}catch(e){}location.reload();};
    d.appendChild(b);document.documentElement.appendChild(d);
  });
}
function derive(user,pass){
  var enc=new TextEncoder();
  return crypto.subtle.importKey("raw",enc.encode(user.trim().toLowerCase()+"\n"+pass),"PBKDF2",false,["deriveBits"]).then(function(base){
    return crypto.subtle.deriveBits({name:"PBKDF2",hash:"SHA-256",salt:b64(C.salt),iterations:C.iter},base,256);
  });
}
if(!window.crypto||!crypto.subtle){err.textContent="This browser cannot open the review site. Use a current browser over https.";btn.disabled=true;return;}
var saved=null;try{saved=sessionStorage.getItem(KEY);}catch(e){}
if(saved){
  // Signed in earlier in this tab: open the page without showing the form, once this page has parsed.
  var root=document.documentElement;root.style.visibility="hidden";
  var go=function(){open(unhex(saved)).catch(function(){try{sessionStorage.removeItem(KEY);}catch(e){}root.style.visibility="";});};
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",go,{once:true});else go();
}
f.addEventListener("submit",function(ev){
  ev.preventDefault();err.textContent="";btn.disabled=true;btn.textContent="Signing in…";
  var raw;
  derive(f.username.value,f.password.value).then(function(bits){raw=new Uint8Array(bits);return open(raw);})
  .then(function(){try{sessionStorage.setItem(KEY,hex(raw));}catch(e){}})
  .catch(function(){btn.disabled=false;btn.textContent="Sign in";err.textContent="That username and password did not match. Try again.";f.password.select();});
});
})();
"""


def gate_html(*, title: str, client_id: str, accent: str, home: str, iv: str = "", ct: str = "", salt: str = "",
              iterations: int = ITERATIONS, configured: bool = True) -> str:
    e = html.escape
    head = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Sign in: {e(title)}</title>
<style>{STYLE % {"accent": accent}}</style></head><body><main>
<div class="lock">{LOCK_ICON}</div>
<h1>{e(title)}</h1>"""
    foot = f'<p class="foot"><a href="{e(home)}">Back to Outfall Academy</a></p></main>'
    if not configured:
        return (head + "<p>This review site is locked, and sign-in for it has not been set up yet. "
                "Ask the Outfall Academy team for access.</p>" + foot + "</body></html>\n")
    data = json.dumps({"client": client_id, "iv": iv, "ct": ct, "salt": salt, "iter": iterations})
    return (head + """<p>This draft review site is private. Sign in with the username and password the Outfall Academy team gave you.</p>
<form id="lock-form" autocomplete="on">
<label for="lock-user">Username</label><input id="lock-user" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required>
<label for="lock-pass">Password</label><input id="lock-pass" name="password" type="password" autocomplete="current-password" required>
<button type="submit">Sign in</button>
<p class="err" id="lock-err" role="alert" aria-live="assertive"></p></form>""" + foot
            + f"<script>window.__LOCK__={data};</script><script>{SCRIPT}</script></body></html>\n")


def lock_site(site: Path, *, client_id: str, title: str, accent: str, environ=None,
              iterations: int = ITERATIONS) -> bool:
    """Encrypt every HTML page under `site`. Returns False (and empties the site) when no credentials are set."""
    creds = credentials(client_id, environ)
    if creds is None:
        for child in site.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        (site / "index.html").write_text(
            gate_html(title=title, client_id=client_id, accent=accent, home="../../index.html", configured=False),
            encoding="utf-8")
        return False
    salt = os.urandom(SALT_BYTES)
    key = derive_key(*creds, salt, iterations)
    for f in sorted(site.rglob("*.html")):
        depth = len(f.relative_to(site).parts) + 1
        iv, ct = encrypt_page(f.read_text(encoding="utf-8"), key)
        f.write_text(gate_html(title=title, client_id=client_id, accent=accent, home="../" * depth + "index.html",
                               iv=iv, ct=ct, salt=base64.b64encode(salt).decode(), iterations=iterations),
                     encoding="utf-8")
    return True
