# Part of build_site.py: The JavaScript that runs in the visitor's browser (saved games, header,
# charts, homepage, compare, plan).
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- browser code

# Saved games live only in this browser's localStorage and are never sent anywhere.
# Saved games. Signed out, the list lives only in this browser. Signed in with
# Roblox, it also follows the person to their other devices.
FAVJS = """var PT={name:null,available:false,favs:null,cbs:[]};
/* The sign-in address, carrying the page somebody is on, so Roblox sends them back
   here rather than to the homepage. worker/auth.js checks it is one of our own
   paths before it will redirect there. */
function ptLogin(){return '/auth/login?back='+encodeURIComponent(location.pathname)}
var PTPERSON='__PERSON__';
var PTBELL='__BELL__';
var PTSITE='__SITE__';
var MAXFAVS=200;   /* must match MAX_FAVS in worker/auth.js, or the two drift apart */
function getFavs(){if(PT.favs)return PT.favs;
try{return JSON.parse(localStorage.getItem('pt_favs'))||[]}catch(e){return[]}}
function setFavs(f){f=f.slice(0,MAXFAVS);PT.favs=f;
try{localStorage.setItem('pt_favs',JSON.stringify(f))}catch(e){}
if(PT.name)fetch('/api/favs',{method:'PUT',headers:{'content-type':'application/json'},
body:JSON.stringify({favs:f})}).catch(function(){})}
PT.ready=function(fn){PT.cbs.push(fn);fn()};
/* Coming BACK to a page does not re-run its scripts. The browser keeps the whole
   page alive and hands it back exactly as it was, so a game un-saved on its own
   page was still sitting in the saved section of the page behind it until somebody
   reloaded. PT.again() throws the in-memory list away, so getFavs() reads
   localStorage afresh, then redraws everything that asked to be kept up to date:
   the saved grid on the homepage, the saved rows on the event calendar, the Save
   button itself and the rows on the notifications page.
   pageshow with persisted is the back button. storage is the same thing done in
   another tab, and it fires only in the tabs that did not do it, which is exactly
   the ones holding a stale list. */
PT.again=function(){PT.favs=null;PT.cbs.forEach(function(fn){try{fn()}catch(e){}})};
window.addEventListener('pageshow',function(e){if(e.persisted)PT.again()});
window.addEventListener('storage',function(e){if(!e||!e.key||e.key==='pt_favs')PT.again()});
/* Is this page running as an installed app, and is this an Apple device? Both
   questions are asked in two places - the Install option in the header panel, and
   the notification panel on a game page - so they are answered here rather than
   written twice and left to drift. It is also the only place they can live: this
   block is in the head and CHROME_JS may use nothing else.
   iPadOS reports itself as a Mac, so a Mac with a touch screen is an iPad. */
function ptIOS(){return /iPad|iPhone|iPod/.test(navigator.userAgent)||
(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1)}
function ptInstalled(){try{return (window.matchMedia&&
window.matchMedia('(display-mode: standalone)').matches)||navigator.standalone===true}
catch(e){return false}}
/* A browser offers to install the site once per page load, and it does so before
   CHROME_JS has run - so the offer has to be caught up here and kept. Calling
   preventDefault stops the browser showing its own bar across the page, which means
   the option in the panel is the only place it is ever offered, rather than a second
   thing appearing over the games. */
PT.prompt=null;
window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();
PT.prompt=e;if(PT.onprompt)try{PT.onprompt()}catch(err){}});
function ptEsc(s){return String(s).replace(/[&<>"]/g,function(c){
return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
/* Signed out, one button that leads to Roblox. Signed in, the person's own
   picture takes that same button's place, and their name and Sign out move into a
   menu under it. Not available at all - no Roblox keys set - and this writes
   nothing, so the empty .acct collapses and the bar reads as though sign-in had
   never existed.
   The bar shows the PICTURE AND NOTHING ELSE (19 Nov 2026, owner's call). It
   carried the name beside it, which made the one control in the bar whose width
   nobody could predict - a long Roblox name ran it to 182px against the 42px it
   is now - and it was the only item up there that was not a neat square. The name
   is not lost: it is the first line of the menu the picture opens, and it is in
   the panel on a phone, where there is no picture in the bar at all.
   alt is empty on purpose: the button's own aria-label carries the name, so a
   screen reader announcing the picture as well would say it twice. */
function ptPaint(){
/* The account, in the panel behind the three lines. Nothing at all when the Roblox
   keys are missing, so .acct:empty collapses and the panel reads as though signing
   in had never existed. */
/* A row with the name on it, and Sign out folded inside until it is asked for -
   the same shape as the menu the name drops on a computer, so the two widths behave
   alike. A plain <details>, so it needs no JavaScript and cannot be torn down by a
   later ptPaint the way a bound handler would be. */
var acct=!PT.available?'':PT.name
?'<details class="apop"><summary class="drow">'
+(PT.pic?'<img class="pfp" src="'+ptEsc(PT.pic)+'" alt="" width="34" height="34">':PTPERSON)
+'<b class="aname">'+ptEsc(PT.name)+'</b></summary>'
+'<i class="asub2">Signed in with Roblox</i>'
+'<form method="POST" action="/auth/logout">'
+'<button class="drow" type="submit">Sign out</button></form></details>'
:'<a class="drow" href="'+ptLogin()+'">'+PTPERSON
+'<span>Sign in with Roblox</span></a>'
/* The same warning as the one beside the other two buttons. It is written out
   here rather than shared because PUSH_JS is not loaded on every page and this
   block is in FAVJS, which is. */
+'<p class="phonetip">If the Roblox app opens instead of the sign-in page, open '
+'roblox.com in your browser and sign in there first, then come back and tap this '
+'again.</p>';
Array.prototype.forEach.call(document.querySelectorAll('.acct'),function(el){
el.innerHTML=acct});
/* The bell, in the bar. Only for somebody signed in: notifications are offered to
   signed-in people only, so for anybody else it would open on an explanation of why
   it is empty, which is not worth a button in the bar. The list inside is left
   empty and filled when it is first opened, so a visitor who never presses it costs
   no extra requests. */
/* A link to a page, not a menu that opens in the bar. There are three switches
   per game and a device to turn on, which is more than a dropdown off the corner
   of a phone screen can hold without becoming its own little application. */
var bell=(PT.available&&PT.name)
?'<a class="iconb" href="/notifications" aria-label="Your notifications">'
+PTBELL+'</a>'
:'';
Array.prototype.forEach.call(document.querySelectorAll('.nots'),function(el){
el.innerHTML=bell});
/* The same two things again, for the other width. The bar pill carries the name and
   opens the panel rather than a menu of its own: everything it would have held -
   the name, Sign out - is already in that panel, and a second menu holding the same
   two things is one more place for them to disagree. */
/* Signed in it is a button that drops its own menu; signed OUT it is a plain link
   to Roblox, in the same place. The panel no longer offers signing in on a computer,
   so this link is the only one there is at that width - see the .dtop .acct rule. */
var pill=!PT.available?''
:PT.name
?'<button class="acctb onlypic" id="acctbar" type="button" aria-controls="amenu" '
+'aria-expanded="false" aria-label="Your account, '+ptEsc(PT.name)+'">'
+(PT.pic?'<img class="pfp" src="'+ptEsc(PT.pic)+'" alt="" width="30" height="30">':PTPERSON)
+'</button>'
:'<a class="acctb" id="acctbar" href="'+ptLogin()+'" '
+'aria-label="Sign in with Roblox">'+PTPERSON
+'<span class="albl">Sign in</span></a>';
Array.prototype.forEach.call(document.querySelectorAll('.acctbar'),function(el){
el.innerHTML=pill});
/* What drops out of that picture, and the ONE place on a computer the name is
   written. It used to be across the button and deliberately not repeated here;
   the button is a bare picture now, so the name moved in rather than vanishing -
   still said once, just in the other half of the same control. */
var amenu=document.getElementById('amenu');
if(amenu)amenu.innerHTML=(PT.available&&PT.name)
?'<i class="asub"><b class="aname">'+ptEsc(PT.name)+'</b>Signed in with Roblox</i>'
+'<form method="POST" action="/auth/logout">'
+'<button class="drow" type="submit">Sign out</button></form>'
:'';
var nrow=(PT.available&&PT.name)
?'<a class="drow" href="/notifications">'+PTBELL+'<span>Notifications</span></a>'
:'';
Array.prototype.forEach.call(document.querySelectorAll('.notsrow'),function(el){
el.innerHTML=nrow});
PT.cbs.forEach(function(fn){try{fn()}catch(e){}})}
fetch('/api/me').then(function(r){return r.json()}).then(function(d){
PT.available=!!d.available;PT.name=d.signedIn?d.name:null;
PT.pic=d.signedIn?(d.pic||null):null;
if(d.signedIn){var server=(d.favs||[]).slice(),joined=null;
/* who is null if an older worker is still answering, which just means we merge again. */
var who=d.id?String(d.id):null;
try{joined=localStorage.getItem('pt_joined')}catch(e){}
if(who&&joined===who){
/* This device has already given its list to this account, so the account wins.
   Otherwise un-saving a game here would come back from an older list elsewhere. */
PT.favs=server;try{localStorage.setItem('pt_favs',JSON.stringify(server))}catch(e){}}
else{
/* First sign-in on this device: keep anything saved before signing in. */
var all=server.slice();
getFavs().forEach(function(s){if(all.indexOf(s)<0)all.push(s)});
all=all.slice(0,MAXFAVS);PT.favs=all;
try{localStorage.setItem('pt_favs',JSON.stringify(all));
if(who)localStorage.setItem('pt_joined',who)}catch(e){}
if(all.length!==server.length)setFavs(all)}}
ptPaint()}).catch(function(){});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ptPaint);
/* Back buttons: a real link, but if the visitor came from one of our own pages,
   go back properly so they land where they were in the list. */
document.addEventListener('click',function(e){
var a=e.target.closest&&e.target.closest('[data-back]');if(!a)return;
if(history.length>1&&document.referrer.indexOf(location.origin+'/')===0){
e.preventDefault();history.back()}});"""

