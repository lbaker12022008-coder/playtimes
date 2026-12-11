"""Google Analytics through Google Tag Manager, ONLY after the visitor says yes
(4 Dec 2026, owner's call, made with the trade spelled out: until then the site
promised no cookies at all to anyone signed out, and the Privacy Policy was
rewritten in the same change).

How it works, and the parts that must not be loosened:
- CHANGED 10 Dec 2026 (owner's call: "the site isn't targeted to kids"): outside
  the UK, the EEA and Switzerland the tag loads straight away with no box, and
  Cookie settings in the footer turns it off. Inside them nothing loads until the
  visitor presses Allow. /api/geo in worker/index.js answers which (ASK_FIRST);
  an unknown country, a failed check or a check slower than 4s means "ask".
  Until 10 Dec it was opt-in for everyone.
- The answer is kept in localStorage under pt_consent ("yes" or "no"). It is never
  sent to us.
- "Cookie settings" in the footer brings the box back. Saying no after yes deletes
  Google Analytics' own _ga cookies and reloads, so the tag is gone from the page.
- A browser driven by a test script (navigator.webdriver) never loads the tag, the
  same rule HIT follows, and a preview build never loads it at all: our own tests
  must not be counted as visitors.
- The AdSense loader is separate and untouched (see ADS in settings.py).
"""

GTM_ID = "GTM-542NHRGP"

CONSENT_CSS = (
    ".ckbox{position:fixed;left:12px;right:12px;bottom:84px;z-index:26;max-width:520px;margin:0 auto;"
    "background:var(--solid);color:var(--ink);border:1px solid var(--line);border-radius:16px;"
    "box-shadow:0 10px 40px rgba(0,0,0,.35);padding:14px 16px;font-size:.93rem;line-height:1.45}"
    ".ckbox p{margin:0 0 10px}"
    ".ckbox .ckrow{display:flex;gap:8px;flex-wrap:wrap}"
    ".ckbox .ckrow button{font:inherit;font-weight:700;border-radius:999px;padding:8px 16px;cursor:pointer;"
    "border:1px solid var(--line);background:transparent;color:var(--ink)}"
    ".ckbox .ckrow button.ckyes{background:var(--acc);border-color:var(--acc);color:var(--btnink)}"
    ".foot .cookieset{font:inherit;background:none;border:0;padding:0;color:var(--acc);"
    "text-decoration:underline;cursor:pointer}"
    "@media(min-width:900px){.ckbox{left:auto;right:20px;bottom:112px;margin:0}}"
)

# Runs in the head of every page. Only ever loads the tag when the stored answer is
# "yes". Single quotes and no backslashes anywhere: this is a plain Python string
# and a backslash would be eaten before the browser saw it.
CONSENT_JS = """(function(){
var ID='__GTM__',K='pt_consent';
function get(){try{return localStorage.getItem(K)}catch(e){return null}}
function put(v){try{localStorage.setItem(K,v)}catch(e){}}
function load(){
if(navigator.webdriver||window.ptGtm)return;window.ptGtm=1;
window.dataLayer=window.dataLayer||[];
window.dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});
var s=document.createElement('script');s.async=true;
s.src='https://www.googletagmanager.com/gtm.js?id='+ID;
document.head.appendChild(s)}
function wipe(){
var host=location.hostname.split('.'),doms=['',location.hostname];
for(var i=1;i<host.length;i++)doms.push('.'+host.slice(i).join('.'));
document.cookie.split(';').forEach(function(c){var n=c.split('=')[0].trim();
if(n.indexOf('_ga')!==0&&n.indexOf('_gid')!==0)return;
doms.forEach(function(d){document.cookie=n+'=; Max-Age=0; path=/'+(d?'; domain='+d:'')})})}
/* No answer yet: ask our worker whether this visitor is somewhere that needs
   consent first (UK, EEA, Switzerland). Elsewhere the tag runs straight away and
   nothing is stored, so moving to Europe later still brings the box. A failed or
   slow check counts as "ask": asking is the safe mistake. */
var ask=null,ready=false;
function decide(){if(ask===null)return;if(!ask){load();return}
if(ready&&!document.getElementById('ckbox'))box()}
var st=get();
if(st==='yes')load();
else if(st===null&&!navigator.webdriver){
var done=false,tm=setTimeout(function(){if(!done){done=true;ask=true;decide()}},4000);
fetch('/api/geo',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
if(done)return;done=true;clearTimeout(tm);ask=!!j.ask;decide()}).catch(function(){
if(done)return;done=true;clearTimeout(tm);ask=true;decide()})}
function box(){
var old=document.getElementById('ckbox');if(old)old.remove();
var d=document.createElement('div');d.className='ckbox';d.id='ckbox';
d.setAttribute('role','dialog');d.setAttribute('aria-label','Cookies');
d.innerHTML='<p>Can we use Google Analytics cookies to see how people use this site? '+
'You can say no and everything still works. If you are under 13, please press No thanks. '+
'<a href="/privacy#analytics">What this means</a></p>'+
'<div class="ckrow"><button type="button" class="ckyes">Allow</button>'+
'<button type="button" class="ckno">No thanks</button></div>';
document.body.appendChild(d);
d.querySelector('.ckyes').onclick=function(){put('yes');d.remove();load()};
d.querySelector('.ckno').onclick=function(){var was=!!window.ptGtm;put('no');d.remove();
if(was){wipe();location.reload()}}}
document.addEventListener('DOMContentLoaded',function(){
ready=true;decide();
document.addEventListener('click',function(e){
var t=e.target&&e.target.closest&&e.target.closest('[data-cookieset]');
if(t){e.preventDefault();box()}})})
})();"""

# What page() writes into the head. Empty in a preview build, so a local test can
# never send anything to Google.
CONSENT_HEAD = (f"<script>{CONSENT_JS.replace('__GTM__', GTM_ID)}</script>"
                if GTM_ID and (OUT == "docs" or os.environ.get("PT_CONSENT_TEST") == "1")
                else "")
