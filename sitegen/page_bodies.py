# Part of build_site.py: The game page template, notifications, and the plain pages (install, about,
# privacy, terms).
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- page bodies

# The page about one game.
#
# Two kinds of content are mixed together here on purpose:
#   __LEAD__, __FACTS__, __BEST__, __QUIET__, __HOURS__, __HISTORY__, __FAQ__
#     are written by the builder, so the facts are in the HTML that Google downloads.
#   #now, #bars, #hm and the countdown are filled in by the browser, because only
#     the browser knows what timezone the visitor is in and what the time is now.
# The browser's version replaces the builder's where they overlap (#best, #quiet),
# which is why those two carry UTC times and say so: nothing is hidden, the same
# fact is simply shown on the reader's own clock once a script can run.
def span(block, n):
    """Gives a section's own <div class="card"> its width in the bento grid, in
    twelfths. The sections below build their own card, so this is the one place that
    card learns how wide it should be, and a section that decided it had nothing to
    say (an empty string) stays empty rather than becoming an empty box."""
    return block.replace('<div class="card', f'<div class="sp{n} card', 1) if block else ""


def anchor(block, sid):
    """Gives a section's own card an id, so the "On this page" row can link to it.

    Runs after span(), which is why it keys on the opening tag rather than on the
    class list. A section that decided it had nothing to say stays empty, and
    jump_html() then offers no link to it either."""
    return block.replace("<div ", f'<div id="{sid}" ', 1) if block else ""


def side_page(c, slug_folder, h1, intro, body, play, trail, extra_schema=None,
              noindex=False, modified="", tail="", have=None):
    """One of a game's sections, as a page of its own.

    Game updates has worked this way for a while and the other three now match it.
    The reason is search: a page about one thing, with that thing in its title, its
    heading and its address, is what somebody typing "blox fruits game passes" is
    looking for - and on the game page those sections were three cards a long way
    down a long page, competing with everything above them.

    The shell is shared so the four of them cannot drift into four slightly
    different-looking pages: the same heading panel, the same way back, the same
    wording for the link to the game itself.
    """
    name = c["name"]
    s_ = c["slug"]
    return page(
        h1[0], (f'<div class="ghead rise">{thumb(name, c["icon"], icon_alt(name), eager=True)}'
                f'<div><h1>{html.escape(h1[1])}</h1>'
                f'<p class="mut">{intro}</p>'
                f'<div class="actions">{play}<span data-bell="all"></span>'
                f'<button class="fav" id="fav" data-s="{s_}" aria-pressed="false">'
                f'&#9734; Save</button>{SHARE_BTN}</div>'
                f'{game_tabs(s_, have or {}, slug_folder)}</div></div>'
                + body
                + f'<p><a href="/game/{s_}">&larr; Back to {html.escape(name)}</a></p>'),
        h1[2], wide=True, banner=c["banner"], tail=tail,
        canon=f"/{slug_folder}/{s_}", image=c["banner"] or c["icon"] or "",
        trail=trail + [(f"{name} player count", f"/game/{s_}"), (h1[3], f"/{slug_folder}/{s_}")],
        schema=extra_schema, noindex=noindex, modified=modified)


# The order is the order they are offered in, and "Overview" is the game's own page.
SIDE_TABS = (("updates", "Updates"), ("events", "Events"),
             ("questions", "Questions"), ("passes", "Costs"))


def game_tabs(s_, have, current=""):
    """The row of tabs across a game's five pages, the one you are on underlined.

    It replaced a row of buttons that only existed on the game page itself, so the
    four side pages could be reached from it and not from each other - and getting
    back meant finding a small arrow link. Every one of the five now carries this
    same row, so any page is one tap from any other.

    `current` is the folder of the page being drawn, or "" for the game page.
    Only the sections that exist are offered, which is the rule jump_html() followed:
    a game whose creators have announced nothing must not be given a tab to a page
    saying so. One tab on its own is not a row of tabs, so nothing is drawn.
    """
    tabs = [("", "Overview")] + [(f, label) for f, label in SIDE_TABS if have.get(f)]
    if len(tabs) < 2:
        return ""
    out = []
    for folder, label in tabs:
        on = folder == current
        href = f"/game/{s_}" if not folder else f"/{folder}/{s_}"
        out.append(f'<a class="gtab{" on" if on else ""}" href="{href}"'
                   + (' aria-current="page"' if on else "")
                   + f">{label}</a>")
    return f'<nav class="gtabs" aria-label="This game">{"".join(out)}</nav>'


def jump_html(items):
    """The jump links that sit in the row of buttons under the game's heading.

    They look and behave like the Game updates and Save buttons beside them, which
    is the point: a visitor arriving from Google sees one row of places to go, not
    a row of buttons and a separate strip of links. Only the sections this page
    really has are listed - a game whose creators have announced no events would
    otherwise offer a link to an id that is not on the page. Plain anchors and no
    JavaScript, so they work before the page has finished loading, and Google can
    follow them to offer the same sections under our own search result."""
    return "".join(f'<a class="fav" href="#{i}">{ic} {html.escape(t)}</a>'
                   for i, ic, t in items)