# The account button in the header draws the same person glyph the player counts
# use, so it is dropped in rather than drawn a second time by hand. PERSON quotes
# its attributes with " and holds no ', which is what makes it safe inside the
# single-quoted JavaScript string above.
FAVJS = (FAVJS.replace("__PERSON__", PERSON).replace("__BELL__", ICON_BELL)
         .replace("__SITE__", SITE))

FAV_GAME = """
(function(){var b=document.getElementById('fav'),k=b.dataset.s;
function draw(){var on=getFavs().indexOf(k)>-1;b.setAttribute('aria-pressed',on);
b.innerHTML=on?'&#9733; Saved':'&#9734; Save'}
b.onclick=function(){var f=getFavs();f=f.indexOf(k)>-1?f.filter(function(x){return x!==k}):f.concat(k);
setFavs(f);draw()};PT.ready(draw)})();"""

# The header controls: theme, grid/list, and the game switcher. On every page.
# Everything it remembers lives only in this browser and is never sent anywhere.
CHROME_JS = """(function(){
var d=document.documentElement;

/* Which of the three ways in the bar offers is the page being looked at, so that
   one wears the underline. Worked out from the address rather than written into
   each page, because the bar is one piece of markup shared by all 670 of them.
   Plain string tests and no regex: these blocks are ordinary Python strings, so a
   backslash in one is eaten before the browser ever sees it. */
var hp=location.pathname,hs=location.search;
var hseg=hp.substring(hp.lastIndexOf('/')+1).replace('.html','');
/* All EIGHT of them, not the first three (19 Nov 2026). Busy, quiet and popular
   were marked and Growing, Shrinking, Events, Compare and Plan were not, so
   standing on one of those five the bar said nothing about where you were - the
   stylesheet had treated all eight alike from the start and only this knew about
   three. Each of the five is its own page, so the name of the file is the answer;
   busy and quiet are the homepage asked a question, so they come off the query. */
var hkey=hs.indexOf('for=busy')>-1?'busy'
:hs.indexOf('for=quiet')>-1?'quiet'
:(hseg==='popular'||hseg==='growing'||hseg==='shrinking'||hseg==='events'
||hseg==='compare'||hseg==='plan')?hseg:'';
/* Every copy of them: the bar on a computer and the three buttons on the phone's
   homepage. classList.add, not className=, because five of the links in the bar
   also carry "more" - the class that keeps them out of a narrow bar - and
   overwriting it put the one you were on back on screen at widths with no room. */
if(hkey)Array.prototype.forEach.call(document.querySelectorAll('[data-hn]'),
function(a){if(a.getAttribute('data-hn')===hkey)a.classList.add('on')});
/* The bar across the bottom of a phone marks itself the same way. Saved games are
   a block on the homepage rather than a page of their own, so that one lights up
   on the homepage when the address names it. */
var tkey=(hseg==='events')?'events'
:(hseg==='plan')?'plan'
:((hseg===''||hseg==='index')&&location.hash==='#favs')?'favs':'';
if(tkey)Array.prototype.forEach.call(document.querySelectorAll('.tabbar a[data-tb]'),
function(a){if(a.getAttribute('data-tb')===tkey)a.className='tbb on'});

/* Light and dark. Starts on whatever the device prefers; once the button is pressed
   that choice is remembered and wins from then on. */
function theme(){return d.getAttribute('data-theme')||
(window.matchMedia&&matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')}
/* Both copies are bound and both are relabelled, so the panel row never says
   "Dark mode" while the page is already dark. The row carries a .tlab to write
   into; the header button is an icon and has only its aria-label. */
function paintTheme(){var dark=theme()==='dark';
Array.prototype.forEach.call(document.querySelectorAll('[data-themebtn]'),function(b){
b.setAttribute('aria-label',dark?'Switch to light mode':'Switch to dark mode');
var lab=b.querySelector('.tlab');if(lab)lab.textContent=dark?'Light mode':'Dark mode'})}
Array.prototype.forEach.call(document.querySelectorAll('[data-themebtn]'),function(b){
b.onclick=function(){var next=theme()==='dark'?'light':'dark';
d.setAttribute('data-theme',next);try{localStorage.setItem('pt_theme',next)}catch(e){}
paintTheme()}});
paintTheme();

/* Grid or list. One attribute on the page, so every list of games follows it. */
window.ptView=function(v){d.setAttribute('data-view',v);
try{localStorage.setItem('pt_view',v)}catch(e){}
Array.prototype.forEach.call(document.querySelectorAll('.vtog button'),function(b){
b.setAttribute('aria-pressed',b.dataset.v===v)})};
Array.prototype.forEach.call(document.querySelectorAll('.vtog button'),function(b){
b.setAttribute('aria-pressed',b.dataset.v===d.getAttribute('data-view'));
b.onclick=function(){ptView(b.dataset.v)}});

/* Games you looked at recently, so you can hop between them from any page. */
function recent(){try{return JSON.parse(localStorage.getItem('pt_recent'))||[]}catch(e){return[]}}
window.ptSeen=function(g){if(!g||!g.s)return;
var list=recent().filter(function(x){return x&&x.s!==g.s});
list.unshift(g);try{localStorage.setItem('pt_recent',JSON.stringify(list.slice(0,8)))}catch(e){}};

/* The side drawer and the search sheet. Both only exist on the pages about one
   game, where the row of sections is hidden to keep the page about the game. */
var scrim=null;
function shade(on){
if(on&&!scrim){scrim=document.createElement('div');scrim.className='scrim';
scrim.onclick=function(){shut()};document.body.appendChild(scrim)}
if(scrim)scrim.hidden=!on}
function shut(){var dr=document.getElementById('drawer'),sh=document.getElementById('sheet'),
mb=document.getElementById('menubtn'),am=document.getElementById('amenu'),
ab=document.getElementById('acctbar');
if(dr)dr.hidden=true;if(sh)sh.hidden=true;if(am)am.hidden=true;
if(mb)mb.setAttribute('aria-expanded','false');
if(ab)ab.setAttribute('aria-expanded','false');shade(false)}
var mb=document.getElementById('menubtn'),dr=document.getElementById('drawer');
if(mb&&dr)mb.onclick=function(e){e.stopPropagation();var show=dr.hidden;shut();
dr.hidden=!show;mb.setAttribute('aria-expanded',show?'true':'false');shade(show);
if(show){placePanel();var a=dr.querySelector('a');if(a)a.focus()}};
/* The name in the bar opens its own small menu under itself (17 Nov 2026). It used
   to open the whole panel, on the grounds that the panel already held the name and
   Sign out - and from 900px up the panel no longer does, so there is nothing left to
   disagree with. Delegated from the document, since ptPaint replaces this button
   every time /api/me answers and a handler put on the button itself would be thrown
   away with the old markup.
   e.target.closest is guarded because on iOS a click that has bubbled this far can
   arrive at a text node, which has no closest. */
var am=document.getElementById('amenu');
/* Put a card under the button it belongs to. Both of these are position:fixed, and
   pinning either to the window edge is wrong on a wide screen: the bar's own band is
   capped - 1200px, narrower again with the ad rails up - so the three-line button
   can sit hundreds of pixels inside the window.
   Measured at 1920px before this existed: 260px adrift. `edge` is which side of the
   card lines up with which side of the button. */
function drop(el,btn,edge){
if(!el||!btn)return;
var r=btn.getBoundingClientRect(),W=document.documentElement.clientWidth;
var gap=W<900?14:16;
/* Sideways from the button, but DOWN from the bar. The button is inset inside the
   bar by its padding, so hanging the card off the button put its top 5px above the
   bar's own bottom border - and the card is above the bar in the stacking order, so
   it drew over it. */
var hdr=document.querySelector('.hdr');
var below=(hdr?hdr.getBoundingClientRect().bottom:r.bottom)+(W<900?6:7);
el.style.top=Math.round(below)+'px';
var w=el.offsetWidth||240;
var x=edge==='right'?r.right-w:r.left;
/* Never off either edge, whatever a long display name does to the pill. */
x=Math.min(x,W-w-gap);
el.style.left=Math.round(Math.max(gap,x))+'px';
el.style.right='auto'}
/* Right edge to right edge, like the panel off the three lines. It used to hang
   from the button's LEFT edge, which was fine while the button was a 119px pill
   and is not now it is a 42px picture: a 218px card hung off the left of it ran
   out past the three-line button and was then shoved back by the keep-it-on-screen
   clamp, so it lined up with nothing at all. */
function placeMenu(){drop(am,document.getElementById('acctbar'),'right')}
function placePanel(){drop(dr,document.getElementById('menubtn'),'right')}
document.addEventListener('click',function(e){
var hit=e.target.closest&&e.target.closest('#acctbar');
/* Signed out the pill is a link to Roblox, not a button, and the menu is empty:
   intercepting it would swallow the click and open a blank card. */
if(!hit||hit.tagName!=='BUTTON')return;
e.stopPropagation();
if(!am)return;
var show=am.hidden;shut();
am.hidden=!show;
var btn=document.getElementById('acctbar');
if(btn)btn.setAttribute('aria-expanded',show?'true':'false');
if(show){placeMenu();shade(true);
var f=am.querySelector('button,a');if(f)f.focus()}});
/* A card pinned to the viewport has to follow the thing it points at. The bar is
   sticky, so its box only moves until the page has scrolled past the top of it. */
window.addEventListener('resize',function(){
if((am&&!am.hidden)||(dr&&!dr.hidden))shut()});
window.addEventListener('scroll',function(){
if(am&&!am.hidden)placeMenu();
if(dr&&!dr.hidden)placePanel()},{passive:true});

/* Search. The list of games is only fetched the first time it is opened.
   games.json is {g:[games], p:[the site's own pages]}; a page is offered only once
   something has been typed, and every word typed has to appear in it, so "adopt vs"
   finds a comparison while an empty box still lists games as it always did. An
   older plain array is still read, as games only. */
var sheet=document.getElementById('sheet'),GAMES=null,PAGES=[];
if(sheet){
var q=document.getElementById('q'),qout=document.getElementById('qout');
function draw(){
var t=q.value.trim().toLowerCase().replace(/['’]/g,'');
if(!GAMES){qout.innerHTML='<p>Loading the list of games&hellip;</p>';return}
var words=t.split(/ +/).filter(Boolean);
var pages=words.length?PAGES.filter(function(p){return words.every(function(w){
return p.k.indexOf(w)>-1})}).slice(0,6):[];
var hits=GAMES.filter(function(g){return (g.k||g.n.toLowerCase()).indexOf(t)>-1}).slice(0,25);
var ph=pages.map(function(p){
return '<a href="'+ptEsc(p.u)+'"><span class="ph" aria-hidden="true">&rarr;</span><span>'+
ptEsc(p.n)+'</span></a>'}).join('');
var gh=hits.map(function(g){
return '<a href="/game/'+ptEsc(g.s)+'">'+(g.i?'<img src="'+ptEsc(g.i)+
'" alt="" width="30" height="30" loading="lazy">':'<span class="ph" aria-hidden="true">'+
ptEsc(g.n.charAt(0).toUpperCase())+'</span>')+'<span>'+ptEsc(g.n)+'</span></a>'}).join('');
qout.innerHTML=(ph&&gh)?'<p>Pages</p>'+ph+'<p>Games</p>'+gh:(ph||gh||
'<p>Nothing matches that.</p>')}
/* The magnifier on a wide screen, and the first row of the phone panel. shut()
   closes the panel on the way, so opening search from inside it does the right
   thing. The list of games is still only fetched the first time. */
Array.prototype.forEach.call(document.querySelectorAll('[data-search]'),function(b){
b.onclick=function(e){e.stopPropagation();var show=sheet.hidden;shut();
if(!show)return;
sheet.hidden=false;shade(true);q.value='';draw();q.focus();
if(!GAMES)fetch('/games.json').then(function(r){return r.json()}).then(function(d){
if(Array.isArray(d))GAMES=d;else{GAMES=d.g||[];PAGES=d.p||[]}draw()}).catch(function(){qout.innerHTML='<p>Could not load the list. Please reload.</p>'})}});
q.oninput=draw;
sheet.onclick=function(e){if(e.target===sheet)shut()}}
document.addEventListener('keydown',function(e){if(e.key==='Escape')shut()});

/* The account menu, under the picture in the bar. ptPaint() rewrites that markup
   whenever /api/me answers, which can happen after this script has run and happens
   again on every repaint, so the button is reached by delegation from the document
   rather than held in a variable: a handler put on the button itself would be
   thrown away with the old markup and the menu would quietly stop opening.
   e.target.closest is guarded because on iOS a click that has bubbled this far can
   arrive at a text node, which has no closest and would throw - the same thing that
   once stopped the calendar links working. */
var box=document.getElementById('gpick');if(!box)return;
function pic(g,cls){return g.i?'<img src="'+ptEsc(g.i)+'" alt="" width="26" height="26" loading="lazy">'
:'<span class="ph '+(cls||'')+'" aria-hidden="true">'+ptEsc((g.n||'?').charAt(0).toUpperCase())+'</span>'}
var here=window.PT_GAME||null,list=recent();
if(here){ptSeen(here);list=recent()}
var others=list.filter(function(g){return !here||g.s!==here.s});
var label=here?pic(here)+'<span class="nm">'+ptEsc(here.n)+'</span>':
'<span class="nm">Pick a game</span>';
box.innerHTML='<button type="button" id="gbtn" aria-expanded="false" aria-haspopup="true">'+
label+'<span class="caret">&#9660;</span></button><div class="gmenu" id="gmenu" hidden></div>';
var btn=document.getElementById('gbtn'),menu=document.getElementById('gmenu');
menu.innerHTML=(others.length?'<p>Recently viewed</p>'+others.map(function(g){
return '<a href="/game/'+ptEsc(g.s)+'" title="'+ptEsc(g.n)+'">'+pic(g)+'<span class="nm">'+ptEsc(g.n)+'</span></a>'}).join(''):
'<p>No games opened yet</p>')+'<a class="all" href="/">Browse all games</a>';
/* Below 900px the list keeps its own width (see .gpick .gmenu), but it hangs from a
   box that starts about 145px in, so at 252px or more it ran off the right of a
   390px phone. It is held inside the screen here, because how far in the box
   starts depends on the logo and is not a number CSS can know. */
function fit(){if(!window.matchMedia||!matchMedia('(max-width:899px)').matches){
menu.style.maxWidth=menu.style.minWidth='';return}
var room=document.documentElement.clientWidth-box.getBoundingClientRect().left-10;
menu.style.maxWidth=room+'px';menu.style.minWidth=Math.min(252,room)+'px'}
function open(on){if(on)fit();menu.hidden=!on;btn.setAttribute('aria-expanded',on?'true':'false')}
btn.onclick=function(e){e.stopPropagation();open(menu.hidden)};
document.addEventListener('click',function(e){if(!box.contains(e.target))open(false)});
document.addEventListener('keydown',function(e){if(e.key==='Escape')open(false)});
})();

/* The Install app parts. Its own function because the block above gives up early on
   any page without the game switcher, and these are on other pages.

   Two things, and neither is the old panel row:
     [data-install]     a real install button, shown ONLY where the browser has
                        actually offered. It lives on /install, which explains the
                        steps in words for every browser that never offers - so
                        there is no longer any need to hide instructions behind a
                        toggle, and nothing to show where nothing can be done.
     [data-installlink] the link to /install from a game page, hidden once the site
                        IS installed, because there is nothing left to explain. */
(function(){
var btns=document.querySelectorAll('[data-install]');
var links=document.querySelectorAll('[data-installlink]');
if(!btns.length&&!links.length)return;
function paint(){
var inst=ptInstalled();
Array.prototype.forEach.call(btns,function(b){b.hidden=inst||!PT.prompt});
Array.prototype.forEach.call(links,function(a){a.hidden=inst})}
/* Called again if the browser makes its offer after this has already run. */
PT.onprompt=paint;
paint();
/* Delegated, because paint may hide and show these at any time and because a tap on
   iOS can arrive at a text node, which has no closest. */
document.addEventListener('click',function(e){
var b=e.target.closest&&e.target.closest('[data-install]');
if(!b||!PT.prompt)return;
/* An offer can only be used once, so it is taken rather than copied. */
var offer=PT.prompt;PT.prompt=null;
offer.prompt();
if(offer.userChoice)offer.userChoice.then(paint,paint)});
/* Installed while the page was open: there is nothing left to offer or explain. */
window.addEventListener('appinstalled',function(){PT.prompt=null;paint()});
/* On /install, open the section for the device being used. They are all shut in the
   markup, so somebody with no JavaScript gets three closed drawers with readable
   headings rather than one opened at random. */
var devs=document.querySelectorAll('.howto[data-dev]');
if(devs.length){
var want=ptIOS()?'ios'
:/Android/i.test(navigator.userAgent)?'android':'desktop';
Array.prototype.forEach.call(devs,function(d){
if(d.dataset.dev===want)d.open=true})}
})();
/* Share (1 Jan 2027). The phone share sheet where there is one, otherwise copy the
   page address. Bound by delegation so every [data-share] works, including ones
   added later. Nothing is recorded anywhere. */
(function(){
function addr(){var c=document.querySelector('link[rel=canonical]');return c&&c.href?c.href:location.href}
function said(b,t){if(!b.dataset.lbl)b.dataset.lbl=b.textContent;b.textContent=t;
clearTimeout(b._t);b._t=setTimeout(function(){b.textContent=b.dataset.lbl},2200)}
function fallback(u,b){var ta=document.createElement('textarea');ta.value=u;
ta.setAttribute('readonly','');ta.style.position='fixed';ta.style.opacity='0';
document.body.appendChild(ta);ta.select();var ok=false;
try{ok=document.execCommand('copy')}catch(x){}
document.body.removeChild(ta);said(b,ok?'Link copied':'Copy this page address')}
document.addEventListener('click',function(e){
var b=e.target&&e.target.closest&&e.target.closest('[data-share]');if(!b)return;
e.preventDefault();var u=addr();
if(navigator.share&&matchMedia('(pointer:coarse)').matches){
navigator.share({title:document.title,url:u}).catch(function(){});return}
if(navigator.clipboard&&navigator.clipboard.writeText){
navigator.clipboard.writeText(u).then(function(){said(b,'Link copied')},function(){fallback(u,b)})}
else fallback(u,b)})
})();"""

