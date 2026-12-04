"""Owner's Dec 2026 redesign, calendar part. New CSS for this feature goes in CAL_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides.

/events is a month calendar (owner, 3 Dec 2026: "make the calendar an actual calendar
where you can click, not a long list").

- The full list of events is STILL in the HTML, inside a closed <details> under the
  calendar. It is what Google reads, it sits beside the Event structured data, and it
  is what a visitor without JavaScript gets. The calendar is built FROM it: every row
  carries data-a (start), data-z (end) and data-i (the game's icon), and the rows shown
  under the grid are clones of those rows, so the wording and the bells are the same.
- Days are the VISITOR's days, from the browser's own clock (new Date), never UTC.
  The server-written "Starts Fri 4 Dec" on a row is a UTC date, so a clone has that
  phrase rewritten in local time; otherwise an event at 2am UTC would sit in Thursday's
  square and say Friday.
- A square shows the games whose events START that day. Running events are not drawn
  in the squares: with a median length of seven days there are about a hundred running
  on any given day, so every square would say the same thing. The day panel lists them
  under a fold instead.
- Clones lose data-s, or MYEVTS_JS (which copies every `.evt li[data-s]`) would copy
  them into "Your saved games" a second time. The bell span keeps its own data-s.
- The grid always has six rows and a fixed row height, so it holds its space before the
  script fills it and changing month never moves the page.
"""

# Written straight before the calendar, so html.calj is set before the browser paints
# anything under it: without JavaScript the calendar is never shown at all.
CAL_PRE = "<script>document.documentElement.classList.add('calj')</script>"

ICON_PREV = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M15 5l-7 7 7 7" '
             'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
             'stroke-linejoin="round"/></svg>')
ICON_NEXT = ICON_PREV.replace("M15 5l-7 7 7 7", "M9 5l7 7-7 7")


def cal_shell():
    """The calendar's markup. Empty squares until CAL_JS fills them."""
    wk = "".join(f'<span aria-hidden="true">{d}</span>'
                 for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))
    cells = '<button type="button" class="calc" tabindex="-1"></button>' * 42
    return (CAL_PRE +
            '<section class="calw" id="cal" aria-label="Event calendar">'
            '<div class="calhd">'
            '<h2 id="calt" aria-live="polite">&nbsp;</h2>'
            '<button type="button" class="calb caltd" id="caltd">Today</button>'
            f'<button type="button" class="calb" id="calp" aria-label="Previous month">{ICON_PREV}</button>'
            f'<button type="button" class="calb" id="caln" aria-label="Next month">{ICON_NEXT}</button>'
            '</div>'
            f'<div class="calwk">{wk}</div>'
            f'<div class="calg" id="calg">{cells}</div>'
            '<p class="calkey mut small">Each square shows the games with an event starting '
            'that day, in your own time. Pick a day to see them.</p>'
            '</section>'
            '<section class="calday" id="calday" aria-live="polite">'
            '<h2 id="calh">&nbsp;</h2><p class="calsum" id="calsum"></p>'
            '<ul class="evt calst" id="calst"></ul>'
            '<details class="calrun" id="calrun" hidden><summary></summary>'
            '<ul class="evt"></ul></details>'
            '</section>')