# The order here is the order a visitor reads in, and the grid never reorders it.
# It is also the order Google reads, and Google indexes the phone layout, where every
# card is full width and simply follows the one before. So the HTML runs from what
# people search for most to least, going by Search Console (Nov 2026): the player
# count itself (right now, peak, lowest, visits, likes), when it is busiest, the
# hourly graph, "is it dead", then the day-by-day graph, and planning last. The
# hourly graph sits above the day-by-day one (19 Nov 2026, owner's call): somebody
# asking for a player count wants today, and the hourly graph opens on today and
# answers "how busy around now"; three weeks of daily points answer a later question.
# On a computer the numbers sit alone in the left column and the next three are
# stacked in a .lstack beside them; measured with real data the two columns come out
# within about 40px of each other, where pairing the numbers with "when is it busiest"
# left a 350px hole under the graphs.
GAME = """<div class="ghead rise">__ICON__<div><h1>__NAME__ player count and best times to play</h1>
<p class="mut">__LEAD__</p>__CAT__
<div class="actions">__PLAY__<span data-bell="all"></span>
<button class="fav" id="fav" data-s="__SLUG__" aria-pressed="false">&#9734; Save</button>
<button class="fav" type="button" data-share>Share</button>
</div>__GTABS__</div></div>
__ABOUT__
<div class="bento">
<div id="stats" class="sp5 card rise2"><h2>__NAME__ player count stats</h2>__FACTS__</div>
<div class="sp7 lstack">
<div id="answer" class="card ans rise2"><h2>When is __NAME__ busiest?</h2><p id="now"></p><p id="best">__BEST__</p>
<p id="quiet">__QUIET__</p>__SWING__</div>
<div id="byhour" class="card"><h2>__NAME__ player numbers by hour</h2><div class="days" id="days"></div>
<p id="dtxt" class="mut small"></p><div class="bars" id="bars"></div>
<div class="axis"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span></div>
<p class="readout" id="readout"></p></div>
<div id="dead" class="card rise3"><h2>Is __NAME__ dead?</h2>
__SPARK__<div class="verdict">
<span class="vbadge" style="background:__VCOL__">__VLABEL__</span><p style="margin:0;flex:1 1 240px">__VTEXT__</p></div>__DEADMORE__</div>
</div>
__HISTORY__
<div id="session" class="__SESSSPAN__ card rise3"><h2>Plan my session</h2>
<div class="planpick">
<div class="days" id="planbtns"><button data-m="quiet" aria-pressed="true">Quiet</button>
<button data-m="busy" aria-pressed="false">Busy</button></div></div>
<div id="cdw" hidden><span class="mut small" id="cdlab"></span><span class="cd" id="cd"></span></div>
<p id="plantxt"></p>
<span data-bell="plan"></span>
__NOTIFY__</div>
<div id="week" class="card"><h2>__NAME__ busiest hours, the whole week</h2><div class="wrap"><div class="hm" id="hm"></div></div>
<p class="readout chartout" id="hmout">Pick a box to see how many play then.</p>
<div class="legend">Quiet <i style="background:var(--l1)"></i><i style="background:var(--l2)"></i>
<i style="background:var(--l3)"></i><i style="background:var(--l4)"></i><i style="background:var(--l5)"></i> Busy</div>
<p class="mut small">The outlined square is right now.</p>
__HOURS__</div>
</div>
__SIMILAR__
<p><a href="/">&larr; All Roblox player counts</a> &middot; <a href="/plan?g=__SLUG__">Plan a session</a>
&middot; <a href="/busiest-hours">When is Roblox busiest?</a></p>
<script>window.PT_GAME=__GAMEINFO__;</script>
<script>__SHARED__</script><script>__JS__</script><script>__FAVJS__</script>
<script>__PUSHJS__</script>"""


# The notification controls. Written into every game page but hidden, because a
# built page is the same file for everyone and only the worker knows whether anybody
# is signed in - the same reason the account button in the header starts empty.
# ptNotify() in PUSH_JS fills it in and unhides it, and on most visits it stays
# hidden and the card looks exactly as it did before this feature existed.
NOTIFY_HTML = """<div class="notif" id="notif" hidden></div>"""