# Shared by every page that draws a week of player counts.
SHARED_JS = """var DAY=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
/* Which games a tool opens on when the address names none (/compare, /plan): the
   ones this visitor looked at most recently (pt_recent, this browser only, never
   sent), then the most played. Returns slugs, at least two when there are two. */
function ptPicks(games){var out=[],have={};games.forEach(function(g){have[g.s]=1});
var r=[];try{r=JSON.parse(localStorage.getItem('pt_recent'))||[]}catch(e){}
r.forEach(function(x){if(x&&have[x.s]&&out.indexOf(x.s)<0)out.push(x.s)});
games.slice().sort(function(x,y){return (y.a||0)-(x.a||0)}).forEach(function(g){
if(out.indexOf(g.s)<0)out.push(g.s)});return out}
/* A live countdown on anything carrying data-at, a moment in unix seconds. Used by
   the next-event and next-update lines; the quiet-window countdown on a game page
   predates it and keeps its own ticker, because that one also has to work out WHICH
   hour it is aiming at every five minutes.
   The elements are looked up on every tick rather than once, because the next-update
   one does not exist until PATTERN_JS has worked out when that is. */
function ptCountdowns(){ /* see the note above */
function gap(s){
if(s<=0)return null;
var d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),x=Math.floor(s%60);
if(d)return d+'d '+h+'h '+m+'m';
if(h)return h+'h '+m+'m '+(x<10?'0':'')+x+'s';
return m+'m '+(x<10?'0':'')+x+'s'}
function tick(){
Array.prototype.forEach.call(document.querySelectorAll('[data-at]'),function(el){
var left=gap(+el.dataset.at-Math.floor(Date.now()/1000));
el.textContent=left?(el.dataset.pre||'')+left:(el.dataset.done||'happening now')})}
tick();setInterval(tick,1000)}
var W=['no data','very quiet','quiet','average','busy','very busy'];
function $(id){return document.getElementById(id)}
function fmt(h){return (h%12||12)+(h<12?' AM':' PM')}
/* Game names and picture addresses come from Roblox, so make them safe before they
   go anywhere near innerHTML. A name with a quote or an angle bracket in it would
   otherwise break the page. */
var ESCMAP={'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return ESCMAP[c]})}
/* How many whole hours ahead of UTC the visitor is. Rounded, because our buckets are
   whole hours and places like India are half an hour off. Every page must use this one
   function, or the homepage and the game pages would disagree by an hour. */
function tzOff(){return Math.round(-new Date().getTimezoneOffset()/60)}
/* Our numbers are in UTC; shift them into whatever timezone the visitor is in. */
function toLocal(M){var off=tzOff(),L=[[],[],[],[],[],[],[]];
for(var d=0;d<7;d++)for(var h=0;h<24;h++)L[d][h]=null;
for(var d=0;d<7;d++)for(var h=0;h<24;h++){var t=h+off,dd=d;
while(t<0){t+=24;dd=(dd+6)%7}while(t>=24){t-=24;dd=(dd+1)%7}L[dd][Math.floor(t)]=M[d][h]}
return L}
/* Splits the numbers into five bands so "busy" means busy *for this game*. */
function bands(L){var v=[];for(var d=0;d<7;d++)for(var h=0;h<24;h++)if(L[d][h]!=null)v.push(L[d][h]);
v.sort(function(a,b){return a-b});
var q=[.2,.4,.6,.8].map(function(p){return v[Math.floor(p*(v.length-1))]});
return {max:v[v.length-1]||1,lo:v[0]||0,level:function(x){if(x==null)return 0;var n=1;
for(var i=0;i<4;i++)if(x>q[i])n++;return n}}}
/* The floor and ceiling the day graph is drawn between. Starting the axis at zero
   wastes the bottom of the chart on space no game ever visits: measured across the
   live site, one day's line used only 39% of the height, which is what makes a day
   read as a gentle curve. Running the axis from the week's quietest hour to its
   busiest lifts that to about 52%. It is the WEEK's range, not the day's, so the
   seven days stay comparable - scale each day to itself and a quiet Tuesday looks
   exactly like a heaving Saturday. The 8% padding keeps the extremes off the edges. */
function graphRange(B){var pad=(B.max-B.lo)*.08||1;
return {f:Math.max(0,B.lo-pad),c:B.max+pad}}
function nowDay(){return (new Date().getDay()+6)%7}
/* Where dayGraph puts point i of N+1, in its 720-wide box. The left 72 is the
   gutter the scale is written in (HTML, so it stays readable on a phone), and
   graphCursor and the busiest-hours page read the same numbers from here. */
var GPL=72,GPR=14;
function gX(i,N){return GPL+i*(720-GPL-GPR)/N}
/* Round values for the scale down the left of a graph, about four steps apart,
   between the floor f and the ceiling c of the box. */
function gTicks(f,c){var raw=(c-f)/4||1,mag=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10)),st=mag*10;
[1,2,2.5,5,10].some(function(m){if(m*mag>=raw){st=m*mag;return true}return false});
if(st<10)st=Math.max(1,Math.ceil(st));
/* A narrow range can leave only two lines, which reads as two stray numbers
   rather than a scale, so the step is halved; never below 1, because players
   and percentages are written as whole numbers. */
function put(){var o=[];for(var k=Math.ceil(f/st-1e-9);k*st<=c+1e-9;k++)o.push(k*st);return o}
var out=put();if(out.length<3&&st>1){st=Math.max(1,Math.floor(st/2));out=put()}
return out}
/* 1234 -> 1.23K, 5000000 -> 5M. */
function gNum(v){var a=Math.abs(v);if(a>=1e6)return +(v/1e6).toFixed(2)+'M';
if(a>=1e3)return +(v/1e3).toFixed(2)+'K';return String(Math.round(v))}
/* Draws one day as a line with a see-through wash underneath, so the shape of the
   day reads as a trend instead of 24 separate bars. Gaps in the data break the line
   rather than being drawn as zero, which would invent a quiet hour that we never saw.
   The box is 720x320. It was 720x250, which drew 865x300 on a laptop - nearly three
   times wider than tall - and a day's entire rise and fall came to 126 real pixels
   spread over 865, which reads as a gentle curve whatever the numbers do. Height is
   half of why a day now looks like a day; graphRange() is the other half. Keep the
   two in step with graphCursor, which repeats H and would float off the line. */
function dayGraph(vals,R,label,hue,opt){
/* opt is optional and only /compare passes it. opt.more adds further lines on the
   same scale, each [vals,hue]; opt.lab writes the two scale numbers. The first
   series is drawn last so it sits on top. With no opt the drawing is the one the
   game page has always had. */
opt=opt||{};
var W=720,H=320,top=16,bot=H-26,span=bot-top;
var rng=(R.c-R.f)||1;
/* N is the last index: 23 for a day's hours, 6 for the days of a week. */
var N=vals.length-1;
var x=function(i){return gX(i,N)},y=function(v){return bot-((v-R.f)/rng)*span};
var S=[[vals,hue]].concat(opt.more||[]),multi=S.length>1;
var lab=opt.lab||gNum;
var line='',wash='',dots='',defs='',locks='';
S.slice().reverse().forEach(function(s){var v=s[0],hu=s[1],gid=multi?'wash-'+hu:'wash';
var runs=[],cur=[];
for(var i=0;i<=N;i++){if(v[i]==null){if(cur.length)runs.push(cur);cur=[]}else cur.push(i)}
if(cur.length)runs.push(cur);
var ln='',wsh='';
runs.forEach(function(r){
var d=r.map(function(i,n){return (n?'L':'M')+x(i).toFixed(1)+' '+y(v[i]).toFixed(1)}).join(' ');
ln+=d+' ';
if(r.length>1)wsh+=d+' L'+x(r[r.length-1]).toFixed(1)+' '+bot+' L'+x(r[0]).toFixed(1)+' '+bot+' Z ';
r.forEach(function(i){dots+='<circle cx="'+x(i).toFixed(1)+'" cy="'+y(v[i]).toFixed(1)+
'" r="4" fill="var(--'+hu+')" stroke="var(--ink)" stroke-width="1.5" '+
'vector-effect="non-scaling-stroke"/>'})});
/* Two washes stacked at full strength turn into a muddy block, so each is lighter
   when there is more than one. */
defs+='<linearGradient id="'+gid+'" x1="0" y1="0" x2="0" y2="1">'+
'<stop offset="0" stop-color="var(--'+hu+')" stop-opacity="'+(multi?'.24':'.42')+'"/>'+
'<stop offset="1" stop-color="var(--'+hu+')" stop-opacity=".02"/></linearGradient>';
wash+='<path d="'+wsh+'" fill="url(#'+gid+')"/>';
line+='<path d="'+ln+'" fill="none" stroke="var(--'+hu+')" stroke-width="2.5" '+
'vector-effect="non-scaling-stroke" '+
'stroke-linejoin="round" stroke-linecap="round"/>';
locks+='<circle r="6.5" fill="var(--ink)" stroke="var(--'+hu+')" stroke-width="2.5" class="lockdot"/>'});
/* The scale down the left: faint lines across the box at round values, and the
   values themselves as HTML beside it, so the numbers keep their size on a phone
   instead of shrinking with the drawing. The box runs from the week's quietest
   hour to its busiest rather than from zero, and the numbers on the scale are
   what say so - the lowest line is labelled with what it really stands for. */
var T=gTicks(R.f,R.c),grid='',ylab='';
T.forEach(function(t){var yy=y(t).toFixed(1);
grid+='<line x1="'+GPL+'" y1="'+yy+'" x2="'+(W-GPR)+'" y2="'+yy+'" stroke="var(--line)" '+
'stroke-width="1" vector-effect="non-scaling-stroke"/>';
ylab+='<span class="gyl" style="top:'+(y(t)/H*100).toFixed(2)+'%;right:'+
((1-(GPL-10)/W)*100).toFixed(2)+'%">'+lab(t)+'</span>'});
return '<div class="gaxd"><svg class="graph" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+label+'" '+
'tabindex="0">'+
'<defs>'+defs+'</defs>'+grid+
wash+line+dots+
'<g class="cursor" opacity="0"><line y1="'+top+'" y2="'+bot+'" stroke="var(--ink)" '+
'stroke-width="1.5" stroke-dasharray="4 4"/>'+locks+'</g></svg>'+ylab+'</div>'}

/* Lets people drag or click along a graph to read off any hour. Works with a mouse,
   a finger, and the arrow keys, and falls back to doing nothing if the browser
   cannot measure the svg. The readout element is optional. */
function graphCursor(svg,out,vals,R,opt){
if(!svg)return;
/* opt, from /compare only: opt.more is the same list dayGraph was given, and
   opt.say(i) writes the readout for hour i. */
/* /busiest-hours passes a plain function say(i,v) instead, and gets show(i) back
   so a heatmap square pressed elsewhere can put the cross on an hour. */
if(typeof opt==='function'){var sayf=opt;opt={say:function(i){return sayf(i,vals[i])}}}
opt=opt||{};
var N=vals.length-1;
var S=[vals].concat((opt.more||[]).map(function(m){return m[0]}));
function has(i){for(var k=0;k<S.length;k++)if(S[k][i]!=null)return true;return false}
function say(i){return opt.say?opt.say(i):'<b>'+fmt(i)+'</b> &middot; about <b>'+
vals[i].toLocaleString()+'</b> players'}
/* H must match dayGraph's, or the crosshair floats off the line. */
var W=720,H=320,top=16,bot=H-26,span=bot-top,rng=(R.c-R.f)||1;
var g=svg.querySelector('.cursor'),line=g.querySelector('line'),cds=g.querySelectorAll('circle');
var at=-1;
/* What the readout says when nobody is dragging. It used to say nothing, which
   left a hole under the graph that read as something failing to load rather than
   as a space waiting to be used. The latest hour we have a reading for is the one
   worth resting on. */
var last=-1;
for(var li=N;li>=0;li--){if(has(li)){last=li;break}}
function rest(){
if(!out)return;
out.innerHTML=last<0?'':say(last)}
var gLastMouse=null;
function show(i){
if(i<0||i>N||!has(i)){g.setAttribute('opacity','0');at=-1;rest();tipHide();return}
at=i;
var x=gX(i,N);
line.setAttribute('x1',x);line.setAttribute('x2',x);
/* dayGraph writes the dots last series first, so series k is counted from the end. */
S.forEach(function(v,k){var c=cds[cds.length-1-k];if(!c)return;
if(v[i]==null){c.setAttribute('opacity','0');return}
c.setAttribute('opacity','1');c.setAttribute('cx',x);c.setAttribute('cy',bot-((v[i]-R.f)/rng)*span)});
g.setAttribute('opacity','1');
var txt=say(i);
if(out)out.innerHTML=txt;
if(gLastMouse)tipShow(txt,gLastMouse[0],gLastMouse[1],svg)}
function fromX(clientX){
var r=svg.getBoundingClientRect();
if(!r.width)return -1;
var vx=(clientX-r.left)/r.width*W;
return Math.max(0,Math.min(N,Math.round((vx-GPL)/((W-GPL-GPR)/N))))}
function move(e){
var t=e.touches&&e.touches[0];
var cx=t?t.clientX:e.clientX;
if(cx==null)return;
if(t)e.preventDefault();          /* stop the page scrolling while dragging the graph */
show(fromX(cx))}
var down=false;
svg.addEventListener('mousedown',function(e){gLastMouse=[e.clientX,e.clientY];
down=true;move(e)});
svg.addEventListener('mousemove',function(e){gLastMouse=[e.clientX,e.clientY];
if(down||e.buttons===0)move(e)});
window.addEventListener('mouseup',function(){down=false});
svg.addEventListener('mouseleave',function(){gLastMouse=null;tipHide();
if(!down)show(-1)});
svg.addEventListener('touchstart',move,{passive:false});
svg.addEventListener('touchmove',move,{passive:false});
svg.addEventListener('keydown',function(e){
if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();
var i=at<0?0:at+(e.key==='ArrowRight'?1:-1);
while(i>=0&&i<=N&&!has(i))i+=(e.key==='ArrowRight'?1:-1);
if(i>=0&&i<=N)show(i)}
else if(e.key==='Escape')show(-1)});
/* The resting state has to be written once at the start too, not only when a
   drag ends: show() is never called on load, so without this the line under the
   graph sat empty until somebody had hovered over it and come away again. */
rest();
return show;
}
/* The next good time to play: looks at the next 48 hours in the visitor's own timezone. */
function nextBlock(L,mode){var now=new Date(),list=[];
for(var i=0;i<48;i++){var t=new Date(now.getTime()+(i+1)*3600000);
var v=L[(t.getDay()+6)%7][t.getHours()];if(v!=null)list.push({i:i+1,v:v,t:t})}
if(!list.length)return null;
var pick=list[0];for(var j=1;j<list.length;j++){
if(mode==='quiet'?list[j].v<pick.v:list[j].v>pick.v)pick=list[j]}
var at=list.indexOf(pick),len=1;
for(var k=at+1;k<list.length;k++){var ok=mode==='quiet'?list[k].v<=pick.v*1.25:list[k].v>=pick.v*.8;
if(!ok)break;len++}
pick.len=len;return pick}
/* A gap in time for a ticking clock, e.g. "2h 14m 07s". Seconds are only padded when
   a bigger unit is next to them, so a short wait reads as "9s" and not "09s". */
function ticker(ms){var s=Math.max(0,Math.round(ms/1000));
var d=Math.floor(s/86400);
if(d)return d+' day'+(d>1?'s':'')+' '+Math.floor(s%86400/3600)+'h';
var h=Math.floor(s/3600),m=Math.floor(s%3600/60),ss=s%60;
if(h)return h+'h '+(m<10?'0':'')+m+'m '+(ss<10?'0':'')+ss+'s';
if(m)return m+'m '+(ss<10?'0':'')+ss+'s';
return ss+'s'}
/* The box that follows the pointer on a computer, in place of the line of text
   under the chart. One box for every chart on the page: it is moved and refilled
   rather than made again, so a page with four charts still has one of them.
   It is only ever shown for a mouse. A finger covers the thing it is pointing at,
   so on a touch screen the readout under the chart is still the answer - which is
   why that line is hidden by CSS at 900px and not deleted. */
var chtip=null;
function tipEl(){
if(!chtip){chtip=document.createElement('div');chtip.className='chtip';
chtip.setAttribute('aria-hidden','true');document.body.appendChild(chtip)}
return chtip}
/* Sits to the right of the pointer, and flips to the LEFT of it once there is not
   room on the right - so near the right edge of the screen it is never cut off.
   It is measured parked at the top left, because a fixed box near the right edge
   is squeezed by the edge itself and would report itself narrower than it is.
   It used to be capped at 260px with nowrap, which let a long readout spill out of
   the box: the box was measured at 260 while the words ran on past it, so the flip
   came too late and the end of the line was cut off. The window is measured
   without its scrollbar (clientWidth), which innerWidth includes. */
/* box is the chart being read. Once the pointer is over its RIGHT HALF the box
   goes on the left of the pointer (owner's call, 20 Nov 2026): flipping only at
   the edge of the screen never happened on a wide monitor, where the chart ends
   long before the screen does, and the box then sat over the right-hand end of
   the line - the part being read. */
function tipShow(html,cx,cy,box){
var t=tipEl();t.innerHTML=html;t.style.left='0px';t.style.top='0px';t.className='chtip on';
var de=document.documentElement,vw=de.clientWidth,vh=de.clientHeight;
var w=t.offsetWidth,h=t.offsetHeight,pad=14,edge=8;
var r=box&&box.getBoundingClientRect?box.getBoundingClientRect():null;
var left=r&&r.width?cx>r.left+r.width/2:false;
var x=left?cx-w-pad:cx+pad,y=cy-h-pad;
if(x+w>vw-edge)x=cx-w-pad;
if(x<edge)x=edge;
if(y<edge)y=cy+pad;
if(y+h>vh-edge)y=vh-h-edge;
t.style.left=x+'px';t.style.top=y+'px'}
function tipHide(){if(chtip)chtip.className='chtip'}

/* Makes a chart drawn at build time draggable, the way graphCursor does for the
   hourly graph: drag, hover, tap, touch-drag sideways, or the arrow keys. The
   positions come ready-made from scrub() in build_site.py as percentages of the
   box, so nothing here has to repeat the chart's own maths. A sideways drag reads
   the chart and an up-down one still scrolls the page (touch-action pan-y). */
function scrubChart(el){
var P;try{P=JSON.parse(el.getAttribute('data-scrub'))}catch(e){return}
if(!P||!P.length)return;
var ln=el.querySelector('.sline'),dots=el.querySelectorAll('.sdot'),
out=el.nextElementSibling,at=-1,down=false;
/* The same rule as the hourly graph: at rest this says the most recent point
   rather than nothing, so the line under the chart is never an unexplained gap. */
var lastMouse=null;
function rest(){if(out)out.innerHTML=P[P.length-1][2];tipHide()}
function show(i){
if(i<0||i>=P.length){el.classList.remove('on');ln.hidden=true;at=-1;rest();return}
at=i;var p=P[i];ln.style.left=p[0]+'%';ln.hidden=false;
for(var k=0;k<dots.length;k++){dots[k].style.left=p[0]+'%';dots[k].style.top=p[1][k]+'%'}
el.classList.add('on');if(out)out.innerHTML=p[2];
if(lastMouse)tipShow(p[2],lastMouse[0],lastMouse[1],el)}
function fromX(cx){var r=el.getBoundingClientRect();if(!r.width)return -1;
return Math.max(0,Math.min(P.length-1,Math.round((cx-r.left)/r.width*(P.length-1))))}
el.addEventListener('pointerdown',function(e){down=true;
lastMouse=e.pointerType==='mouse'?[e.clientX,e.clientY]:null;show(fromX(e.clientX))});
el.addEventListener('pointermove',function(e){
lastMouse=e.pointerType==='mouse'?[e.clientX,e.clientY]:null;
if(down||e.pointerType==='mouse')show(fromX(e.clientX))});
window.addEventListener('pointerup',function(){down=false});
el.addEventListener('pointercancel',function(){down=false});
el.addEventListener('pointerleave',function(e){lastMouse=null;tipHide();
if(e.pointerType==='mouse'&&!down)show(-1)});
el.addEventListener('keydown',function(e){
if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();
show(at<0?(e.key==='ArrowRight'?0:P.length-1):
Math.max(0,Math.min(P.length-1,at+(e.key==='ArrowRight'?1:-1))))}
else if(e.key==='Escape')show(-1)});
rest()}
"""

