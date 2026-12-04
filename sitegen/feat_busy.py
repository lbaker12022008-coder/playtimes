"""Owner's Dec 2026 redesign, busy part. New CSS for this feature goes in BUSY_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides.

/busiest-hours (busy_page in list_pages.py) used to be a heatmap you could only look
at plus two tables. The owner asked for it to work like a game page - press a day,
drag along the line, press a square - and for the two tables to be graphs. Every
number is a share of each game's own busiest hour (share_week), so the readouts say
"% of a typical game's busiest hour" and never "players".

The builder writes everything in UTC; BUSY_JS redraws it on the reader's clock with
the shared toLocal()/tzOff(), the way a game page does, and every card says which
clock it is showing. The tables stay, folded inside <details>, for search engines
and screen readers.
"""

# Every rule is two classes or an id, because a later one-class rule in the main
# stylesheet beats a one-class rule here whatever the order.
BUSY_CSS = (
    # The graph boxes hold the svg's own shape before the script draws it, so
    # nothing underneath jumps when it arrives (720x320 is dayGraph's viewBox).
    ".bzcard .bzg{aspect-ratio:720/320;margin-top:12px}"
    ".bzcard .readout{min-height:1.6em}"
    ".bzcard .bztxt{min-height:1.5em;margin:4px 0 0}"
    ".bzcard .bzclk{margin:8px 0 0}"
    ".bzcard .bzsum{margin:6px 0 0}"
    # A mouse press focuses the graph (it is tabindex 0 for the arrow keys); only a
    # keyboard should draw the ring round it.
    ".bzcard .graph:focus:not(:focus-visible){outline:none}"
    # Days of the week: a dot graph of seven points. The day names sit under their
    # dots (dayGraph puts point i at 14 + i*692/6 of 720) and are buttons, so a
    # day can be opened by name as well as by pressing the line.
    ".bzwd.bzwd{position:relative;height:2.2em;margin:2px 0 0}"
    ".bzwd .bzwb{position:absolute;top:0;transform:translateX(-50%);padding:4px 6px;margin:0;"
    "background:none;border:0;border-radius:999px;color:var(--mut);font:inherit;"
    "font-size:.85rem;cursor:pointer}"
    ".bzwd .bzwb:hover,.bzwd .bzwb:focus-visible{color:var(--ink)}"
    ".bzwd .bzwb.on{color:var(--ink);font-weight:700}"
    "@media(max-width:620px){"
    ".bzcard .readout{min-height:3.2em}"
    ".bzcard .bztxt{min-height:3em}"
    ".bzwd .bzwb{font-size:.75rem;padding:4px 2px}}"
)


def busy_week_html():
    """Room for the days-of-the-week dot graph, drawn by BUSY_JS on the reader's
    clock. The box holds the graph's shape and the day names are written now, so
    nothing moves when the line arrives; the numbers are in the table below it."""
    names = "".join(
        f'<button class="bzwb" data-d="{d}" style="left:{(14 + d * 692 / 6) / 720 * 100:.2f}%"'
        f' aria-label="Open {DAYS[d]} in the day graph">{DAYS[d][:3]}</button>'
        for d in range(7))
    return (f'<div class="bzg" id="bzwk"></div><div class="bzwd" id="bzdn">{names}</div>'
            f'<p class="readout" id="bzwread"></p>')