# The browser half of notifications. Only on game pages, since that is the only
# place there is a game to follow.
#
# Three things here are not obvious and all three were deliberate:
#  - It asks the worker what is possible (/api/push/state) rather than deciding for
#    itself, because whether notifications exist at all depends on secrets that only
#    the worker can see.
#  - Permission is requested from the click, never on load. A browser only grants it
#    in response to a real gesture, and a site that asks the moment you arrive is the
#    reason browsers now hide the prompt entirely.
#  - On an iPhone or iPad it explains Add to Home Screen instead of offering a button
#    that cannot work. Apple only allows notifications for an installed site, so the
#    button would fail silently and look broken.
PUSH_JS = """(function(){
var gameBox=document.getElementById('notif');
var pageBox=document.getElementById('notifpage');
/* Three kinds of page use this: a game page (#notif), the notifications page
   (#notifpage) and the updates page, which has neither and only a bell. Leaving the
   bells out of this test is what made the updates page draw an empty slot. */
if(!gameBox&&!pageBox&&!document.querySelector('[data-bell]'))return;
var slug=window.PT_GAME?PT_GAME.s:null;
var S=null,names=null,busy=false,note='',deviceReady=false,told=false;

function urlKey(text){
var pad=text.replace(/-/g,'+').replace(/_/g,'/');
pad=pad+'='.repeat((4-pad.length%4)%4);
var raw=atob(pad),out=new Uint8Array(raw.length);
for(var i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);return out}

function post(where,data){return fetch('/api/push/'+where,{method:'POST',
headers:{'content-type':'application/json'},body:JSON.stringify(data||{})})
.then(function(r){return r.json().then(function(j){
if(!r.ok)throw new Error(j&&j.error||'that did not work');return j})})}

var ios=ptIOS();
function usable(){return 'serviceWorker' in navigator&&'PushManager' in window
&&'Notification' in window&&!(ios&&!ptInstalled())}

function watchFor(s){for(var i=0;i<((S&&S.watching)||[]).length;i++)
if(S.watching[i].slug===s)return S.watching[i];return null}

/* Turning this device on. Safe to call again: an existing subscription is reused and
   the server upserts, so every switch does not have to know whether it is the first.
   Asked for only when a switch is actually pressed - a browser only grants permission
   in response to a real gesture, and a site that asks the moment you arrive is the
   reason browsers now bury the prompt. */
/* Said once, the first time somebody switches something on without having installed
   the site. On an iPhone it is not advice but the whole story - Apple allows no
   notifications at all to a site in a tab - and drawGame() stops before the switches
   there for that reason. Everywhere else it is a real improvement rather than a
   requirement, so it is a note beside the switch and not a wall in front of it. */
function installNote(){
if(ptInstalled())return '';
return 'Notifications work best with ' + PTSITE + ' installed on your device. ';
}

/* Apple is the one platform where a browser tab cannot do this at all, so it is the
   one platform that gets a wall. Everywhere else web push works in a tab and the
   note above is advice rather than a requirement. */
function needInstall(){return ios&&!ptInstalled()}

/* Built once and kept, because draw() replaces the bells on every change and a popup
   living inside that markup would be torn down while it was open. Appended to the
   body so it is not inside anything with backdrop-filter. */
var pop=null,popFrom=null;
function buildPop(){
if(pop)return pop;
pop=document.createElement('div');
pop.className='ipop';pop.hidden=true;
pop.setAttribute('role','dialog');pop.setAttribute('aria-modal','true');
pop.setAttribute('aria-labelledby','ipoph');
pop.innerHTML='<div class="ibox"><button class="ix" type="button" data-ipx '
+'aria-label="Close">&times;</button>'
+'<h2 id="ipoph">Add '+ptEsc(PTSITE)+' to your home screen</h2>'
+'<p class="mut small">On an iPhone or iPad, Apple only allows notifications once a '
+'site has been added to the home screen. It takes about ten seconds, and it is '
+'free.</p>'
+'<ol><li>Press the Share button in Safari.</li>'
+'<li>Choose <b>Add to Home Screen</b>.</li>'
+'<li>Press <b>Add</b>.</li>'
+'<li>Open '+ptEsc(PTSITE)+' from your home screen, then turn the bell on there.</li></ol>'
+'<a class="fav" href="/install">See it with pictures</a>'
+'<details class="already"><summary>I have already added it</summary>'
+'<p>Then open '+ptEsc(PTSITE)+' from your home screen rather than in this browser '
+'tab, and turn the bell on there. Apple does not allow a browser tab to send '
+'notifications even once the site has been added.</p></details></div>';
document.body.appendChild(pop);
/* Tapping the dark area outside the box closes it, the same as the X. */
pop.addEventListener('click',function(e){
if(e.target===pop||(e.target.closest&&e.target.closest('[data-ipx]')))closePop()});
return pop}

function openPop(from){
var el=buildPop();popFrom=from||null;
el.hidden=false;document.documentElement.style.overflow='hidden';
var x=el.querySelector('[data-ipx]');if(x)x.focus()}

function closePop(){
if(!pop||pop.hidden)return;
pop.hidden=true;document.documentElement.style.overflow='';
/* Back to the bell they pressed, so a keyboard or a screen reader is not dropped at
   the top of the page. */
if(popFrom&&popFrom.focus)try{popFrom.focus()}catch(e){}
popFrom=null}

document.addEventListener('keydown',function(e){
if(e.key==='Escape'&&pop&&!pop.hidden)closePop()});

function ensureDevice(){
if(deviceReady)return Promise.resolve();
return Promise.resolve().then(function(){
if(Notification.permission==='granted')return 'granted';
return Notification.requestPermission()})
.then(function(answer){
if(answer!=='granted')throw new Error('Your browser did not allow notifications.');
return navigator.serviceWorker.register('/sw.js')})
.then(function(){return navigator.serviceWorker.ready})
.then(function(reg){return reg.pushManager.getSubscription().then(function(have){
return have||reg.pushManager.subscribe({userVisibleOnly:true,
applicationServerKey:urlKey(S.key)})})})
.then(function(sub){var j=sub.toJSON();
return post('subscribe',{endpoint:j.endpoint,keys:j.keys,
tz:-new Date().getTimezoneOffset()/60})})
.then(function(){deviceReady=true})}

/* One switch, for one game. The other two are sent back as they are, because
   /api/push/watch replaces the whole row. All three off deletes it. */
function flip(forSlug,key,on){
var w=watchFor(forSlug)||{};
var next={quiet:!!w.quiet,busy:!!w.busy,events:!!w.events,updates:!!w.updates};
next[key]=on;
busy=true;note='';draw();
ensureDevice()
.then(function(){return post('watch',{slug:forSlug,quiet:next.quiet,
busy:next.busy,events:next.events,updates:next.updates,lead:15})})
.then(function(){busy=false;
/* Said once per page, on the first switch anybody turns on, and only when the site
   is not installed. It is a note, not a notification: nothing is sent. */
if(on&&!told&&!ptInstalled()){told=true;
note=installNote()+'Open the install page for the steps.'}
return refresh()})
/* Pressing a switch sends NOTHING. It used to fire a sample notification off the
   first switch anybody turned on, so they could see what one looked like; the guard
   for "first" was a flag on S, and refresh() on the line above replaces S with a
   fresh answer from the server that has no such flag, so it was never true and every
   single switch sent one. The owner wanted none of them anyway: a notification should
   arrive at the hour or the event it is about, and nothing else should ever push one.
   Seeing what one looks like is what the "Send me a test" button on /notifications
   is for, pressed on purpose. */
.catch(function(err){busy=false;
note=(err&&err.message)||'That did not work.';refresh()})}

function refresh(){return fetch('/api/push/state').then(function(r){return r.json()})
.then(function(d){S=d;draw()}).catch(function(){if(gameBox)gameBox.hidden=true})}

/* A bell for one section. The same object everywhere: the glyph, a short label and
   aria-pressed carrying the state, so the styling and a screen reader cannot
   disagree about whether it is on. */
/* Every bell label, in one place. It was written out in three (the signed-out
   bell, the real one and the one on an uninstalled Apple device) and they had
   already started to drift. "before" for the three that aim at a moment still to
   come; "about" for updates, which is the odd one - Roblox only tells us a game
   changed after it has changed, so a notification about an update can never arrive
   before it, and saying otherwise would be a promise broken every single time. */
function bellLabel(kind,on){
if(kind==='all')return on?'Notifications on':'Notify me';
if(kind==='events')return 'Remind me before events';
if(kind==='updates')return 'Remind me about updates';
return kind==='busy'?'Remind me before busy':'Remind me before quiet';
}

function signBell(el,kind){
return '<a class="bellb" href="'+ptLogin()+'" title="Sign in with Roblox to get '
+'notifications (13+)">'+PTBELL+'<span>'+bellWords(el,kind,false)+'</span></a>'}
/* The bell at the top of a game page goes to the settings rather than toggling
   everything at once. It used to be a master switch - on turned the quiet one on,
   off turned all four off - which is a blunt thing to put at the top of a page when
   the four switches it stands for are one tap away. It carries the game it came
   from, because /notifications otherwise lists only games already followed or saved
   and arriving at a page that does not mention the game you just left reads as a
   broken link. */
function masterLink(on,forSlug){
return '<a class="bellb" href="/notifications?game='+encodeURIComponent(forSlug||'')+'">'
+PTBELL+'<span>'+bellLabel('all',on)+'</span></a>'}

function bellBtn(kind,label,on,forSlug){
return '<button class="bellb" type="button" data-bk="'+kind+'" '
+'data-s="'+ptEsc(forSlug||'')+'" '
+'aria-pressed="'+(on?'true':'false')+'"'+(busy?' disabled':'')+'>'
+PTBELL+'<span>'+label+'</span></button>'}

/* Which game a bell belongs to. Nearly always the page's own - but the event
   calendar lists every game and Plan my session lets somebody pick one, so a bell
   may carry its own, and those two pages have no game of their own at all. */
function bellSlug(el){return el.getAttribute('data-s')||slug}
/* A bell inside a list has no room for "Remind me before events", and the row it
   sits in has already said which game and which event it is about. */
function bellWords(el,kind,on){
if(el.hasAttribute('data-short'))return on?'Reminder on':'Remind me';
return bellLabel(kind,on)}

/* Which quiet-or-busy window the countdown in this card is showing. The bell beside
   it means "tell me before THIS window", so it follows that choice rather than
   keeping a third one of its own. */
function planKind(){
var b=document.querySelector('#planbtns button[aria-pressed=true]');
return (b&&b.dataset.m==='busy')?'busy':'quiet'}

function tog(forSlug,key,label,on){
return '<button class="tog" type="button" data-s="'+ptEsc(forSlug)+'" data-k="'+key+'" '
+'aria-pressed="'+(on?'true':'false')+'"'+(busy?' disabled':'')+'>'+label+'</button>'}

/* The four kinds, in the order they are worth having: the two about the crowd,
   then the two about the creators. KINDS is the only list of them - the game page,
   the notifications page and the per-section bells all read it, so a fifth would be
   added here once. */
var KINDS=[['quiet','Quiet'],['busy','Busy'],['events','Events'],['updates','Updates']];
function switches(forSlug,only){
var w=watchFor(forSlug)||{};
var want=only||KINDS.map(function(k){return k[0]});
if(!w.slug)w={};
return '<div class="togs">'+KINDS.filter(function(k){return want.indexOf(k[0])>-1})
.map(function(k){return tog(forSlug,k[0],k[1],w[k[0]])}).join('')+'</div>'}

/* Said once, in one place, so the three buttons cannot drift apart. */
var PHONETIP='<p class="phonetip">If the Roblox app opens instead of the sign-in '
+'page, open roblox.com in your browser and sign in there first, then come back '
+'and tap this again.</p>';
var SIGNIN='<a class="fav" href="'+ptLogin()+'">Sign in with Roblox</a>'+PHONETIP;
var INSTALL='<a class="fav" href="/install">How to add it</a>';
/* We cannot tell whether somebody has added the site: ptInstalled() reads
   display-mode standalone, which is only true INSIDE the added app, so in a tab it
   says no either way. So this does not unlock anything - Apple still will not allow
   push from a tab - it says where the switch they want actually is. */
var ALREADY='<details class="already"><summary>I have already added it</summary>'
+'<p>Then open '+ptEsc(PTSITE)+' from your home screen rather than in this browser '
+'tab, and turn the bell on there. Apple does not allow a browser tab to send '
+'notifications even once the site has been added.</p></details>';

/* ----------------------------------------------------------- the game page */
/* The bells, one per section, each filled only when it can do something. A section
   whose bell cannot work shows nothing at all rather than a button that does not:
   the one explanation lives in the Plan my session card, which every game page has. */
function drawBells(){
var ok=S&&S.available&&S.signedIn&&usable();
/* Signed out, the bells are still drawn, as links to sign in: a feature nobody can
   see is a feature nobody asks for. Nothing is stored and nothing is asked of the
   browser until they have signed in - the bell is only an address. */
var out=S&&S.available&&!S.signedIn;
Array.prototype.forEach.call(document.querySelectorAll('[data-bell]'),function(el){
var s2=bellSlug(el);
/* Plan my session before a game has been picked, and nothing else. */
if(!s2){el.innerHTML='';return}
/* "plan" means the bell beside a countdown: it follows that card's own Quiet or
   Busy chooser rather than keeping a third opinion of its own. */
var kind=el.dataset.bell;
if(kind==='plan')kind=planKind();
if(out){el.innerHTML=signBell(el,kind);return}
/* On an iPhone or iPad in a tab the bells used to be left EMPTY, which reads as the
   site being broken rather than as one step away from working. They are drawn as
   normal now and the click handler opens the install popup instead of switching
   anything on, because on Apple nothing can be switched on until the site is on the
   home screen. */
if(!ok&&needInstall()&&S&&S.signedIn){
if(kind==='all')el.innerHTML=masterLink(false,s2);
else el.innerHTML=bellBtn(kind,bellWords(el,kind,false),false,s2);
return}
if(!ok){el.innerHTML='';return}
var w=watchFor(s2)||{};
if(kind==='all'){
var any=!!(w.quiet||w.busy||w.events||w.updates);
el.innerHTML=masterLink(any,s2)}
else el.innerHTML=bellBtn(kind,bellWords(el,kind,w[kind]),w[kind],s2)})}

function drawGame(){
drawBells();
if(!gameBox)return;
if(!S||!S.available||!slug){gameBox.hidden=true;return}
var html;
if(!S.signedIn){
html='<p class="mut small">The bell above needs a Roblox sign-in. 13+.</p>'}
else if(!usable()){
html='<p class="mut small">'+(ios
?'Add '+ptEsc(PTSITE)+' to your home screen first.'
:'This browser cannot do notifications.')+'</p>'+(ios?INSTALL+ALREADY:'')}
else{
html=(note?'<p class="mut small">'+ptEsc(note)
+' <a href="/install">How to add it</a></p>':'')
+'<p class="mut small"><a href="/notifications">All four kinds</a></p>'}
gameBox.innerHTML=html;gameBox.hidden=false}

/* ------------------------------------------------- the notifications page */
function row(w){
var g=(names&&names[w.slug])||{n:w.slug,i:''};
return '<li class="nrow"><a href="/game/'+ptEsc(w.slug)+'">'
+(g.i?'<img src="'+ptEsc(g.i)+'" alt="" width="34" height="34">':'')
+'<span>'+ptEsc(g.n)+(w.saved?'<i class="svd">saved</i>':'')+'</span></a>'
+switches(w.slug)+'</li>'}

/* Every game worth a row: the ones being notified about, then any saved game that
   is not already there, with all four switches off. Saved games earn their place
   because saving one is already somebody saying they care about it - having to go
   and find it again to turn a notification on was a step with no purpose. */
/* Which game the bell that sent us here belonged to. */
function cameFor(){
try{var m=/[?&]game=([^&]+)/.exec(location.search);
return m?decodeURIComponent(m[1]):null}catch(e){return null}}

function listed(){
var out=(S.watching||[]).slice();
var have={};out.forEach(function(w){have[w.slug]=true});
(PT.favs||[]).forEach(function(f){
if(!have[f]){have[f]=true;
out.push({slug:f,quiet:0,busy:0,events:0,updates:0,saved:true})}});
/* The game whose bell was pressed goes to the top, and gets a row even if nothing
   is on for it and it has never been saved. */
var want=cameFor();
if(want){
var at=-1;
for(var i=0;i<out.length;i++)if(out[i].slug===want){at=i;break}
if(at>-1)out.unshift(out.splice(at,1)[0]);
else out.unshift({slug:want,quiet:0,busy:0,events:0,updates:0})}
return out}

function drawPage(){
if(!pageBox)return;
if(!S){pageBox.innerHTML='<p class="mut">Loading&hellip;</p>';return}
if(!S.available){
pageBox.innerHTML='<p class="mut">Notifications are not switched on for this site yet.</p>';return}
if(!S.signedIn){
pageBox.innerHTML='<p>Notifications need you to be signed in with Roblox, because we '
+'have to remember your device to send one. Roblox does not let under-13s sign in to '
+'other sites, so this part of '+ptEsc(PTSITE)+' is 13 and over.</p>'+SIGNIN;return}
var head='';
if(!usable()){
head='<div class="card"><h2>This device cannot receive them</h2><p class="mut small">'
+(ios?'On an iPhone or iPad, notifications only work once '+ptEsc(PTSITE)
+' has been added to your home screen.':'This browser does not support notifications.')
+'</p>'+(ios?INSTALL+ALREADY:'')+'</div>'}
else if(Notification.permission==='denied'){
head='<div class="card"><h2>Your browser is blocking them</h2><p class="mut small">'
+'Allow notifications for this site in your browser settings, next to the address '
+'bar, then come back.</p></div>'}
var list=listed();
pageBox.innerHTML=head
+(note?'<p class="saidit">'+ptEsc(note)+'</p>':'')
+(list.length
?'<ul class="nlist">'+list.map(row).join('')+'</ul>'
:'<p class="mut">Nothing here yet. Save a game, or turn a notification on from a '
+'game page, and it will appear here.</p>')
+(list.length?'<p class="mut small">Up to '+(S.maxGames||20)+' games can be switched '
+'on. <button class="fav" id="notiftest" type="button">Send me a test</button></p>':'')}

function draw(){drawGame();drawPage()}

/* Delegated from the document: draw() replaces this markup on every change, so a
   handler put on a switch itself would be thrown away with it. e.target.closest is
   guarded because on iOS a tap that has bubbled this far can arrive at a text node. */
document.addEventListener('click',function(e){
if(!e.target.closest||busy)return;
/* Before anything else: on an uninstalled Apple device a bell, a switch or the test
   button cannot do what it says, so pressing one explains how to make it work rather
   than failing. This covers the notifications page too, where the switches were drawn
   and clickable and simply threw an error. */
if(needInstall()){
var nd=e.target.closest('.tog')||e.target.closest('button.bellb')
||e.target.closest('#notiftest');
if(nd){e.preventDefault();openPop(nd);return}}
var t=e.target.closest('.tog');
if(t){flip(t.dataset.s,t.dataset.k,t.getAttribute('aria-pressed')!=='true');return}
var bb=e.target.closest('button.bellb');
/* The bell says which game it is for: on the calendar and on the planner that is
   not the page's own game, because those pages have none. */
if(bb){flip(bb.dataset.s||slug,bb.dataset.bk,
bb.getAttribute('aria-pressed')!=='true');return}
/* Changing the countdown between quiet and busy changes what the bell beside it is
   offering, so it has to be redrawn. */
if(e.target.closest('#planbtns')){setTimeout(drawBells,0);return}
if(e.target.closest('#notiftest')){
busy=true;note='Sending&hellip;';draw();
post('test',{}).then(function(){busy=false;
note='Sent. If nothing appears, your computer is hiding it rather than this site '
+'failing: check your notification centre and your system settings.';draw()})
.catch(function(err){busy=false;note=(err&&err.message)||'That did not work.';draw()})}});

/* The names and pictures for the list, from the file search already uses. */
if(pageBox){fetch('/games.json').then(function(r){return r.json()}).then(function(all){
names={};(all.g||all).forEach(function(g){names[g.s]=g});draw()}).catch(function(){})}

/* The planner changes which game its bell is for every time the dropdown moves, so
   it needs a way to ask for a redraw. Nothing else uses it. */
PT.bells=drawBells;
PT.ready(function(){refresh()});
})();"""