# Writes the "updates usually arrive on a Friday around 2 PM" line. The page that
# uses it defines P first, so the same code serves any game.
PATTERN_JS = """
/* When the next update is predicted to land, as a live countdown.
   P.wd and P.hour are UTC, so the moment is worked out in UTC and the browser shows
   it in local time by itself - the same rule every other time on this site follows.
   Only drawn when an hour is known: a prediction of "some time on Friday" is not
   something to count seconds down to, and saying so would be pretending to a
   precision the data does not have. */
if(P&&P.hour!=null&&$('nextupd')){
var now=new Date();
var at=Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate(),P.hour,0,0);
var want=(P.wd+1)%7;
at+=((want-new Date(at).getUTCDay()+7)%7)*86400000;
if(at<=now.getTime())at+=7*86400000;
$('nextupd').innerHTML='Next update expected in <span class="cd" data-at="'+
Math.floor(at/1000)+'" data-done="any time now"></span>';}
if(P&&$('pattern')){var pd=P.wd,ph=P.hour,every=P.every?
', about every '+P.every+' day'+(P.every>1?'s':''):'';
if(ph!=null){var pt=ph+tzOff();
while(pt<0){pt+=24;pd=(pd+6)%7}while(pt>=24){pt-=24;pd=(pd+1)%7}
$('pattern').innerHTML='Updates usually arrive on a <b>'+DAY[pd]+'</b> around <b>'+fmt(pt)+
'</b> your time'+every+'. Worked out from the last '+P.n+' updates and busy days.'}
else $('pattern').innerHTML='Updates usually arrive on a <b>'+DAY[pd]+'</b>'+every+
'. Worked out from the last '+P.n+' updates and busy days.'}"""

