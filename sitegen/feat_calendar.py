"""Owner's Dec 2026 redesign, calendar part. New CSS for this feature goes in CAL_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides.

Two month calendars share ONE implementation, CAL_CORE (ptCal in the browser):
/events (owner, 3 Dec 2026: "make the calendar an actual calendar where you can click,
not a long list") and /game-updates ("make a calendar for the updates like events").
Each page hands ptCal a list of items {a: start, z: end, s: slug, g: game, i: icon} and
a row() that draws one item for the day panel; everything else is shared.

- Days are the VISITOR's days, from the browser's own clock (new Date), never UTC.
- A square shows the games whose item STARTS that day. Running events are not drawn in
  the squares: with a median length of seven days there are about a hundred running on
  any given day, so every square would say the same thing. The events day panel lists
  them under a fold instead. Updates have no such fold.
- The grid always has six rows and a fixed row height, so it holds its space before the
  script fills it and changing month never moves the page.
- The game search (both pages) filters the grid and the day panel to one game. Its
  suggestions are only the games actually on that calendar. ?game=<slug> opens it
  filtered, and the address follows the search (replaceState), so a filtered view can
  be shared. Nothing is stored.

/events: the full list of events is STILL in the HTML, inside a closed <details> under
the calendar. It is what Google reads, it sits beside the Event structured data, and it
is what a visitor without JavaScript gets. The calendar is built FROM it: every row
carries data-a, data-z and data-i, and the day panel's rows are clones of those rows,
so the wording and the bells are the same. A clone has the server's UTC date phrase
rewritten in local time, or an event at 2am UTC would sit in Thursday's square and say
Friday. Clones lose data-s, or MYEVTS_JS (which copies every `.evt li[data-s]`) would
copy them into "Your saved games" a second time; the bell span keeps its own data-s.

/game-updates: a year of past updates is far more than the page lists (the This week
list is 7 days), so it is NOT written into the page - writing ~3,000 rows into the HTML
would have tripled it. It is a separate file, /update-days.json (UPD_FILE), fetched by
the page, compact (game table + [game, start, kind, title] rows). The grid is drawn
empty for this month at once, so the fetch only fills squares that already hold their
space. The This week list and the every-game table stay in the HTML for Google.
"""

import json as _json
from datetime import datetime as _dt, timezone as _tz

# Written straight before the calendar, so html.calj is set before the browser paints
# anything under it: without JavaScript the calendar is never shown at all.
CAL_PRE = "<script>document.documentElement.classList.add('calj')</script>"

ICON_PREV = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M15 5l-7 7 7 7" '
             'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
             'stroke-linejoin="round"/></svg>')
ICON_NEXT = ICON_PREV.replace("M15 5l-7 7 7 7", "M9 5l7 7-7 7")
ICON_FIND = ('<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><circle cx="11" '
             'cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M16 16l4.5 '
             '4.5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>')

# How far back the updates calendar goes. A year is a season of every game's updates
# and keeps the file at about 50KB gzipped; older history is on each game's own page.
UPD_MONTHS = 12
UPD_FILE = "update-days.json"


def cal_shell(kind="events"):
    """The calendar's markup. Empty squares until the page's script fills them."""
    ev = kind == "events"
    wk = "".join(f'<span aria-hidden="true">{d}</span>'
                 for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))
    cells = '<button type="button" class="calc" tabindex="-1"></button>' * 42
    key = ('Each square shows the games with an event starting that day, in your own time. '
           'Pick a day to see them.' if ev else
           'Each square shows the games that had an update that day, in your own time. '
           'Pick a day to see them, or go back through the months.')
    return (CAL_PRE +
            f'<section class="calw" id="cal" aria-label="{"Event" if ev else "Update"} calendar">'
            '<div class="calhd">'
            '<h2 id="calt" aria-live="polite">&nbsp;</h2>'
            '<button type="button" class="calb caltd" id="caltd">Today</button>'
            f'<button type="button" class="calb" id="calp" aria-label="Previous month">{ICON_PREV}</button>'
            f'<button type="button" class="calb" id="caln" aria-label="Next month">{ICON_NEXT}</button>'
            '</div>'
            '<div class="calsrch">'
            f'{ICON_FIND}'
            '<input id="calq" type="search" autocomplete="off" spellcheck="false" '
            'placeholder="Find a game" aria-label="Show only one game" role="combobox" '
            'aria-autocomplete="list" aria-expanded="false" aria-controls="calsug">'
            '<button type="button" id="calx" class="calx" aria-label="Show every game" hidden>'
            '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" '
            'stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button>'
            '<ul id="calsug" class="calsug" role="listbox" hidden></ul>'
            '</div>'
            f'<div class="calwk">{wk}</div>'
            f'<div class="calg" id="calg">{cells}</div>'
            f'<p class="calkey mut small" id="calnote">{key}</p>'
            '</section>'
            '<section class="calday" id="calday" aria-live="polite">'
            '<h2 id="calh">&nbsp;</h2><p class="calsum" id="calsum"></p>'
            '<ul class="evt calst" id="calst"></ul>'
            + ('<details class="calrun" id="calrun" hidden><summary></summary>'
               '<ul class="evt"></ul></details>' if ev else '')
            + '</section>')