def notifications_body():
    """Everything somebody is being told about, in one place.

    A page rather than a menu hanging off the bell: three switches per game and a
    device to turn on is more than a dropdown in the corner of a phone can hold
    without quietly becoming its own little application. The list itself is drawn by
    PUSH_JS, because it is different for every person and a built page is the same
    file for everyone.
    """
    site = html.escape(SITE)
    return f"""<div class="doc"><h1>Your notifications</h1>
<p class="mut">Each switch takes effect as you press it.</p>
<div id="notifpage"><p class="mut">Loading&hellip;</p></div>
<h2>What the four mean</h2>
<ul>
<li><b>Quiet</b> &mdash; shortly before that game is usually at its emptiest, which is
when queues are short and servers are calm.</li>
<li><b>Busy</b> &mdash; shortly before it is usually at its fullest, which is when
trading and events are easiest to find.</li>
<li><b>Events</b> &mdash; shortly before something the creators have put on the game's
Roblox calendar starts.</li>
<li><b>Updates</b> &mdash; when the creators change the game. This one is the other way
round: the update has already happened by the time Roblox tells anyone. So it can turn up
a few hours late, and the message says how long ago.</li>
</ul>
<p>You get about fifteen minutes' warning, and at most one of each per game per day.
Turning all four off for a game stops it completely.</p>
<h2>What we keep</h2>
<p>Four things, and nothing else:</p>
<ul><li>The address your browser gives us for each device you turn on.</li>
<li>Two keys that lock each message, so only your device can open it.</li>
<li>How many hours ahead of UTC you are.</li>
<li>Which games you picked.</li></ul>
<p><b>Delete my data</b> on the <a href="/privacy">Privacy Policy</a> removes all of it,
and so does turning every switch off.</p>
<p class="mut small">You have to be signed in with Roblox to use this, so everyone who
can is 13 or over &mdash; that is Roblox's own rule. We ask because sending a
notification means remembering your device.</p></div>"""