GAME_JS = """var M=__DATA__,L=toLocal(M),B=bands(L),nd=nowDay(),nh=new Date().getHours();
var best=null,worst=null,dayq=null;
for(var d=0;d<7;d++)for(var h=0;h<24;h++){var v=L[d][h];if(v==null)continue;
if(!best||v<best[2])best=[d,h,v];if(!worst||v>worst[2])worst=[d,h,v];
if(h>=8&&h<=21&&(!dayq||v<dayq[2]))dayq=[d,h,v]}
var nl=B.level(L[nd][nh]);
$('now').innerHTML=nl?'Right now it is usually <b>'+W[nl]+'</b>.':'';
$('best').innerHTML='Busiest: <b>'+DAY[worst[0]]+' around '+fmt(worst[1])+'</b>.';
$('quiet').innerHTML='Quietest: <b>'+DAY[best[0]]+' around '+fmt(best[1])+'</b>'+
(dayq&&(dayq[0]+':'+dayq[1])!=(best[0]+':'+best[1])?' (or <b>'+DAY[dayq[0]]+' around '+fmt(dayq[1])+
'</b> if you play during the day).':'.');

/* Plan my session: a live countdown to the next quiet or busy stretch.
   plan() works out which hour we are aiming at; tick() only rewrites the clock, so the
   digits can move every second without redoing the maths. */
var mode='quiet',aim=null;
function plan(){
Array.prototype.forEach.call(document.querySelectorAll('#planbtns button'),function(b){
b.setAttribute('aria-pressed',b.dataset.m===mode)});
var p=nextBlock(L,mode);
if(!p){aim=null;$('cdw').hidden=true;
$('plantxt').textContent='Not enough player counts yet to work out the next '+
(mode==='quiet'?'quiet':'busy')+' stretch.';return}
aim=new Date(p.t);aim.setMinutes(0,0,0);
$('cdlab').textContent=(mode==='quiet'?'Quietest':'Busiest')+' window starts in';
$('plantxt').innerHTML='That is <b>'+DAY[(aim.getDay()+6)%7]+' at '+fmt(aim.getHours())+
'</b> your time, when it is usually <b>'+W[B.level(p.v)]+'</b> with about '+
p.v.toLocaleString()+' players. It stays that way for about <b>'+p.len+
' hour'+(p.len>1?'s':'')+'</b>.';
$('cdw').hidden=false;tick()}

function tick(){if(!aim)return;
var ms=aim-new Date();
if(ms<=0){plan();return}      /* the window has arrived: work out the one after it */
$('cd').textContent=ticker(ms)}
Array.prototype.forEach.call(document.querySelectorAll('#planbtns button'),function(b){
b.onclick=function(){mode=b.dataset.m;plan()}});
plan();setInterval(tick,1000);setInterval(plan,300000);

/* One day at a time */
function show(d){
Array.prototype.forEach.call($('days').querySelectorAll('button'),function(b,i){
b.setAttribute('aria-pressed',i==d)});
var lo=null,hi=null;
for(var h=0;h<24;h++){var v=L[d][h];if(v==null)continue;
if(!lo||v<lo[1])lo=[h,v];if(!hi||v>hi[1])hi=[h,v]}
var R=graphRange(B);
$('bars').innerHTML=dayGraph(L[d],R,DAY[d]+': players through the day','acc');
graphCursor($('bars').querySelector('.graph'),$('readout'),L[d],R);
/* The axis does not start at zero, and that still has to be said or the shape
   overstates the swing - it is said ON the graph now, as the two numbers its top
   and bottom stand for, rather than as a sentence underneath it. */
$('dtxt').textContent=lo?'On '+DAY[d]+' it is quietest around '+fmt(lo[0])+' and busiest around '+fmt(hi[0])+
'.':'No player counts for this day yet.'}
DAY.forEach(function(n,i){var b=document.createElement('button');b.textContent=n.slice(0,3);
b.setAttribute('aria-label',n);b.onclick=function(){show(i)};$('days').appendChild(b)});

/* The whole week */
var g='<div></div>';['12 AM','6 AM','12 PM','6 PM'].forEach(function(t){
g+='<span style="grid-column:span 6">'+t+'</span>'});
for(var d=0;d<7;d++){g+='<div>'+DAY[d].slice(0,3)+'</div>';
for(var h=0;h<24;h++){var v=L[d][h];
g+='<div class="c'+(d==nd&&h==nh?' now':'')+'" data-d="'+d+'" data-h="'+h+'" title="'+
DAY[d]+' '+fmt(h)+': about '+(v||0).toLocaleString()+' players" style="background:'+
(v==null?'transparent':'var(--l'+B.level(v)+')')+'"></div>'}}
$('hm').innerHTML=g;show(nd);

/* A square says what it is worth when it is pointed at or pressed. The title
   attribute said the same thing, but a tooltip takes a second of hovering, never
   appears on a phone at all, and cannot be read out - so on a touch screen the
   whole grid was a picture with no numbers in it. Hover follows the pointer and a
   tap holds, which is why the selected one keeps its ring. */
var hmo=$('hmout'),hmSel=null;
function hmText(c){
var d=+c.dataset.d,h=+c.dataset.h,v=L[d][h];
return v==null
?'<b>'+DAY[d]+' '+fmt(h)+'</b> &middot; no readings for this hour yet'
:'<b>'+DAY[d]+' '+fmt(h)+'</b> &middot; about <b>'+v.toLocaleString()+'</b> players'}
/* The same answer in two places, for the same reason the graphs do it: on a computer
   it rides beside the pointer, and on a touch screen it stays in the line under the
   grid, because a finger covers the square it is pointing at. The line is hidden by
   CSS from 900px up rather than deleted - see .readout.chartout. */
function hmSay(c,e){
var txt=hmText(c);hmo.innerHTML=txt;
if(e&&e.pointerType==='mouse')tipShow(txt,e.clientX,e.clientY,$('hm'))}
function hmPick(c){
if(hmSel)hmSel.classList.remove('sel');
hmSel=c;c.classList.add('sel');hmSay(c)}
$('hm').addEventListener('pointerover',function(e){
var c=e.target&&e.target.closest&&e.target.closest('.c[data-d]');
if(c&&e.pointerType==='mouse')hmSay(c,e)});
/* Following the pointer, not just appearing once: the squares are 26px apart, so
   moving along a day without this left the box behind on the first one. */
$('hm').addEventListener('pointermove',function(e){
if(e.pointerType!=='mouse')return;
var c=e.target&&e.target.closest&&e.target.closest('.c[data-d]');
if(c)hmSay(c,e);else tipHide()});
$('hm').addEventListener('pointerleave',function(e){
if(e.pointerType!=='mouse')return;tipHide();
hmSel?hmSay(hmSel):hmo.textContent='Pick a box to see how many play then.'});
$('hm').addEventListener('click',function(e){
var c=e.target&&e.target.closest&&e.target.closest('.c[data-d]');
if(c)hmPick(c)});
Array.prototype.forEach.call(document.querySelectorAll('[data-scrub]'),scrubChart);
(function(){var fl=$('facts'),mb=document.querySelector('.morestats');if(!fl||!mb)return;
fl.classList.add('fold');mb.onclick=function(){var o=fl.classList.toggle('open');
mb.setAttribute('aria-expanded',o);mb.textContent=o?'Fewer stats':'More stats'}})();"""