def update_days_json(items, now):
    """The updates calendar's data: every update that started in the last UPD_MONTHS
    months (and a few days more, so a visitor west of UTC still gets the 1st).

    items: (slug, name, icon, event) for every update that has started. Compact on
    purpose - a table of games, a table of kinds, then [game, start, kind, title]."""
    d = _dt.fromtimestamp(now, _tz.utc)
    m = d.year * 12 + d.month - 1 - UPD_MONTHS
    cut = _dt(m // 12, m % 12 + 1, 1, tzinfo=_tz.utc).timestamp() - 2 * 86400
    games, gi, kinds, ki, rows = [], {}, [], {}, []
    for s, name, icon, e in sorted(items, key=lambda x: x[3]["start"]):
        if not (cut <= e["start"] <= now):
            continue
        if s not in gi:
            gi[s] = len(games)
            games.append([s, name, icon or ""])
        k = event_kind(e.get("category")) or ""
        if k not in ki:
            ki[k] = len(kinds)
            kinds.append(k)
        rows.append([gi[s], int(e["start"]), ki[k], (e.get("title") or "").strip()[:90]])
    return _json.dumps({"g": games, "k": kinds, "u": rows}, separators=(",", ":"),
                       ensure_ascii=False), {g[0] for g in games}


CAL_CORE = """<script>
function ptCal(o){
var root=document.getElementById('cal');if(!root)return null;
var MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
var DL=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
var DS=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function $(id){return document.getElementById(id)}
function key(d){return d.getFullYear()*10000+d.getMonth()*100+d.getDate()}
function mid(d){var x=new Date(d.getTime());x.setHours(0,0,0,0);return x}
function add(d,n){return new Date(d.getFullYear(),d.getMonth(),d.getDate()+n)}
function mon(t){var d=new Date(t*1000);return d.getFullYear()*12+d.getMonth()}
function day(t){return mid(new Date(t*1000))}
var today=mid(new Date()),tk=key(today),tm0=today.getFullYear()*12+today.getMonth();
var all=[],act=[],starts={},games={},glist=[],only=null,lo=tm0,hi=tm0,ready=false;
var favs=[];try{favs=getFavs()||[]}catch(x){}
var cells=root.querySelectorAll('.calc'),view=-1,sel=today,first;
var W=o.word,S=o.say,KEY=$('calnote').innerHTML;
function many(n){return n.toLocaleString()+' '+(n===1?W[0]:W[1])}
function dt(t){var d=new Date(t*1000);return DS[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()].slice(0,3)}
function bells(){if(window.PT&&PT.bells)PT.bells()}
function index(){starts={};act.forEach(function(e){var k=key(new Date(e.a*1000));(starts[k]=starts[k]||[]).push(e)})}
var runBox=$('calrun'),runList=[];
function running(d){if(!runBox)return[];var a=d.getTime()/1000;
return act.filter(function(e){return e.a<a&&e.z>a}).sort(function(x,y){return x.z-y.z})}
function fill(ul,list,run){ul.innerHTML='';list.forEach(function(e){ul.appendChild(o.row(e,run))})}
function pick(d,focus){sel=d;var m=d.getFullYear()*12+d.getMonth();
if(m!==view){view=m;paint()}else mark();
var st=starts[key(d)]||[];runList=running(d);
$('calh').textContent=(key(d)===tk?'Today, ':'')+DL[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()]+
(d.getFullYear()!==today.getFullYear()?' '+d.getFullYear():'');
$('calsum').textContent=!ready?'':(st.length?st.length.toLocaleString()+' '+(st.length===1?S[0]:S[1]):S[2])+
(only?' for '+only.g:'')+(runList.length?' · '+runList.length+' already running':'');
fill($('calst'),st,false);
if(runBox){runBox.hidden=!runList.length;
runBox.querySelector('summary').textContent='Also running on this day ('+runList.length+')';
var ru=runBox.querySelector('ul');ru.innerHTML='';if(runBox.open)fill(ru,runList,true)}
bells();
if(focus){var c=cellFor(d);if(c)c.focus()}}
if(runBox)runBox.addEventListener('toggle',function(){var ru=runBox.querySelector('ul');
if(runBox.open&&!ru.firstChild){fill(ru,runList,true);bells()}});
function cellFor(d){for(var i=0;i<42;i++)if(cells[i]._k===key(d))return cells[i];return null}
function mark(){for(var i=0;i<42;i++){var c=cells[i],on=sel&&c._k===key(sel);
c.setAttribute('aria-pressed',on?'true':'false');c.tabIndex=on?0:-1}
if(!sel||!cellFor(sel)){var f=cellFor(first);if(f)f.tabIndex=0}}
/* The item nearest the middle of the month on screen, for "nothing this month". */
function nearest(){var mid15=new Date(Math.floor(view/12),view%12,15).getTime()/1000,b=null;
act.forEach(function(e){if(!b||Math.abs(e.a-mid15)<Math.abs(b.a-mid15))b=e});return b}
function note(){var el=$('calnote');if(!only){el.innerHTML=KEY;return}
var nowS=Date.now()/1000,h='Showing only <b>'+ptEsc(only.g)+'</b>: ';
if(!act.length)h+='nothing on this calendar.';
else{h+=many(act.length);
var nx=null,lt=null;act.forEach(function(e){if(e.a>=today.getTime()/1000&&!nx)nx=e;if(e.a<=nowS)lt=e});
h+=o.future?(nx?', the next on '+dt(nx.a)+'.':', all already started.'):(lt?', the latest on '+dt(lt.a)+'.':'.')}
var has=act.some(function(e){return mon(e.a)===view});
if(act.length&&!has)h+=' <span class="calnone">Nothing in '+MN[view%12]+'.</span> '+
'<button type="button" class="calgo" id="calgo">Go to the nearest</button>';
el.innerHTML=h}
function paint(){var y=Math.floor(view/12),m=view%12,f=new Date(y,m,1),off=(f.getDay()+6)%7;
first=f;$('calt').textContent=MN[m]+' '+y;
$('calp').disabled=view<=lo;$('caln').disabled=view>=hi;$('caltd').disabled=view===tm0;
for(var i=0;i<42;i++){var d=new Date(y,m,1-off+i),c=cells[i],k=key(d),st=starts[k]||[];
c._d=d;c._k=k;
c.className='calc'+(d.getMonth()!==m?' out':'')+(k===tk?' today':'')+(d<today?' past':'')+(st.length?' has':'');
var gs=[],h='<span class="caln">'+d.getDate()+'</span>';
st.forEach(function(e){if(!gs.some(function(x){return x.s===e.s}))gs.push(e)});
if(st.length){h+='<span class="calics">';
gs.slice(0,3).forEach(function(e){h+='<img alt="" width="28" height="28" loading="lazy" decoding="async"'+
(favs.indexOf(e.s)>-1?' class="fav"':'')+(e.i?' src="'+ptEsc(e.i)+'"':'')+'>'});
h+='</span>';var n3=st.length-Math.min(gs.length,3),n2=st.length-Math.min(gs.length,2);
if(n3>0)h+='<span class="calm cd">+'+n3+'</span>';if(n2>0)h+='<span class="calm cp">+'+n2+'</span>'}
c.innerHTML=h;
var names=gs.map(function(e){return e.g}).slice(0,4).join(', ');
c.setAttribute('aria-label',DL[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()]+
(k===tk?', today':'')+(st.length?', '+st.length+' '+(st.length===1?S[0]:S[1])+': '+names:', '+S[2].toLowerCase()))}
mark();note()}
/* Where to land: today if something starts today, else the next day with something
   (events) or the latest day with something (updates). */
function landing(){if(starts[tk])return today;var i,d;
if(o.future){for(i=0;i<act.length;i++)if(act[i].a>=today.getTime()/1000)return day(act[i].a);return today}
for(i=act.length-1;i>=0;i--)if(act[i].a<=Date.now()/1000)return day(act[i].a);return today}
function url(){try{var u=new URL(location.href);
if(only)u.searchParams.set('game',only.s);else u.searchParams.delete('game');
history.replaceState(history.state,'',u.pathname+u.search+u.hash)}catch(x){}}
var q=$('calq'),sug=$('calsug'),cx=$('calx'),hl=-1,shown=[];
function setGame(g){only=g||null;act=only?all.filter(function(e){return e.s===only.s}):all;index();
q.value=only?only.g:'';cx.hidden=!only;root.classList.toggle('calf',!!only);url();
view=-1;pick(landing())}
function sugs(){var t=q.value.trim().toLowerCase();if(only&&q.value===only.g)t='';
shown=glist.filter(function(g){return!t||g.lg.indexOf(t)>-1});
if(t)shown.sort(function(x,y){return(x.lg.indexOf(t)===0?0:1)-(y.lg.indexOf(t)===0?0:1)||y.n-x.n});
shown=shown.slice(0,8);hl=-1;q.removeAttribute('aria-activedescendant');
sug.innerHTML=shown.length?shown.map(function(g,i){return'<li role="option" id="calo'+i+'" data-n="'+i+'" aria-selected="false">'+
'<img alt="" width="26" height="26" loading="lazy"'+(g.i?' src="'+ptEsc(g.i)+'"':'')+'><span>'+ptEsc(g.g)+'</span><em>'+g.n+'</em></li>'}).join(''):
'<li class="calnone">'+(ready?'No game by that name on this calendar':'Loading...')+'</li>';
sug.hidden=false;q.setAttribute('aria-expanded','true')}
function closeS(){sug.hidden=true;q.setAttribute('aria-expanded','false');hl=-1}
function hilite(n){var li=sug.querySelectorAll('[data-n]');if(!li.length)return;hl=(n+li.length)%li.length;
for(var i=0;i<li.length;i++)li[i].setAttribute('aria-selected',i===hl?'true':'false');
q.setAttribute('aria-activedescendant','calo'+hl);li[hl].scrollIntoView({block:'nearest'})}
function choose(g){closeS();setGame(g);q.blur()}
q.addEventListener('input',sugs);q.addEventListener('focus',function(){if(only)q.select();sugs()});
q.addEventListener('keydown',function(e){
if(e.key==='ArrowDown'){e.preventDefault();if(sug.hidden)sugs();hilite(hl+1)}
else if(e.key==='ArrowUp'){e.preventDefault();hilite(hl-1)}
else if(e.key==='Enter'){e.preventDefault();if(!q.value.trim()){closeS();setGame(null);return}
var g=shown[hl<0?0:hl];if(g)choose(g)}
else if(e.key==='Escape'){closeS();if(only)q.value=only.g}});
sug.addEventListener('mousedown',function(e){e.preventDefault()});
sug.addEventListener('click',function(e){var li=e.target.closest&&e.target.closest('[data-n]');if(li)choose(shown[+li.getAttribute('data-n')])});
document.addEventListener('click',function(e){if(!(e.target.closest&&e.target.closest('.calsrch'))){closeS();if(only&&q.value!==only.g)q.value=only.g}});
cx.addEventListener('click',function(){setGame(null);q.focus()});
root.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('button');if(!t||t===cx)return;
if(t.id==='calp'&&view>lo){view--;paint();return}
if(t.id==='caln'&&view<hi){view++;paint();return}
if(t.id==='caltd'){pick(today);return}
if(t.id==='calgo'){var b=nearest();if(b)pick(day(b.a));return}
if(t._d)pick(t._d)});
root.addEventListener('keydown',function(e){var t=e.target;if(!t._d)return;
var n={ArrowLeft:-1,ArrowRight:1,ArrowUp:-7,ArrowDown:7,Home:-((t._d.getDay()+6)%7),End:6-((t._d.getDay()+6)%7)}[e.key];
if(n==null)return;e.preventDefault();var d=add(t._d,n),m=d.getFullYear()*12+d.getMonth();
if(m<lo||m>hi)return;pick(d,true)});
function load(items){all=items.slice().sort(function(x,y){return x.a-y.a});games={};glist=[];lo=hi=tm0;
all.forEach(function(e){var g=games[e.s];if(!g){g=games[e.s]={s:e.s,g:e.g,lg:e.g.toLowerCase(),i:e.i,n:0};glist.push(g)}g.n++;
var m=mon(e.a);if(m<lo&&m>=tm0-(o.back||24))lo=m;if(m>hi&&m<=tm0+(o.ahead||0))hi=m});
glist.sort(function(x,y){return y.n-x.n||(x.lg<y.lg?-1:1)});ready=true;
var w=location.search.match(/[?&]game=([a-z0-9-]+)/),g=w&&games[w[1]];
if(g){setGame(g);return}
act=all;index();view=-1;pick(landing());
if(w){$('calnote').innerHTML='That game has nothing on this calendar right now, so here is every game.'}}
view=tm0;paint();pick(today);
return{load:load,fail:function(){$('calnote').textContent='The calendar could not be loaded. Try again in a moment.'}}}
</script>"""


# /events: the items come out of the full list already in the page.
CAL_EVENTS_JS = """<script>(function(){
var all=document.getElementById('evall');if(!all||!window.ptCal)return;
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],DS=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
var seen={},items=[];
Array.prototype.forEach.call(all.querySelectorAll('li[data-a]'),function(li){
var a=+li.getAttribute('data-a'),z=+li.getAttribute('data-z')||a,s=li.getAttribute('data-s'),
t=li.querySelector('b'),k=s+'|'+a+'|'+(t?t.textContent:'');
if(seen[k])return;seen[k]=1;var g=li.querySelector('b a');
items.push({li:li,a:a,z:Math.max(z,a),s:s,i:li.getAttribute('data-i')||'',g:g?g.textContent:s})});
var tm={hour:'numeric',minute:'2-digit'};
function hm(t){return new Date(t*1000).toLocaleTimeString([],tm)}
function dt(t){var d=new Date(t*1000);return DS[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()]}
function icon(e){var im=document.createElement('img');im.alt='';im.width=36;im.height=36;
im.loading='lazy';im.decoding='async';if(e.i)im.src=e.i;im.className='calic';return im}
/* A copy of the row from the full list, with the date said in the visitor's time. */
function row(e,run){var li=e.li.cloneNode(true);li.removeAttribute('data-s');
li.className=(e.a*1000>Date.now()?'soon':'live')+' calr';
var ds=li.querySelectorAll('.d'),d=ds[ds.length-1];
if(d&&d.firstChild&&d.firstChild.nodeType===3){var now=Date.now()/1000,w;
if(run)w=e.z>e.a?(e.z>now?'Ends ':'Ended ')+dt(e.z)+', '+hm(e.z):'Running';
else w=(e.a>now?'Starts ':'Started ')+hm(e.a)+(e.z>e.a?', ends '+dt(e.z):'');
d.firstChild.nodeValue=w+' · '}
li.insertBefore(icon(e),li.firstChild);return li}
var c=ptCal({word:['event','events'],say:['event starts','events start','No new events start'],
future:true,ahead:12,back:3,row:row});
if(c)c.load(items)})();</script>"""


# /game-updates: the items come from UPD_FILE, fetched once.
CAL_UPDATES_JS = """<script>(function(){
if(!window.ptCal)return;
var tm={hour:'numeric',minute:'2-digit'};
function row(e){var li=document.createElement('li');li.className='calr upd';
li.innerHTML='<img class="calic" alt="" width="36" height="36" loading="lazy"'+(e.i?' src="'+ptEsc(e.i)+'"':'')+'>'+
'<b><a href="/updates/'+e.s+'">'+ptEsc(e.g)+'</a>: '+ptEsc(e.t||'Update')+'</b>'+
(e.k?'<span class="ptag">'+ptEsc(e.k)+'</span>':'')+
'<span class="d">'+new Date(e.a*1000).toLocaleTimeString([],tm)+' · <a href="/updates/'+e.s+'">All '+ptEsc(e.g)+' updates</a></span>';
return li}
var c=ptCal({word:['update','updates'],say:['update went out','updates went out','No updates went out'],
future:false,back:__BACK__,ahead:0,row:row});
if(!c)return;
fetch('/__FILE__').then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){
var g=d.g,k=d.k;c.load(d.u.map(function(u){var x=g[u[0]];
return{a:u[1],z:u[1],s:x[0],g:x[1],i:x[2],k:k[u[2]],t:u[3]}}))}).catch(function(){c.fail()})})();</script>""".replace(
    "__BACK__", str(UPD_MONTHS)).replace("__FILE__", UPD_FILE)


CAL_CSS = """
.calw,.calday{display:none}
.calj .calw{display:block;background:var(--card);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
border:1px solid var(--line);border-radius:20px;padding:16px 18px 14px;margin:18px 0 8px;box-shadow:var(--sh)}
.calj .calday{display:block;margin:22px 0 10px}
.calw .calhd{display:flex;align-items:center;gap:8px;margin:0 0 14px}
.calw .calhd h2{margin:0 auto 0 4px;font-size:1.3rem;letter-spacing:-.01em}
.calw .calb{width:40px;height:40px;padding:0;border-radius:12px;border:1px solid var(--line);background:var(--shade);
color:var(--ink);display:grid;place-items:center;cursor:pointer;font:inherit;transition:border-color .15s,background .15s}
.calw .calb:hover:not(:disabled){border-color:var(--acc);color:var(--acc)}
.calw .calb:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.calw .calb:disabled{opacity:.3;cursor:default}
.calw .calb.caltd{width:auto;padding:0 14px;font-size:.88rem;font-weight:600}
.calw .calwk{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;margin:0 0 6px}
.calw .calwk span{text-align:center;font-size:.72rem;font-weight:700;color:var(--mut);text-transform:uppercase;letter-spacing:.06em}
.calw .calg{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));grid-template-rows:repeat(6,86px);gap:6px}
.calw .calc{position:relative;display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;gap:5px;
min-width:0;margin:0;padding:6px 7px;border:1px solid var(--line);border-radius:12px;background:var(--solid);
color:var(--ink);font:inherit;text-align:left;cursor:pointer;overflow:hidden;transition:border-color .15s,background .15s}
.calw .calc:hover{border-color:var(--acc)}
.calw .calc:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.calw .calc.out{background:transparent;border-color:transparent}
.calw .calc.out .caln,.calw .calc.past .caln{color:var(--mut);font-weight:500}
.calw .calc.out .calics{opacity:.55}
.calw .calc.has:not(.out){background:var(--soft)}
.calw .calc[aria-pressed=true]{border-color:var(--acc);box-shadow:inset 0 0 0 1px var(--acc),0 0 14px hsl(var(--glowh) 92% 62%/var(--glowa))}
.calw .caln{display:grid;place-items:center;min-width:26px;height:26px;padding:0 4px;border-radius:999px;font-size:.86rem;font-weight:700;line-height:1}
.calw .calc.today .caln{background:var(--acc);color:var(--btnink)}
.calw .calics{display:flex;align-items:center}
.calw .calics img{width:28px;height:28px;flex:0 0 auto;border-radius:8px;margin-left:-8px;border:2px solid var(--solid);
background:var(--line);object-fit:cover}
.calw .calc.has:not(.out) .calics img{border-color:var(--soft)}
.calw .calics img:first-child{margin-left:0}
.calw .calics img.fav{border-color:var(--acc)}
.calw .calm{font-size:.72rem;font-weight:700;color:var(--mut);line-height:1}
.calw .calm.cp{display:none}
.calw .calkey{margin:12px 2px 0;font-size:.82rem}
.calday h2{margin:0;font-size:1.2rem}
.calday .calsum{margin:3px 0 4px;color:var(--mut);font-size:.9rem}
.calday .evt li.calr{position:relative;padding-left:62px;min-height:40px}
.calday .evt li.calr.live{padding-top:8px;padding-bottom:8px}
.calday .evt .calic{position:absolute;left:14px;top:10px;width:36px;height:36px;border-radius:10px;background:var(--line);object-fit:cover}
.calday .calrun{margin:14px 0 0}
.calday .calrun>summary{cursor:pointer;display:inline-flex;align-items:center;gap:8px;padding:9px 14px;border:1px solid var(--line);
border-radius:12px;background:var(--shade);font-weight:600;font-size:.92rem;list-style:none}
.calday .calrun>summary::-webkit-details-marker{display:none}
.calday .calrun>summary::after{content:'';width:7px;height:7px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;
transform:rotate(45deg) translate(-2px,-2px);transition:transform .15s}
.calday .calrun[open]>summary::after{transform:rotate(-135deg) translate(-2px,-2px)}
.evall{margin:26px 0 12px}
.evall>summary{cursor:pointer;font-weight:600;padding:10px 0;color:var(--acc)}
.calj .myev{margin-top:26px}
.calw .calsrch{position:relative;display:flex;align-items:center;margin:0 0 12px;border:1px solid var(--line);border-radius:12px;
background:var(--solid);color:var(--mut);padding:0 6px 0 12px;transition:border-color .15s}
.calw .calsrch:focus-within{border-color:var(--acc);box-shadow:0 0 0 3px hsl(var(--glowh) 92% 62%/.18)}
.calw .calsrch>svg{flex:0 0 auto}
.calw .calsrch input{flex:1;min-width:0;height:42px;border:0;background:transparent;color:var(--ink);font:inherit;font-size:1rem;
padding:0 8px;outline:none;box-shadow:none;border-radius:0;width:auto}
.calw .calsrch input::-webkit-search-cancel-button{display:none}
.calw.calf .calsrch{border-color:var(--acc)}
.calw.calf .calsrch input{font-weight:600}
.calw .calx{width:32px;height:32px;padding:0;border:0;border-radius:9px;background:var(--shade);color:var(--ink);display:grid;
place-items:center;cursor:pointer}
.calw .calx[hidden]{display:none}
.calw .calx:hover{color:var(--acc)}
.calw .calsug{position:absolute;left:-1px;right:-1px;top:calc(100% + 6px);z-index:6;list-style:none;margin:0;padding:6px;
max-height:320px;overflow-y:auto;background:var(--solid);border:1px solid var(--line);border-radius:14px;box-shadow:var(--sh)}
.calw .calsug[hidden]{display:none}
.calw .calsug li{display:flex;align-items:center;gap:10px;padding:7px 8px;border-radius:9px;cursor:pointer;color:var(--ink)}
.calw .calsug li img{width:26px;height:26px;border-radius:7px;background:var(--line);flex:0 0 auto}
.calw .calsug li span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.calw .calsug li em{font-style:normal;font-size:.78rem;color:var(--mut);font-weight:600}
.calw .calsug li:hover,.calw .calsug li[aria-selected=true]{background:var(--soft)}
.calw .calsug li.calnone{cursor:default;color:var(--mut)}
.calw .calsug li.calnone:hover{background:none}
.calw .calkey .calnone{color:var(--ink)}
.calw .calgo{margin:4px 0 0;padding:5px 12px;border:1px solid var(--acc);border-radius:10px;background:transparent;color:var(--acc);
font:inherit;font-size:.85rem;font-weight:600;cursor:pointer}
.calw .calgo:hover{background:var(--acc);color:var(--btnink)}
.calday .evt li.calr.upd{border-left-color:var(--acc2);background:var(--soft);border-radius:0 10px 10px 0;padding-top:8px;padding-bottom:8px}
.calday .evt li.calr.upd .ptag{margin:4px 0 2px}
.wkfold{margin:12px 0}
.wkfold>summary{cursor:pointer;font-weight:600;padding:8px 0;color:var(--acc)}
@media(max-width:620px){
.calj .calw{padding:12px 10px 10px;border-radius:16px;margin-top:12px}
.calw .calhd{gap:6px;margin-bottom:10px}
.calw .calhd h2{font-size:1.1rem}
.calw .calb{width:36px;height:36px;border-radius:10px}
.calw .calb.caltd{padding:0 10px;font-size:.82rem}
.calw .calwk,.calw .calg{gap:3px}
.calw .calwk span{font-size:.62rem;letter-spacing:0}
.calw .calg{grid-template-rows:repeat(6,62px)}
.calw .calc{padding:4px 3px;gap:3px;border-radius:9px;align-items:center}
.calw .caln{min-width:22px;height:22px;font-size:.76rem;padding:0 3px}
.calw .calics img{width:17px;height:17px;border-radius:5px;margin-left:-6px;border-width:1.5px}
.calw .calics img:nth-child(3){display:none}
.calw .calm.cd{display:none}
.calw .calm.cp{display:block;font-size:.62rem}
.calday .evt li.calr{padding-left:54px}
.calday .evt .calic{left:12px;width:32px;height:32px}
.calw .calsrch{margin-bottom:10px}
.calw .calsrch input{height:40px}
}
"""