def install_body():
    """How to add the site to a phone or computer.

    A page rather than a line of help in a menu, because the steps differ on every
    platform and Apple's are the ones people cannot guess: there is no API that lets
    a website install itself on an iPhone, so the only thing that can be offered
    there is clear instructions. Browsers that CAN do it get a real button at the
    top, drawn by CHROME_JS only when the browser has actually offered.
    """
    site = html.escape(SITE)
    return f"""<div class="doc"><h1>Get {site} as an app</h1>
<p>{site} can sit on your home screen with its own icon and open like an app, with no
browser bar around it. It is the same website &mdash; there is nothing to download from
an app store, and it takes no space worth worrying about.</p>
<button class="remind" data-install type="button" hidden>&#128229; Install it now</button>
<p class="mut small" data-install hidden>One tap. Your browser will ask you to confirm.</p>
<h2>Why install?</h2>
<ul><li>It opens from your home screen instead of you having to find the address.</li>
<li>It fills the whole screen, so there is more room for the charts.</li>
<li><b>On an iPhone or iPad it is the only way notifications can work.</b> Apple only
allows a website to send notifications once it has been added to the home screen.</li></ul>
<p class="mut small">Three ways to do it, one per kind of device. Open the one you
are on &mdash; we open it for you where we can tell.</p>
<details class="howto" data-dev="ios"><summary><h2>On an iPhone or iPad</h2></summary>
<div class="howto-in">
<p>This has to be done in <b>Safari</b>. Other browsers on an iPhone cannot add it.
Each picture below shows what to tap, with a red arrow on it.</p>
<ol class="shots">
<li><p>Open <b>{site}</b> in Safari and tap the <b>three lines</b> at the left-hand end
of the address bar, at the bottom of the screen.</p>
<img src="/img/install/step1.webp" width="520" height="1049" loading="lazy"
alt="A game page in Safari, with a red arrow pointing at the three-lines button at the left of the address bar."></li>
<li><p>Tap <b>Share</b>.</p>
<img src="/img/install/step2.webp" width="520" height="1127" loading="lazy"
alt="The Safari menu open, with a red arrow pointing at Share."></li>
<li><p>Scroll down the list and tap <b>Add to Home Screen</b>.</p>
<img src="/img/install/step3.webp" width="520" height="1127" loading="lazy"
alt="The share sheet, with a red arrow pointing at Add to Home Screen."></li>
<li><p>Tap <b>Add</b> in the top right. Leave <b>Open as Web App</b> switched on
&mdash; that is the part that makes notifications work.</p>
<img src="/img/install/step4.webp" width="520" height="421" loading="lazy"
alt="The Add to Home Screen box, with a red arrow pointing at the Add button in the top right."></li>
</ol>
<p>The icon appears on your home screen. Open {site} from there from now on, and the
notification button on any game page will work.</p>
</div></details>
<details class="howto" data-dev="android"><summary><h2>On an Android phone</h2></summary>
<div class="howto-in">
<ol><li>Open <b>{site}</b> in Chrome.</li>
<li>Tap the <b>menu</b> button &mdash; three lines or three dots, depending on your browser.</li>
<li>Tap <b>Add to Home screen</b>, or <b>Install app</b> if that is what it says.</li>
<li>Confirm.</li></ol>
</div></details>
<details class="howto" data-dev="desktop"><summary><h2>On a computer</h2></summary>
<div class="howto-in">
<h3>Adding it</h3>
<ol class="shots wide">
<li><p>Open <b>{site}</b> in your browser.</p></li>
<li><p>Click the small <b>install</b> icon at the right-hand end of the address bar
&mdash; a little screen with an arrow in it.</p>
<img src="/img/install/pc4.webp" width="520" height="176" loading="lazy"
alt="The right-hand end of a browser address bar, with a red arrow pointing at the install icon, a small screen with an arrow in it."></li>
<li><p>Choose <b>Next</b>, then <b>Install</b>.</p></li>
</ol>
<p class="mut small">That icon only appears in Chrome and Edge. Firefox on a computer
cannot add a website this way, but notifications still work in it.</p>
<h3>Turning notifications on</h3>
<p>On a computer you do not have to add {site} first &mdash; notifications work in an
ordinary browser tab. The first time you press a bell, your browser asks.</p>
<ol class="shots wide">
<li><p>Press <b>Allow</b> when the box appears.</p>
<img src="/img/install/pc1.webp" width="520" height="269" loading="lazy"
alt="A browser asking whether {site} may show notifications, with a red arrow pointing at the Allow button."></li>
<li><p>Missed it, or pressed Block by mistake? Click the <b>small icon just to the
left of the address</b>.</p>
<img src="/img/install/pc2.webp" width="520" height="158" loading="lazy"
alt="A browser address bar, with a red arrow pointing at the site settings icon to the left of the address."></li>
<li><p>Turn <b>Notifications</b> on. If it offers <b>Reset permission</b> instead,
click that, reload the page and press the bell again.</p>
<img src="/img/install/pc3.webp" width="520" height="548" loading="lazy"
alt="The site settings panel, with a red arrow pointing at the Notifications switch."></li>
</ol>
<h3>If they still do not appear</h3>
<p>Windows has a switch of its own on top of the browser's, and that is usually the
one in the way.</p>
<ol><li>Open <b>Settings</b>, then <b>System</b>, then <b>Notifications</b>.</li>
<li>Turn <b>Notifications</b> on.</li>
<li>Check that <b>Do not disturb</b> is <b>off</b>.</li>
<li>Scroll down to the list of apps underneath and turn on the one for your browser
&mdash; <b>Google Chrome</b>, <b>Microsoft Edge</b>, <b>Firefox</b>, whichever you
opened {site} in.</li></ol>
<p class="mut small">On a Mac the same two switches are in <b>System Settings</b>,
then <b>Notifications</b>.</p>
</div></details>
<h2>Getting rid of it</h2>
<p>Hold the icon and remove it, the same as any other app. Nothing is left behind on
your device, and nothing about you is kept here &mdash; see our
<a href="/privacy">Privacy Policy</a>.</p></div>"""