HOME_JS = """var G=__GAMES__;
/* Each game carries 168 digits: one busy-ness level per hour of the week, in UTC.
   Work out which of those digits is "now" by going from local time back to UTC. */
var off=tzOff();
var now=new Date(),nd=(now.getDay()+6)%7,nh=now.getHours();
var ut=nh-off,ud=nd;
while(ut<0){ut+=24;ud=(ud+6)%7}while(ut>=24){ut-=24;ud=(ud+1)%7}
var cell=ud*24+ut;
G.forEach(function(g){g.lv=+g.l.charAt(cell)});

/* "What are you looking for?" really does narrow the list: it hides the games that
   are not quiet (or not busy) at this moment in the visitor's timezone, puts the
   best ones first, and tags each with how busy it is now.

   Every game's five levels are worked out from its own week, so "busy" means busy
   for that game. Games mostly get busy at the same times of day, though, so at
   8pm nothing is quiet and at 5am nothing is busy. When nothing matches we show
   the whole list in order instead of an empty page, and say why. */
var all=$('__GRID__'),original=Array.prototype.slice.call(all.children);
var by={};G.forEach(function(g){by[g.s]=g});
/* Set by the Busy now / Quiet now links in the bar. Anything else is ignored, so
   a made-up address cannot put the page into a state it has no button for. */
var want=(function(){try{var m=/[?&]for=(busy|quiet)/.exec(location.search);
return m?m[1]:''}catch(e){return ''}})(),term='';
function lv(li){var g=by[li.dataset.s];return g?g.lv:0}
/* strict() is what "quiet" and "busy" really mean: the bottom two of a game's own
   five levels, or the top two. fits() is what we filter on, and it is allowed to
   widen. Every game follows roughly the same daily rhythm, so at 8pm no game is
   quiet by its own standards and at 5am none is busy: filtering on strict() alone
   came up empty for 85 of the week's 168 hours for "quiet" and 67 for "busy", which
   reads as a broken page rather than as an answer. So the band widens only as far as
   it has to -- to the quietest (or busiest) level any game is actually at right now.
   When some games really are quiet, lo is already 1 or 2 and nothing changes. */
function strict(l){return want==='quiet'?(l>0&&l<=2):(l>=4)}
var band={lo:2,hi:4,relaxed:false};
function setBand(){
var seen=[];G.forEach(function(g){if(g.lv)seen.push(g.lv)});
if(!seen.length){band={lo:2,hi:4,relaxed:false};return}
var lo=Math.min.apply(null,seen),hi=Math.max.apply(null,seen);
band={lo:Math.max(2,lo),hi:Math.min(4,hi),relaxed:want==='quiet'?lo>2:hi<4}}
function fits(l){if(!want)return true;
return want==='quiet'?(l>0&&l<=band.lo):(l>=band.hi)}

/* The next hour in the next day when a few games would match, in the visitor's
   own clock. cell is an hour of the week in UTC, so +1 is simply the next hour. */
function nextGood(){
var best=null;
for(var k=1;k<=24;k++){
var c=(cell+k)%168,n=0;
G.forEach(function(g){var l=+g.l.charAt(c);if(l&&strict(l))n++});
/* Three is a decent spread; one is still worth saying while most of the week
   has no readings yet, so take the first of either. */
if(n>=3||(n>=1&&!best)){
var t=new Date(now.getTime()+k*3600000);
var hit={n:n,when:(k<=1?'in about an hour':'around '+fmt(t.getHours())+
(t.getDate()!==now.getDate()?' tomorrow':''))};
if(n>=3)return hit;
best=hit}}
return best}

function refresh(){
setBand();
Array.prototype.forEach.call(document.querySelectorAll('#ask button'),function(b){
b.setAttribute('aria-pressed',b.dataset.w===want)});

/* Order never changes: biggest player counts first, filtered or not. The grid is
   built in that order, so we only refresh the fade-in stagger. */
original.forEach(function(li,i){li.style.setProperty('--i',Math.min(i,14))});

var fitting=0;
original.forEach(function(li){if(fits(lv(li)))fitting++});
var loose=want&&!fitting;        /* nothing is quiet/busy right now: show them all */

var shown=0;
original.forEach(function(li){
var l=lv(li),ok=(!want||loose||fits(l))&&li.dataset.n.indexOf(term)>-1;
li.hidden=!ok;if(ok)shown++;
var old=li.querySelector('.rnow');if(old)old.remove();
if(want&&l&&ok){var s=document.createElement('span');s.className='rnow';
s.style.cssText='font-weight:700;color:var(--ink)';s.textContent=W[l]+' now';
li.querySelector('.tmeta').appendChild(s)}});

var word=want==='quiet'?'quiet':'busy';

/* Nothing matching is a real answer, not a broken page, so say so clearly and
   say when it changes. Games get busy at roughly the same times, so at 8pm
   nothing is quiet and at 5am nothing is busy.
   Both branches are gated on `want`: band.relaxed is worked out whether or not
   anybody has asked for busy or quiet, so without that gate the plain homepage
   announced "No game is properly busy right now" to somebody who had not asked
   about busy and was only looking at the list. */
var note=$('asknote');
if(note){
if(loose){
/* No game has a reading for this hour at all, which is a different thing from
   no game being quiet, and used to be told to the visitor as the same thing. */
var nx=nextGood();
note.innerHTML='<b>We have no player counts for this hour yet.</b> '+
(nx?('Try again <b>'+nx.when+'</b>. Meanwhile here is '):'Here is ')+
'every game we track, most popular first.';
note.hidden=false}
else if(want&&band.relaxed){
var nx2=nextGood();
note.innerHTML='<b>No game is properly '+word+' right now.</b> Nearly every game we track '+
'is '+(want==='quiet'?'busy':'quiet')+' at this hour, so these are the '+
(want==='quiet'?'quietest':'busiest')+' of them.'+
(nx2?(' For genuinely '+word+' games, try <b>'+nx2.when+'</b>.'):'');
note.hidden=false}
else note.hidden=true}

$('asktxt').textContent=!want?'Showing the most popular games first.':
(loose||band.relaxed)?'':
term?(shown+' of the '+fitting+' games that are '+word+' right now match your search.'):
(fitting+' game'+(fitting===1?' is':'s are')+' '+word+' right now, most popular first. '+
(want==='quiet'?'Good for claiming event items and avoiding queues.':
'Good for trading, full servers and events.'));
favs()}

Array.prototype.forEach.call(document.querySelectorAll('#ask button'),function(b){
b.onclick=function(){want=(want===b.dataset.w?'':b.dataset.w);refresh()}});

/* Search. Goes through refresh() so searching and filtering cannot fight over
   which games are hidden. */
var s=$('s');if(s)s.oninput=function(){term=s.value.trim().toLowerCase().replace(/['’]/g,'');refresh()};

/* Saved games, pinned to the top. Copies of the tiles, so they must not inherit
   being hidden by a filter. */
function favs(){var fg=$('favgrid');if(!fg)return;fg.innerHTML='';
getFavs().forEach(function(k){
var li=null;original.forEach(function(x){if(x.dataset.s===k)li=x});
if(!li)return;
var c=li.cloneNode(true);c.hidden=c.dataset.n.indexOf(term)<0;
c.style.setProperty('--i',Math.min(fg.children.length,14));fg.appendChild(c)});
var any=false;Array.prototype.forEach.call(fg.children,function(c){if(!c.hidden)any=true});
$('favs').hidden=!any}
PT.ready(favs);
refresh();"""