# Expects BZM, the 7x24 share grid in UTC, defined just before it. Uses only the
# shared helpers in SHARED_JS (toLocal, bands, graphRange, dayGraph, graphCursor,
# tipShow), so the graphs here are drawn and dragged exactly like a game page's.
# Single quotes and no backslashes anywhere: this is a plain Python string.
BUSY_JS = """(function(){
var L=toLocal(BZM),B=bands(L),o=tzOff(),nd=nowDay(),nh=new Date().getHours();
var CLK=o===0?'UTC, which is your clock':'your clock (UTC'+(o>0?'+':'-')+Math.abs(o)+')';
Array.prototype.forEach.call(document.querySelectorAll('[data-clk]'),function(e){
e.textContent='Times are on '+CLK+'.'});
function pc(v){return Math.round(v)+'%'}
var PEAK=' of a typical game&rsquo;s busiest hour';
function sayDH(d,h,v){return v==null?'<b>'+DAY[d]+' '+fmt(h)+'</b> &middot; no readings for this hour yet'
:'<b>'+DAY[d]+' '+fmt(h)+'</b> &middot; <b>'+pc(v)+'</b>'+PEAK}
/* dayGraph prints the top and bottom of its axis as bare numbers; here they are shares. */
function pcAxis(svg){if(svg)Array.prototype.forEach.call(svg.querySelectorAll('.gsc'),
function(t){t.textContent+='%'})}

/* Days of the week, on this clock. A day is all 24 of its hours, so moving the
   clock moves hours between days - which is why this is worked out again here. */
var DM=[];
for(var d=0;d<7;d++){var s=0,n=0;for(var h=0;h<24;h++)if(L[d][h]!=null){s+=L[d][h];n++}
DM[d]=n>=12?s/n:null}
var dn=document.querySelectorAll('#bzdn .bzwb');
function openDay(i){day(i);var g=$('bzdaycard');
if(g&&g.scrollIntoView&&innerWidth<900)g.scrollIntoView({behavior:'smooth',block:'start'})}
Array.prototype.forEach.call(dn,function(c,i){c.onclick=function(){openDay(i)}});
var bi=null,qi=null;for(var i=0;i<7;i++){if(DM[i]==null)continue;
if(bi==null||DM[i]>DM[bi])bi=i;if(qi==null||DM[i]<DM[qi])qi=i}
if(bi!=null&&$('bzdays2'))$('bzdays2').innerHTML='Busiest day: <b>'+DAY[bi]+'</b>. Quietest: <b>'+DAY[qi]+'</b>.';

/* One day at a time, on the week's own range so the seven days stay comparable. */
var R=graphRange(B),put=null;
function day(d,h){
Array.prototype.forEach.call(document.querySelectorAll('#bzdays button'),function(b){
b.setAttribute('aria-pressed',+b.dataset.d===d)});
Array.prototype.forEach.call(dn,function(c,i){c.classList.toggle('on',i===d)});
var lo=null,hi=null;
for(var k=0;k<24;k++){var v=L[d][k];if(v==null)continue;
if(!lo||v<lo[1])lo=[k,v];if(!hi||v>hi[1])hi=[k,v]}
$('bzday').innerHTML=dayGraph(L[d],R,DAY[d]+': how busy Roblox games are through the day','acc');
var svg=$('bzday').querySelector('.graph');pcAxis(svg);
put=graphCursor(svg,$('bzread'),L[d],R,function(i,v){return sayDH(d,i,v)});
$('bztxt').textContent=lo?'On '+DAY[d]+' games are quietest around '+fmt(lo[0])+
' and busiest around '+fmt(hi[0])+'.':'No player counts for this day yet.';
if(h!=null&&put)put(h)}
Array.prototype.forEach.call(document.querySelectorAll('#bzdays button'),function(b){
b.onclick=function(){day(+b.dataset.d)}});

/* Hour by hour, the week averaged: one line, dragged the same way. */
var HM=[],hlo=null,hhi=null;
for(var h=0;h<24;h++){var s=0,n=0;for(var d=0;d<7;d++)if(L[d][h]!=null){s+=L[d][h];n++}
HM[h]=n>=4?s/n:null;if(HM[h]!=null){if(hlo==null||HM[h]<hlo)hlo=HM[h];if(hhi==null||HM[h]>hhi)hhi=HM[h]}}
if(hlo!=null){var pad=(hhi-hlo)*.08||1,RH={f:Math.max(0,hlo-pad),c:hhi+pad};
$('bzhr').innerHTML=dayGraph(HM,RH,'How busy Roblox games are through an average day','acc');
var hs=$('bzhr').querySelector('.graph');pcAxis(hs);
graphCursor(hs,$('bzhread'),HM,RH,function(i,v){return '<b>'+fmt(i)+'</b> &middot; <b>'+pc(v)+
'</b>'+PEAK+', averaged over the week'});
var bh=0,qh=0;for(var h=0;h<24;h++){if(HM[h]==null)continue;
if(HM[bh]==null||HM[h]>HM[bh])bh=h;if(HM[qh]==null||HM[h]<HM[qh])qh=h}
$('bzhtxt').textContent='Busiest around '+fmt(bh)+', quietest around '+fmt(qh)+'.'}

/* The days of the week as seven dots, dragged like the others. The axis runs from
   the quietest day to the busiest, which the card says in words. Pressing the line
   opens the day under the cross in the day graph. */
var wlo=null,whi=null;DM.forEach(function(v){if(v==null)return;
if(wlo==null||v<wlo)wlo=v;if(whi==null||v>whi)whi=v});
if(wlo!=null){var wp=(whi-wlo)*.08||1,RW={f:Math.max(0,wlo-wp),c:whi+wp};
$('bzwk').innerHTML=dayGraph(DM,RW,'How busy Roblox games are on each day of the week','acc');
var ws=$('bzwk').querySelector('.graph');pcAxis(ws);
graphCursor(ws,$('bzwread'),DM,RW,function(i,v){return '<b>'+DAY[i]+'</b> &middot; <b>'+pc(v)+
'</b>'+PEAK+', across the whole day'});
ws.addEventListener('click',function(e){var r=ws.getBoundingClientRect();if(!r.width)return;
openDay(Math.max(0,Math.min(6,Math.round(((e.clientX-r.left)/r.width*720-14)/(692/6)))))});
ws.addEventListener('keydown',function(e){if(e.key!=='Enter')return;
var m=/^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)/.exec($('bzwread').textContent);
if(m)openDay(DAY.indexOf(m[1]))})}

/* The whole week, redrawn on this clock, with right now outlined. */
var g='<div></div>';['12 AM','6 AM','12 PM','6 PM'].forEach(function(t){
g+='<span style="grid-column:span 6">'+t+'</span>'});
for(var d=0;d<7;d++){g+='<div>'+DAY[d].slice(0,3)+'</div>';
for(var h=0;h<24;h++){var v=L[d][h];
g+='<div class="c'+(d==nd&&h==nh?' now':'')+'" data-d="'+d+'" data-h="'+h+'" style="background:'+
(v==null?'transparent':'var(--l'+B.level(v)+')')+'"></div>'}}
var hm=$('bzhm'),hmo=$('bzhmout'),sel=null;hm.innerHTML=g;
function cell(e){return e.target&&e.target.closest&&e.target.closest('.c[data-d]')}
function say(c,e){var d=+c.dataset.d,h=+c.dataset.h,txt=sayDH(d,h,L[d][h]);hmo.innerHTML=txt;
if(e&&e.pointerType==='mouse')tipShow(txt,e.clientX,e.clientY,hm)}
hm.addEventListener('pointerover',function(e){var c=cell(e);if(c&&e.pointerType==='mouse')say(c,e)});
hm.addEventListener('pointermove',function(e){if(e.pointerType!=='mouse')return;
var c=cell(e);if(c)say(c,e);else tipHide()});
hm.addEventListener('pointerleave',function(e){if(e.pointerType!=='mouse')return;tipHide();
sel?say(sel):hmo.textContent='Pick a box to see how busy that hour is.'});
/* Pressing a square also opens that day in the graph below, with the cross on its hour. */
hm.addEventListener('click',function(e){var c=cell(e);if(!c)return;
if(sel)sel.classList.remove('sel');sel=c;c.classList.add('sel');say(c);
day(+c.dataset.d,+c.dataset.h)});
day(nd)})();"""