def about_body():
    return f"""<div class="doc"><h1>About {html.escape(SITE)}</h1>
<p>{html.escape(SITE)} shows when popular Roblox games are busiest and quietest, hour by hour, so you can pick a good time to play.</p>
<h2>How it works</h2>
<p>About three times an hour, we check how many people are playing each game, using the player counts Roblox shows publicly.
Over days and weeks, those counts add up to a picture of each game's week: which hours are packed and which are quiet.
Times are shown in your own timezone.</p>
<h2>Why use it?</h2>
<ul><li><b>Quiet hours</b> are good for shorter queues, less lag, claiming event items, and learning a game without a crowd.</li>
<li><b>Busy hours</b> are good for full servers, trading, and events.</li></ul>
<h2>Notifications</h2>
<p>If you sign in with Roblox, any game page can send you a notification shortly before that game usually
gets quiet or busy, and before its events start. It is off until you turn it on, your browser asks your
permission first, and you can turn it off again on the same page at any time. On an iPhone or iPad you
have to add {html.escape(SITE)} to your home screen first &mdash; <a href="/install">here is how</a> &mdash;
because Apple only allows notifications for a site that has been added.</p>
<p>You have to be signed in with Roblox. To send a notification we have to remember your device, and we
will not remember anything at all about somebody who has not signed in. Roblox does not let under-13s sign
in to other sites, so everyone who can turn this on is 13 or over.</p>
<h2>Which games are on here</h2>
<p>We only list games that Roblox itself labels <b>Minimal</b> or <b>Mild</b> for content, and we read that
label back from Roblox before adding a game rather than guessing from its name. That is why some of the
biggest games on Roblox are not here. We leave them out on purpose. It is a rule about the label, though,
not a promise about the game &mdash; see &ldquo;What it does not tell you&rdquo; below.</p>
<h2>Where the extra details come from</h2>
<ul><li><b>Event calendars and updates</b> come from the events the game's own creators post on Roblox.</li>
<li><b>Descriptions, pictures and game passes</b> are the public ones Roblox shows on each game's page.</li>
<li><b>"Days the player count jumped"</b> is ours: any day at least {SPIKE:g} times busier than the week
before. That usually means an update, a holiday event, or a popular video about the game.</li></ul>
<h2>Our guesses, and what we really saw</h2>
<p>These are two different things, and we try never to mix them up. A <b>typical</b> or <b>average</b> player
count is a guess: we add up the readings we took in that hour and divide. A <b>highest seen</b> number is not a
guess &mdash; it is one real reading we took. A guess made from only a few readings can be a long way out, so
every game page tells you how many readings it used and how long we have been watching.</p>
<h2>Game names</h2>
<p>Creators rename their games for every holiday and update, so the same game might be called
&ldquo;Grand Piece Online&rdquo; one week and &ldquo;[&#127875;HALLOWEEN PT 3] Grand Piece Online&rdquo; the next.
We use the game's core name for headings and web addresses so links keep working, and each game page says what
Roblox is calling it today.</p>
<h2>What it does not tell you</h2>
<p>Player counts show when people play. They do not say whether a game is good, fair, or safe for children,
and neither does Roblox's content label on its own. Parents should still check a game themselves and use
Roblox's parental controls.</p>
<h2>A few last things</h2>
<p>{html.escape(SITE)} is an independent fan project. It is not affiliated with, endorsed by, or sponsored by Roblox Corporation.
Game names belong to their creators. Numbers are averages and can be off, especially for games we started tracking recently.</p>
<p>We never ask for your Roblox password. You can sign in with Roblox if you want your saved games on more than
one device, but everything works without it. See our <a href="/privacy">Privacy Policy</a>.</p></div>"""