# The saved-games block at the top of the event calendar. Copies of the rows that
# are already on the page rather than a second list built from scratch, so the two
# can never disagree about when something starts.
#
# PT.ready runs this now AND again once /api/me has answered, which is what makes a
# signed-in person's games appear without a reload: their list arrives from the
# server a moment after the page does.
MYEVTS_JS = """<script>(function(){
var box=document.getElementById('myevts');if(!box)return;
var ul=box.querySelector('ul');
function draw(){
var favs=getFavs(),out=[];
Array.prototype.forEach.call(document.querySelectorAll('.evt li[data-s]'),function(li){
if(li.closest('#myevts'))return;
if(favs.indexOf(li.getAttribute('data-s'))>-1)out.push(li.cloneNode(true))});
ul.innerHTML='';
out.forEach(function(li){ul.appendChild(li)});
box.hidden=!out.length}
PT.ready(draw)})();</script>"""


# Your recent comparisons (2 Dec 2026). Kept in THIS browser only, under pt_cmp,
# exactly as saved games are kept in pt_favs: never sent anywhere, so the
# privacy promise does not move. It runs INLINE, straight after the slot it fills
# and before anything below it has been parsed, so the row is in place before the
# page is first drawn and nothing under it can jump (the reason /compare draws its
# controls in the HTML at all). It is drawn ONCE per page view: a comparison made
# now shows up next time, and only the remove button redraws the row, which is a
# shift the visitor asked for.
CMPREC_JS = """(function(){
var KEY='pt_cmp',MAX=6,DN=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
function ok(s){return typeof s==='string'&&/^[a-z0-9-]{1,80}$/.test(s)}
function load(){var l=[];try{l=JSON.parse(localStorage.getItem(KEY))||[]}catch(e){l=[]}
if(!Array.isArray(l))return[];
return l.filter(function(c){return c&&ok(c.a)&&ok(c.b)&&c.d>=0&&c.d<=6}).slice(0,MAX)}
function save(l){try{localStorage.setItem(KEY,JSON.stringify(l.slice(0,MAX)))}catch(e){}}
function same(c,a,b){return(c.a===a&&c.b===b)||(c.a===b&&c.b===a)}
function nm(s,n){return String(typeof n==='string'&&n?n:s).slice(0,60)}
function paint(){var box=document.getElementById('cmprec');if(!box)return;
var l=load();if(!l.length){box.innerHTML='';box.hidden=true;return}
var h='<h2 class="small">Your recent comparisons</h2><ul>';
l.forEach(function(c,i){var t=nm(c.a,c.an)+' vs '+nm(c.b,c.bn);
h+='<li><a href="/compare?a='+encodeURIComponent(c.a)+'&amp;b='+encodeURIComponent(c.b)+
'&amp;d='+c.d+'">'+ptEsc(t)+' <span class="mut">'+DN[c.d]+'</span></a>'+
'<button type="button" data-cmpx="'+i+'" aria-label="Remove '+ptEsc(t)+'">&times;</button></li>'});
box.innerHTML=h+'</ul><p class="mut small">Kept in this browser only.</p>';box.hidden=false}
document.addEventListener('click',function(e){var x=e.target&&e.target.closest&&e.target.closest('[data-cmpx]');
if(!x)return;var l=load();l.splice(parseInt(x.getAttribute('data-cmpx'),10),1);save(l);paint()});
/* Called by COMPARE_JS once a pair has stayed on screen; newest first, one entry
   per pair whichever way round it was put, so flipping the two does not fill the
   list with the same comparison twice. Does not redraw the row - see above. */
PT.cmpRemember=function(a,b,d,an,bn){if(!ok(a)||!ok(b)||a===b)return;
var l=load().filter(function(c){return!same(c,a,b)});
l.unshift({a:a,b:b,d:d,an:nm(a,an),bn:nm(b,bn)});save(l)};
paint()})();"""