CAL_JS = """<script>(function(){
var root=document.getElementById('cal'),all=document.getElementById('evall');
if(!root||!all)return;
var MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
var DL=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
var DS=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
var seen={},ev=[];
Array.prototype.forEach.call(all.querySelectorAll('li[data-a]'),function(li){
var a=+li.getAttribute('data-a'),z=+li.getAttribute('data-z')||a,s=li.getAttribute('data-s'),
t=li.querySelector('b'),k=s+'|'+a+'|'+(t?t.textContent:'');
if(seen[k])return;seen[k]=1;
var g=li.querySelector('b a');
ev.push({li:li,a:a,z:Math.max(z,a),s:s,i:li.getAttribute('data-i')||'',g:g?g.textContent:''})});
function key(d){return d.getFullYear()*10000+d.getMonth()*100+d.getDate()}
function mid(d){var x=new Date(d.getTime());x.setHours(0,0,0,0);return x}
function add(d,n){return new Date(d.getFullYear(),d.getMonth(),d.getDate()+n)}
var starts={};
ev.sort(function(x,y){return x.a-y.a});
ev.forEach(function(e){var k=key(new Date(e.a*1000));(starts[k]=starts[k]||[]).push(e)});
var today=mid(new Date()),tk=key(today);
var lim=today.getFullYear()*12+today.getMonth()+12,lo=today.getFullYear()*12+today.getMonth(),hi=lo;
ev.forEach(function(e){var d=new Date(e.a*1000),m=d.getFullYear()*12+d.getMonth();
if(m<lo)lo=m;if(m>hi&&m<=lim)hi=m});
var favs=[];try{favs=getFavs()||[]}catch(x){}
var cells=root.querySelectorAll('.calc'),view,sel,first;
var tm={hour:'numeric',minute:'2-digit'};
function hm(t){return new Date(t*1000).toLocaleTimeString([],tm)}
function dt(t){var d=new Date(t*1000);return DS[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()].slice(0,3)}
function icon(e,cls){var im=document.createElement('img');im.alt='';im.width=36;im.height=36;
im.loading='lazy';im.decoding='async';if(e.i)im.src=e.i;im.className=cls;return im}
/* A copy of the row from the full list, with the date said in the visitor's time. */
function row(e,run){var li=e.li.cloneNode(true);li.removeAttribute('data-s');
li.className=(e.a*1000>Date.now()?'soon':'live')+' calr';
var ds=li.querySelectorAll('.d'),d=ds[ds.length-1];
if(d&&d.firstChild&&d.firstChild.nodeType===3){var now=Date.now()/1000,w;
if(run)w=e.z>e.a?(e.z>now?'Ends ':'Ended ')+dt(e.z)+', '+hm(e.z):'Running';
else w=(e.a>now?'Starts ':'Started ')+hm(e.a)+(e.z>e.a?', ends '+dt(e.z):'');
d.firstChild.nodeValue=w+' · '}
li.insertBefore(icon(e,'calic'),li.firstChild);return li}
function fill(ul,list,run){ul.innerHTML='';list.forEach(function(e){ul.appendChild(row(e,run))})}
var runBox=document.getElementById('calrun'),runList=[];
function running(d){var a=d.getTime()/1000;
return ev.filter(function(e){return e.a<a&&e.z>a}).sort(function(x,y){return x.z-y.z})}
function pick(d,focus){sel=d;var m=d.getFullYear()*12+d.getMonth();
if(m!==view){view=m;paint()}else mark();
var st=starts[key(d)]||[];runList=running(d);
document.getElementById('calh').textContent=(key(d)===tk?'Today, ':'')+DL[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()];
document.getElementById('calsum').textContent=(st.length?st.length+(st.length===1?' event starts':' events start'):'No new events start')+
(runList.length?' · '+runList.length+' already running':'');
fill(document.getElementById('calst'),st,false);
runBox.hidden=!runList.length;
runBox.querySelector('summary').textContent='Also running on this day ('+runList.length+')';
var ru=runBox.querySelector('ul');ru.innerHTML='';if(runBox.open)fill(ru,runList,true);
if(window.PT&&PT.bells)PT.bells();
if(focus){var c=cellFor(d);if(c)c.focus()}}
runBox.addEventListener('toggle',function(){var ru=runBox.querySelector('ul');
if(runBox.open&&!ru.firstChild){fill(ru,runList,true);if(window.PT&&PT.bells)PT.bells()}});
function cellFor(d){for(var i=0;i<42;i++)if(cells[i]._k===key(d))return cells[i];return null}
function mark(){for(var i=0;i<42;i++){var c=cells[i],on=sel&&c._k===key(sel);
c.setAttribute('aria-pressed',on?'true':'false');c.tabIndex=on?0:-1}
if(!sel||!cellFor(sel)){var f=cellFor(first);if(f)f.tabIndex=0}}
function paint(){var y=Math.floor(view/12),m=view%12,f=new Date(y,m,1),off=(f.getDay()+6)%7;
first=f;document.getElementById('calt').textContent=MN[m]+' '+y;
document.getElementById('calp').disabled=view<=lo;document.getElementById('caln').disabled=view>=hi;
document.getElementById('caltd').disabled=view===today.getFullYear()*12+today.getMonth();
for(var i=0;i<42;i++){var d=new Date(y,m,1-off+i),c=cells[i],k=key(d),st=starts[k]||[];
c._d=d;c._k=k;
c.className='calc'+(d.getMonth()!==m?' out':'')+(k===tk?' today':'')+(d<today?' past':'')+(st.length?' has':'');
var gs=[],h='<span class="caln">'+d.getDate()+'</span>';
st.forEach(function(e){if(gs.indexOf(e)<0&&!gs.some(function(x){return x.s===e.s}))gs.push(e)});
if(st.length){h+='<span class="calics">';
gs.slice(0,3).forEach(function(e){h+='<img alt="" width="26" height="26" loading="lazy" decoding="async"'+
(favs.indexOf(e.s)>-1?' class="fav"':'')+(e.i?' src="'+ptEsc(e.i)+'"':'')+'>'});
h+='</span>';var n3=st.length-Math.min(gs.length,3),n2=st.length-Math.min(gs.length,2);
if(n3>0)h+='<span class="calm cd">+'+n3+'</span>';if(n2>0)h+='<span class="calm cp">+'+n2+'</span>'}
c.innerHTML=h;
var names=gs.map(function(e){return e.g}).slice(0,4).join(', ');
c.setAttribute('aria-label',DL[d.getDay()]+' '+d.getDate()+' '+MN[d.getMonth()]+
(k===tk?', today':'')+(st.length?', '+st.length+(st.length===1?' event starts: ':' events start: ')+names:', no new events'))}
mark()}
root.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('button');if(!t)return;
if(t.id==='calp'&&view>lo){view--;paint();return}
if(t.id==='caln'&&view<hi){view++;paint();return}
if(t.id==='caltd'){pick(today);return}
if(t._d)pick(t._d)});
root.addEventListener('keydown',function(e){var t=e.target;if(!t._d)return;
var n={ArrowLeft:-1,ArrowRight:1,ArrowUp:-7,ArrowDown:7,Home:-((t._d.getDay()+6)%7),End:6-((t._d.getDay()+6)%7)}[e.key];
if(n==null)return;e.preventDefault();var d=add(t._d,n),m=d.getFullYear()*12+d.getMonth();
if(m<lo||m>hi)return;pick(d,true)});
/* Open on today if anything starts today, otherwise on the next day that has something. */
var start=today;if(!starts[tk]){for(var i=1;i<62;i++){var d=add(today,i);if(starts[key(d)]){start=d;break}}}
view=-1;pick(start);
})();</script>"""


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
}
"""