def contact_body():
    """/contact (4 Dec 2026, owner's call): the address used to sit at the foot of
    every page and under a Contact heading on About. Both went, and this page is
    linked from the footer instead. The Privacy Policy keeps its own Contact
    heading, because a privacy policy that cannot be replied to is not much of one."""
    e = html.escape(CONTACT)
    mail = f'<a href="mailto:{e}">{e}</a>'
    return f"""<div class="doc"><h1>Contact us</h1>
<p>Questions, problems or ideas? Email us at <b>{mail}</b>. A real person reads every message.</p>
<h2>Good things to write to us about</h2>
<ul><li><b>A number looks wrong.</b> Tell us which game and what you saw.</li>
<li><b>A game is missing.</b> Send us its name or its Roblox link.</li>
<li><b>Something on the site is broken.</b> Say which page, and what phone or computer you were using.</li>
<li><b>Working together.</b> If you run a site, a Discord server or a YouTube channel about Roblox games, we are happy to talk.</li>
<li><b>Your data.</b> Questions about privacy, or about deleting your saved games. Our <a href="/privacy">Privacy Policy</a> explains what we keep.</li></ul>
<h2>What we cannot help with</h2>
<p>We are not Roblox. We cannot help with Roblox accounts, Robux, bans or lost items.
For those, go to <a href="https://www.roblox.com/support" rel="noopener">Roblox Support</a>.</p>
<p><b>Never send us your password.</b> We will never ask for it.
Please do not put private details like your home address or phone number in an email.
If you are under 13, ask a parent or guardian to email us for you.</p></div>"""