COMPARE_JS = """var A=null,B=null,day=nowDay(),DATA=null;
/* A comparison is remembered (CMPREC_JS) once it has been on screen for four
   seconds, or when the page is left, so picking the first game and then the second
   does not record the half-made pair in between. The default pair a visitor
   arrives on is not something they chose, so nothing is kept until they change
   something - or arrived on a link that named both games. */
var touched=false,keepT=null,pend=null;
function keep(){clearTimeout(keepT);if(pend&&PT.cmpRemember)PT.cmpRemember.apply(null,pend);pend=null}
function queue(a,b){if(!touched)return;pend=[a.s,b.s,day,a.n,b.n];clearTimeout(keepT);keepT=setTimeout(keep,4000)}
function opts(sel,pick){DATA.games.forEach(function(g){var o=document.createElement('option');
o.value=g.s;o.textContent=g.n;sel.appendChild(o)});sel.value=pick}
function find(s){var r=null;DATA.games.forEach(function(g){if(g.s===s)r=g});return r}
function draw(){
var a=find($('ga').value),b=find($('gb').value);
if(!a||!b)return;
var La=toLocal(a.m),Lb=toLocal(b.m),Ba=bands(La),Bb=bands(Lb);
Array.prototype.forEach.call($('days').querySelectorAll('button'),function(x,i){
x.setAttribute('aria-pressed',i==day)});
/* One graph, two lines, drawn the way the game page draws a day (dayGraph). Each
   game is a share of its OWN busiest hour of the week, so 100% is that game at its
   fullest. Two games can differ a hundredfold in size, and on one player scale the
   smaller one would be a flat line along the bottom - this chart is about WHEN each
   is busy, and the real player counts are in the readout under it. The floor is the
   quieter of the two games' quietest hours, for the reason graphRange gives. */
var pa=[],pb=[];
for(var h=0;h<24;h++){var va=La[day][h],vb=Lb[day][h];
pa.push(va==null?null:va/Ba.max*100);pb.push(vb==null?null:vb/Bb.max*100)}
var R=graphRange({lo:Math.min(Ba.lo/Ba.max,Bb.lo/Bb.max)*100,max:100});R.c=100;
var more=[[pb,'alt']],lab=function(v){return Math.round(v)+'%'};
function line(g,v,p,hue){return '<span class="cmpk"><i style="background:var(--'+hue+')"></i>'+esc(g.n)+': '+
(v==null?'<span class="mut">no readings at this hour</span>':'about <b>'+v.toLocaleString()+'</b> players '+
'<span class="mut">('+Math.round(p)+'%<span class="cmpw"> of its busiest</span>)</span>')+'</span>'}
$('bars').innerHTML=dayGraph(pa,R,DAY[day]+': '+esc(a.n)+' and '+esc(b.n)+
' through the day, each as a share of its own busiest hour',
'acc',{more:more,lab:lab});
graphCursor($('bars').querySelector('.graph'),$('readout'),pa,R,{more:more,say:function(i){
return '<b>'+fmt(i)+'</b>'+line(a,La[day][i],pa[i],'acc')+line(b,Lb[day][i],pb[i],'alt')}});
/* Each game is measured against its own week, so a small game can still be "busy". */
var qa=0,qb=0,best=null;
for(var h=0;h<24;h++){var la=Ba.level(La[day][h]),lb=Bb.level(Lb[day][h]);
if(la&&lb){if(la<lb)qa++;else if(lb<la)qb++;
if(!best||la+lb<best[1])best=[h,la+lb]}}
var verdict=qa===qb?'They are about the same on '+DAY[day]+'.':
'<b>'+esc(qa>qb?a.n:b.n)+'</b> is the quieter one on '+DAY[day]+', for '+Math.max(qa,qb)+' of the 24 hours.';
/* The note under it is in the page already: see #verdict in build_site.py. */
$('vsay').innerHTML=verdict+(best?' Both are at their calmest around <b>'+fmt(best[0])+'</b>.':'');
/* The address follows what is on screen. The page already READ ?a= and ?b= on
   the way in but never wrote them, so the one thing anybody wants to do with a
   comparison - send it to somebody - produced a link back to the default pair.
   The day goes in too, because "which is quieter on Saturday" is the question
   the page opens with and a shared link should arrive on the right day.
   replaceState rather than pushState: changing a dropdown is not a new page,
   and loading the back button with every twitch of a select is how a tool
   becomes impossible to leave. */
try{history.replaceState(null,'','?a='+encodeURIComponent($('ga').value)+
'&b='+encodeURIComponent($('gb').value)+'&d='+day)}catch(e){}
queue(a,b);$('alab').textContent=a.n;$('blab').textContent=b.n;
$('nums').innerHTML='<div><span class="mut small">'+esc(a.n)+'</span><b>'+a.a.toLocaleString()+
'</b><span class="mut small">typical players</span></div><div><span class="mut small">'+esc(b.n)+
'</span><b>'+b.a.toLocaleString()+'</b><span class="mut small">typical players</span></div>'}
fetch('/data.json').then(function(r){return r.json()}).then(function(d){
DATA=d;if(DATA.games.length<2){$('vsay').innerHTML='<p class="none">We need at least two games with '+
'enough player counts before you can compare them.</p>';return}
var p=new URLSearchParams(location.search);
var pd=parseInt(p.get('d'),10);if(pd>=0&&pd<=6)day=pd;
/* A game named in the address may have left the site since the link was made (a
   saved comparison is the likeliest way to arrive with one), so an unknown name
   falls back to the default rather than leaving an empty dropdown. */
/* With nothing in the address the pair is the last game this visitor looked at
   (pt_recent, kept in this browser only) against the most played one, or the two
   most played. The list is alphabetical, so the old default - its first two rows -
   was two games almost nobody had heard of. */
var pref=ptPicks(DATA.games);
opts($('ga'),find(p.get('a'))?p.get('a'):pref[0]);opts($('gb'),find(p.get('b'))?p.get('b'):pref[1]);
if($('ga').value===$('gb').value)$('gb').selectedIndex=($('ga').selectedIndex+1)%DATA.games.length;
/* The day buttons are in the page already, so the row is there before the data is. */
Array.prototype.forEach.call($('days').querySelectorAll('button'),function(b,i){
b.onclick=function(){day=i;touched=true;draw()}});
$('ga').onchange=$('gb').onchange=function(){touched=true;draw()};
touched=!!(p.get('a')&&p.get('b'));draw();
window.addEventListener('pagehide',keep)})
.catch(function(){$('vsay').innerHTML='<p class="none">Could not load the game data. Please reload the page.</p>'});"""

PLAN_JS = """var DATA=null,mode='quiet',aim=null;
function find(s){var r=null;DATA.games.forEach(function(g){if(g.s===s)r=g});return r}
function draw(){
var g=find($('g').value);if(!g)return;
Array.prototype.forEach.call(document.querySelectorAll('#planbtns button'),function(b){
b.setAttribute('aria-pressed',b.dataset.m===mode)});
/* The bell is for whichever game is chosen, and it has to be told each time that
   changes. It is drawn by PUSH_JS, which may not have answered the server yet; it
   redraws itself when it does. */
var bp=document.querySelector('#planbell [data-bell]');
if(bp){bp.setAttribute('data-s',g.s);if(PT.bells)PT.bells()}
var L=toLocal(g.m),B=bands(L),p=nextBlock(L,mode);
if(!p){aim=null;
$('out').innerHTML='<p class="none">Not enough player counts for this game yet.</p>';return}
aim=new Date(p.t);aim.setMinutes(0,0,0);
var rows='';for(var i=0;i<12;i++){var t=new Date(new Date().getTime()+i*3600000);
var v=L[(t.getDay()+6)%7][t.getHours()],lv=B.level(v);
rows+='<tr><td><span class="key" style="background:var(--l'+(lv||1)+')"></span>'+
(i?fmt(t.getHours()):'now')+'</td><td>'+(lv?W[lv]:'no data')+'</td></tr>'}
$('out').innerHTML='<span class="mut small">'+(mode==='quiet'?'Quietest':'Busiest')+
' window for '+esc(g.n)+' starts in</span><span class="cd" id="cd">'+ticker(aim-new Date())+
'</span><p>That is '+DAY[(aim.getDay()+6)%7]+' at <b>'+
fmt(aim.getHours())+'</b> your time &ndash; usually <b>'+W[B.level(p.v)]+'</b> with about '+
p.v.toLocaleString()+' players, lasting about <b>'+p.len+' hour'+(p.len>1?'s':'')+'</b>.</p>'+
'<p><a class="btn" href="/game/'+esc(g.s)+'">See '+esc(g.n)+'\\u2019s whole week</a></p>'+
'<h3>The next 12 hours</h3><div class="wrap"><table class="tbl"><tr><th>Your time</th>'+
'<th>How busy</th></tr>'+rows+'</table></div>'}
/* Only rewrites the clock, so it can move every second without redoing the maths. */
function tick(){if(!aim)return;var el=$('cd');if(!el)return;
var ms=aim-new Date();
if(ms<=0){draw();return}
el.textContent=ticker(ms)}
fetch('/data.json').then(function(r){return r.json()}).then(function(d){
DATA=d;if(!DATA.games.length){$('load').innerHTML='<p class="none">No games have enough player counts yet.</p>';return}
DATA.games.forEach(function(g){var o=document.createElement('option');o.value=g.s;o.textContent=g.n;
$('g').appendChild(o)});
var p=new URLSearchParams(location.search);$('g').value=(p.get('g')&&find(p.get('g')))?p.get('g'):ptPicks(DATA.games)[0];
if(p.get('want')==='busy')mode='busy';
$('g').onchange=draw;
Array.prototype.forEach.call(document.querySelectorAll('#planbtns button'),function(b){
b.onclick=function(){mode=b.dataset.m;draw()}});
draw();
setInterval(tick,1000);setInterval(draw,300000)})
.catch(function(){$('load').innerHTML='<p class="none">Could not load the game data. Please reload the page.</p>'});"""
