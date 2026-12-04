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
    # Days of the week: seven tidy columns, starting at zero because they are bars.
    ".bzcols.bzcols{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;"
    "height:230px;margin:16px 0 4px;border-bottom:1.5px solid var(--line)}"
    ".bzcols .bzcol{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;"
    "height:100%;min-width:0;gap:6px;padding:0;margin:0;background:none;border:0;"
    "color:var(--ink);font:inherit;cursor:pointer;border-radius:8px}"
    ".bzcols .bzbar{display:block;width:100%;max-width:60px;border-radius:8px 8px 0 0;"
    "background:var(--acc);opacity:.45;transition:opacity .12s,box-shadow .12s}"
    ".bzcols .bzcol:hover .bzbar,.bzcols .bzcol:focus-visible .bzbar{opacity:.75}"
    ".bzcols .bzcol.on .bzbar{opacity:1;box-shadow:0 0 16px hsl(var(--glowh) 92% 66%/var(--glowa))}"
    ".bzcols .bzcol:focus-visible{outline:2px solid var(--acc);outline-offset:3px}"
    ".bzcols .bzv{font-weight:700;font-size:.9rem}"
    ".bzdn.bzdn{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;"
    "text-align:center;font-size:.85rem;color:var(--mut);margin-bottom:10px}"
    ".bzdn .on{color:var(--ink);font-weight:700}"
    "@media(max-width:620px){"
    ".bzcard .readout{min-height:3.2em}"
    ".bzcard .bztxt{min-height:3em}"
    ".bzcols.bzcols{gap:5px;height:190px}"
    ".bzdn.bzdn{gap:5px;font-size:.75rem}"
    ".bzcols .bzv{font-size:.72rem}}"
)


def busy_cols_html(day_mean):
    """The days-of-the-week columns, in UTC. BUSY_JS refills the same seven buttons
    on the reader's clock, so the box never changes size and nothing jumps."""
    top = max(day_mean.values(), default=1) or 1
    cols, names = "", ""
    for d in range(7):
        v = day_mean.get(d)
        h = 0 if v is None else round(v / top * 88, 1)
        say = "no data" if v is None else f"{round(v)}%"
        cols += (f'<button class="bzcol" data-d="{d}" aria-label="{DAYS[d]}: {say} of a '
                 f'typical game&rsquo;s busiest hour"><span class="bzv">'
                 f'{"" if v is None else say}</span>'
                 f'<span class="bzbar" style="height:{h}%"></span></button>')
        names += f'<span>{DAYS[d][:3]}</span>'
    return (f'<div class="bzcols" id="bzcols">{cols}</div>'
            f'<div class="bzdn" id="bzdn" aria-hidden="true">{names}</div>')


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
var DM=[],top=0;
for(var d=0;d<7;d++){var s=0,n=0;for(var h=0;h<24;h++)if(L[d][h]!=null){s+=L[d][h];n++}
DM[d]=n>=12?s/n:null;if(DM[d]!=null&&DM[d]>top)top=DM[d]}
var cols=document.querySelectorAll('#bzcols .bzcol'),dn=document.querySelectorAll('#bzdn span');
Array.prototype.forEach.call(cols,function(c,i){var v=DM[i];
c.querySelector('.bzv').textContent=v==null?'':pc(v);
c.querySelector('.bzbar').style.height=(v==null||!top?0:v/top*88)+'%';
c.setAttribute('aria-label',DAY[i]+': '+(v==null?'no data':pc(v)+' of a typical game’s busiest hour'));
c.onclick=function(){day(i);var g=$('bzdaycard');if(g&&g.scrollIntoView&&innerWidth<900)g.scrollIntoView({behavior:'smooth',block:'start'})}});
var bi=null,qi=null;for(var i=0;i<7;i++){if(DM[i]==null)continue;
if(bi==null||DM[i]>DM[bi])bi=i;if(qi==null||DM[i]<DM[qi])qi=i}
if(bi!=null&&$('bzdays2'))$('bzdays2').innerHTML='Busiest day: <b>'+DAY[bi]+'</b>. Quietest: <b>'+DAY[qi]+'</b>.';

/* One day at a time, on the week's own range so the seven days stay comparable. */
var R=graphRange(B),put=null;
function day(d,h){
Array.prototype.forEach.call(document.querySelectorAll('#bzdays button'),function(b){
b.setAttribute('aria-pressed',+b.dataset.d===d)});
Array.prototype.forEach.call(cols,function(c,i){c.classList.toggle('on',i===d)});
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