def privacy_body():
    if ADS:
        # Worded to be true from the moment the loader script goes live, which is
        # before any ad actually appears: Google's advertising code is running on
        # the page during the review, so saying "we show ads" would be wrong and
        # saying nothing would be worse. Do not reword this to "shows ads".
        ads = """<h2>Ads</h2>
<p>We use Google AdSense to show ads, which is how we pay for running the site. Google's advertising code runs on
every page, and Google and its partners may use cookies or similar technology to show ads and to measure them.
You can learn how Google uses this information at
<a href="https://policies.google.com/technologies/partner-sites">policies.google.com/technologies/partner-sites</a>
and turn off personalized ads at <a href="https://adssettings.google.com">adssettings.google.com</a>.
We do not control these cookies, and we never pass Google any personal information about you.</p>
<p>Google may use what it knows about you to pick which ads you see, including from your visits to other
websites. The second link above is where you turn that off for yourself, and it takes about a minute. We never
hand Google anything about you, because we do not collect anything to hand over.</p>"""
    else:
        ads = """<h2>Ads</h2>
<p>This site does not show ads right now. If we add ads later (for example from Google AdSense), we will update this
page first to explain what the ad provider collects and how to turn off personalized ads.</p>"""
    return f"""<div class="doc"><h1>Privacy Policy</h1>
<p class="mut">Last updated: {POLICY_DATE}</p>
<p>The short version: you can use all of {html.escape(SITE)} without telling us anything about yourself.
Signing in is optional and only saves which games you picked. We use Google Analytics to count visits, and you can turn it off at any time with <b>Cookie settings</b> at the bottom of every page.</p>
<h2>What we never collect</h2>
<ul><li>We never ask for your Roblox password. Signing in happens on Roblox's own website, and we never see it.</li>
<li>No forms, comments, or chat.</li>
<li>No emails, home addresses, or locations.</li></ul>
<h2>If you sign in with Roblox</h2>
<p>Signing in is optional. The whole site works without it. If you choose to sign in, Roblox tells us two things:
your Roblox user ID and your display name. We store those, plus the list of games you saved, so your saved games
appear on your phone as well as your computer. That is everything we keep.</p>
<p>We do not receive or store your password, your email, your age, your friends, or anything about what you play
on Roblox. You can press <b>Delete my data</b> on this page at any time and everything we hold about you is erased
straight away. Signing out just ends the session and leaves your saved games in place.</p>
<h2>Children</h2>
<p>Many visitors are kids, so the site is built to work without accounts. Roblox does not allow accounts under 13
to sign in to outside sites like this one, so everyone who signs in here is 13 or older. We do not knowingly
collect personal information from children under 13. If you believe a child has, contact us and we will delete it.</p>
<h2>Things that stay on your device</h2>
<p>To show times in your timezone, the page reads your device's clock. That happens only in your browser and is never sent to us.</p>
<p>If you tap <b>Save</b> on a game, the list of games you saved is kept in your browser's storage on your device.
If you are not signed in, it stays there and is never sent to us. Clearing your browser data removes it.</p>
<h2>Browser notifications</h2>
<p>If you are signed in with Roblox, you can ask us to send a notification shortly before a game you follow
usually gets quiet or busy. This is <b>off unless you turn it on</b>, your browser asks your permission first,
and you can turn it off on the game's page at any time.</p>
<p>If you turn it on, we store the notification address your browser gives us for that device, the two keys
needed to lock the message so only your device can read it, how many hours ahead of UTC you are so a message
can name the right time, and which games you chose. We do not store the notifications themselves, and we
cannot read anything on your device.</p>
<p>We only offer this to people signed in with Roblox, and the reason is this page's whole point: a notification
address identifies a particular device, and we will not keep one for a visitor who has not signed in and might
be a child. Roblox does not let under-13s sign in to other sites, so everyone who can turn this on is 13 or
over. <b>Delete my data</b> below removes your notification settings along with everything else, and so does
signing out of Roblox on your account.</p>
<h2>Cookies</h2>
<p>We do not set any cookies of our own unless you sign in. Google Analytics sets its own cookies, as described
below, unless you turn it off with <b>Cookie settings</b> (or, in the UK, the EU and Switzerland, unless you
press <b>Allow</b>). Cloudflare, who host the site, may set its own security cookie to block attacks, and
Google may set advertising cookies; see below.</p>
<p>If you do sign in with Roblox, we set one cookie so the site remembers it is you on your next visit, and a
second short-lived one that lasts a few minutes while you are being sent to Roblox and back. Both are strictly
necessary for signing in: there is no advertising cookie and no tracking cookie, and neither is shared with
anyone else. Signing out or pressing <b>Delete my data</b> removes them.</p>
<h2>Counting visits</h2>
<p>We count how many times each page is opened, and roughly how many seconds it stays open, so we know which
pages people find useful. We record the page address, the date, and that number of seconds, and nothing else:
no names, no accounts, and nothing that identifies you or your device. The seconds go into one running total
per page, so we cannot tell one visitor from another or follow anyone between pages. This counting uses no
cookies and does not know whether you are signed in.</p>
<h2 id="analytics">Google Analytics</h2>
<p>We use Google Analytics to see how people use the site. <b>In the UK, the EU, the rest of the European
Economic Area and Switzerland, we ask first:</b> a small box asks if we can use it, and nothing is sent to
Google Analytics unless you press Allow. Everywhere else it runs when you open a page, and you can turn it
off with <b>Cookie settings</b> at the bottom of every page.</p>
<p>To know whether to ask, the page asks our server which country your connection comes from. Our host,
Cloudflare, already knows this for every visit; we use it once to answer "ask" or "do not ask", and we do
not store it.</p>
<p>When it runs, Google Analytics sets cookies on your device. They let Google count visits and tell us,
as totals, things like which pages are read, how people found the site, what kind of device and browser they
use, and roughly which country or city they are in. One of these cookies holds a random number so a return
visit can be told apart from a new one, and it can last up to two years. We only ever see totals, never you.
Google handles this data under its own rules: see
<a href="https://policies.google.com/technologies/partner-sites">how Google uses information from sites that use its services</a>.</p>
<p>If you are under 13, please turn it off with <b>Cookie settings</b> and press <b>No thanks</b>. You can
change your answer at any time. Turning it off deletes the Google Analytics cookies from this site. Your
answer is kept in your browser and is never sent to us.</p>
<h2>Our hosting provider</h2>
<p>The site is hosted by Cloudflare. Like any website host, Cloudflare automatically handles basic technical information
(such as IP addresses and browser type) to deliver pages and protect the site from attacks. See
<a href="https://www.cloudflare.com/privacypolicy/">Cloudflare's privacy policy</a>.</p>
{ads}
<h2>Game data</h2>
<p>The player counts on this site are public numbers about games, not about people. We do not track individual players.</p>
<h2>Changes</h2>
<p>If this policy changes, we will update this page and the date at the top.</p>
<h2>Delete my data</h2>
<p>If you signed in with Roblox, this erases your saved games and your record on this site. It cannot be undone,
and it does not affect your Roblox account in any way.</p>
<p><button class="fav" id="delme">Delete my data</button> <span id="delmsg" class="mut small"></span></p>
<script>(function(){{var b=document.getElementById('delme'),m=document.getElementById('delmsg'),armed=false;
b.onclick=function(){{
if(!PT.name){{m.textContent='You are not signed in, so we hold nothing to delete.';return}}
if(!armed){{armed=true;b.textContent='Tap again to confirm';m.textContent='This cannot be undone.';return}}
b.disabled=true;fetch('/api/delete-me',{{method:'POST'}}).then(function(r){{
if(!r.ok)throw 0;try{{localStorage.removeItem('pt_favs')}}catch(e){{}}
b.textContent='Deleted';m.textContent='Everything we held about you has been erased.'}})
.catch(function(){{b.disabled=false;armed=false;b.textContent='Delete my data';
m.textContent='That did not work. Please try again.'}})}}}})();</script>
{contact_html()}</div>"""


def terms_body():
    return f"""<div class="doc"><h1>Terms of Service</h1>
<p class="mut">Last updated: {POLICY_DATE}</p>
<p>These are the rules for using {html.escape(SITE)}. They are meant to be read, so we have kept them short.</p>
<h2>What this site is</h2>
<p>{html.escape(SITE)} shows when Roblox games are usually busy or quiet, worked out from player counts that
Roblox publishes. It is a free, independent fan site. It is not affiliated with, endorsed by, or sponsored by
Roblox Corporation, and game names and pictures belong to their creators.</p>
<h2>Using the site</h2>
<p>You may use {html.escape(SITE)} for your own personal use, for free. Please do not try to break the site,
copy it wholesale, or use automated tools to hammer it with requests. We may change or remove any part of the
site at any time, including stopping it altogether.</p>
<h2>Signing in</h2>
<p>Signing in with Roblox is optional. You must be 13 or over, which Roblox enforces. Keep your Roblox account
secure, and remember we never ask for your Roblox password. You can sign out or delete your data whenever you
like from our <a href="/privacy">Privacy Policy</a> page. We may end access for anyone misusing the site.</p>
<h2>The numbers are estimates</h2>
<p>Everything here is an average worked out from samples, so it can be wrong, out of date, or missing. Busy and
quiet times change. Player counts say nothing about whether a game is good, fair, or suitable for a child.
Please treat the site as a helpful guess, not a promise.</p>
<h2>No warranty, and limits</h2>
<p>{html.escape(SITE)} is provided "as is", without warranties of any kind. We are not liable for any loss
arising from using the site or relying on its numbers.</p>
<h2>Changes to these terms</h2>
<p>If these terms change, we will update this page and the date at the top.</p>
</div>"""
