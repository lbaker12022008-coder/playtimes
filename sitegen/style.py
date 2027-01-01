# Part of build_site.py: The colours (LIGHT, DARK) and the whole stylesheet (CSS).
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# The dark palette, written once and used twice below: once for people whose device
# is set to dark, and once for people who pressed the theme button themselves.
# Colours: the owner's black and neon purple palette. Dark mode is it exactly,
# as supplied: background #0A0A0F, cards #171521, accent #A855F7, secondary
# #C084FC, text #F5F3FF. Light mode is the same idea turned over, so the toggle
# still works: #0A0A0F ink on a faintly purple near-white. Every pair was
# measured against the surface it sits on, not guessed, and all body text clears
# the 4.5 it needs.
#   --acc2 is the supplied secondary, a lighter purple, and it is DECORATIVE:
#   gradients and the edge of a soon-starting event. It is not a data colour.
#   --alt is the data colour, a cyan, and it is a different hue ON PURPOSE. It
#   draws the second game on /compare, the second set of bars in the hourly
#   chart and the spike dots on the 45-day line, so it has to be tellable from
#   --acc at a glance. Two purples would make those unreadable, which is exactly
#   why the second series cannot just be the supplied secondary.
#   --btnink is the text on a filled accent button: white in light mode, near
#   black in dark, because white on #A855F7 only reaches 3.96.
#   --l1..--l5 are the heatmap, and they now mean crowding rather than depth:
#   green is quiet, amber is middling, red is busy. Hue alone would not be enough
#   (red-green colourblindness is common, and much of this audience is children),
#   so the perceived lightness ALSO falls in even 7-point steps, L* 88 81 74 67 60.
#   That keeps the bands tellable apart in greyscale. Keep both properties if you
#   ever retune them: scratch a hue and you must re-check the lightness as well.
DARK = """--bg:#0A0A0F;--card:rgba(23,21,33,.82);--solid:#171521;--ink:#F5F3FF;--mut:#A09AB5;--line:#2A2735;
--acc:#A855F7;--acc2:#C084FC;--alt:#22D3EE;--sky:#E9D5FF;--glass:rgba(10,10,15,.86);--btnink:#0A0A0F;
--sh:0 1px 2px rgba(0,0,0,.5),0 10px 30px rgba(0,0,0,.62);
--up:#34D399;--down:#FF7A8A;--soft:#150F24;--favbg:#241739;--favink:#D8B4FE;
--shade:rgba(255,255,255,.06);--bannerop:.3;--glowa:.5"""

# The light palette, named for the same reason DARK is: the admin dashboard is
# served by the worker rather than written here, and theme.js hands it both of
# these so a colour changed here reaches the dashboard too.
LIGHT = """--bg:#F6F4FB;--card:rgba(255,255,255,.8);--solid:#fff;--ink:#0A0A0F;--mut:#595068;
--line:#DDD6E8;--acc:#7E22CE;--acc2:#9333EA;--alt:#0E7490;--sky:#E9D5FF;--btnink:#fff;
--glass:rgba(246,244,251,.86);--sh:0 1px 2px rgba(10,10,15,.07),0 10px 30px rgba(10,10,15,.11);
--l1:#A8EBCB;--l2:#A4D967;--l3:#EEA830;--l4:#EC8A58;--l5:#E26D68;--up:#047857;--down:#B3203F;
--soft:#F3E8FF;--favbg:#F3E8FF;--favink:#6B21A8;--shade:rgba(10,10,15,.05);--bannerop:.14;
--glowh:272;--glowa:.32"""


CSS = """:root{__LIGHT__}
/* The light a control wears when it is pointed at: a ring that follows its border
   and a short glow beyond it. It lived on .chip,.pills a and nowhere else, so every
   other box-shadow:var(--rim) in this sheet - the bells, the notification switches -
   resolved to an invalid value and drew NOTHING, which is not a thing you notice
   unless you measure it. On :root it reaches every control, and it still reads off
   --glowh and --glowa, so it stays in step with the tiles in both themes. */
:root{--rim:0 0 0 1px hsl(var(--glowh) 92% 62%/.5),0 0 12px hsl(var(--glowh) 92% 62%/var(--glowa))}
/* Widths only apply once there is room for them. Below 900px every card is full
   width again, because two columns of this on a phone is unreadable. */
@media(min-width:900px){
.bento{gap:18px;margin-top:-30px}   /* pulls the first row up under the heading panel */
.lstack{gap:18px}                   /* must match .bento's gap, or the column looks loose */
.bento>.sp4{grid-column:span 4}.bento>.sp5{grid-column:span 5}
.bento>.sp6{grid-column:span 6}.bento>.sp7{grid-column:span 7}.bento>.sp8{grid-column:span 8}
/* The week grid gets a lot wider on a wide page, so the squares grow with it rather
   than stretching into letterboxes, and it stops short of the full width. */
.hm{max-width:1120px;margin-left:auto;margin-right:auto}
.hm .c{height:32px}
/* The magnifier goes back in the bar once there is room for it, and the panel
   then drops its own search row so the same control is not offered twice. */
.iconb.deskonly{display:grid}
.dtop .drow[data-search]{display:none}
/* The three ways in appear in the bar here. They used to be hidden out of the
   panel at this width by three identical copies of a `.dtop .hnavrow` rule, all
   in this one block; the rows are gone from the panel at every width now, so the
   rule has nothing left to hide.
   `.hdr .hnav`, not `.hnav`: the base `.hnav{display:none}` is a one-class rule
   written further down the sheet, a media query adds no specificity, and a plain
   `.hnav` here simply lost to it - the bar stayed empty at every width. Same trap
   as `.hdr .nots`, `.acct .acctb` and `.shell>.w` before it. */
.hdr .hnav{display:block}
/* From 900px the bar carries the name, the bell and the magnifier, so the panel
   stops offering the same two things a second time.
   Written `.hdr .nots`, not `.nots`: the base `.nots,.acctbar{display:none}` is a
   one-class rule written FURTHER DOWN this stylesheet, and a media query adds no
   specificity at all, so a single class here simply loses to it and the bar stays
   empty at every width. Same trap as .w vs .shell>*, and .acctb vs .iconb. */
.hdr .nots,.hdr .acctbar{display:block}
.hdr .nots:empty,.hdr .acctbar:empty{display:none}
.notsrow{display:none}
/* The name is in the bar here and its own menu holds Sign out, so the panel stops
   offering the same person a second time. `.dtop .acct`, not `.acct`: the base
   rule is display:flex, one class, written further down - the same trap again.
   THIS RULE DEPENDS ON THE BAR OFFERING SIGN-IN. For a few hours on 17 Nov 2026
   the pill was drawn only for somebody already signed in, and hiding this block
   left a signed-out visitor on a computer with no way to sign in anywhere on the
   site - the page looked perfectly normal, there was simply nothing there. If the
   signed-out pill is ever taken out of the bar, this has to go back to hiding only
   the signed-in half. acct.js walks all three states at ten widths and is what
   caught it. */
.dtop .acct{display:none}
}
/* Follow the device unless the visitor picked a theme themselves. */
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){__DARK__}}
:root[data-theme=dark]{__DARK__}
*{box-sizing:border-box}
body{margin:0;position:relative;background:var(--bg);color:var(--ink);font:18px/1.6 ui-rounded,"SF Pro Rounded",Nunito,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%;overflow-wrap:break-word;overflow-x:clip}
/* overflow-wrap stops one long word dragging the page wider than the phone. The
   text is not ours: creators paste group links into a game's description, and a
   61-character URL is about 430px, which is wider than a card on any phone.
   overflow-x:clip is the net under all of this, in case something new overflows
   one day. It must be clip and not hidden: hidden makes the body a scrolling box,
   which would stop the sticky header sticking. */
/* The game's own artwork, faded out behind the top of the page. Decorative only:
   it sits under everything and fades into the page colour, so text stays readable
   in both themes. The sticky header is see-through, so it picks the colour up too. */
.banner{position:absolute;top:0;left:0;right:0;height:360px;z-index:0;overflow:hidden;pointer-events:none}
.banner img{width:100%;height:100%;object-fit:cover;object-position:center 32%;
filter:blur(7px) saturate(1.2);transform:scale(1.1);opacity:var(--bannerop)}
.banner::after{content:"";position:absolute;inset:0;
background:linear-gradient(to bottom,transparent 0,transparent 32%,var(--bg) 97%)}
.shell{position:relative;z-index:1}   /* keep the page content above the artwork */
/* width:100% is not spare. .w is a grid item with auto side margins, and an item
   with auto margins is not stretched to its track - it is sized to its contents
   and centred in whatever is left. So a page whose contents happened to be narrow
   drew a narrow column and centred that: /popular came out 1024px wide and
   /trending 1001px inside the same 1400px band, each centred on its own, so
   every one of them started at a different distance from the logo (475px, 464px,
   446px, 404px at 1920px). Asking for the full width and capping it with max-width
   makes every page the same width and lines them all up under the header. */
.w{width:100%;max-width:min(820px,100%);margin:0 auto;padding:8px 16px 56px}
.w.wide{max-width:min(1200px,100%)}
/* The page sits in the middle with a column either side kept for ads, the way most
   game-value sites lay out. The side columns only appear on wide screens, and only
   when there is something to put in them. */
.shell{display:grid;grid-template-columns:minmax(0,1fr);justify-content:center}
/* A grid item defaults to min-width:auto, which means it refuses to shrink below
   the widest thing inside it. On a phone that let one wide child drag .w to 1094px
   inside a 390px track, and every page then scrolled sideways. The track is already
   minmax(0,1fr); this is the other half of the same fix. */
/* max-width is the half that actually does the work. .shell centres its track with
   justify-content, and a grid item in a centred track is allowed to grow past the
   track to fit its contents, so one wide child dragged .w to 1347px inside a 390px
   phone and every page scrolled sideways. min-width:0 alone does not stop that. */
.shell>*{min-width:0;max-width:100%}
/* The way past the bar for somebody using a keyboard. It is the first thing in
   the page and so the first thing Tab reaches, and it sits off-screen until it is
   focused. Measured before adding it: a keyboard user passed 12 to 16 controls -
   the logo, the game picker, eight section links, the search button and the menu -
   on every page of the site before reaching a word of the page itself.
   The header is sticky and about 65px tall, so #content carries the same
   scroll-margin-top the bento cards do, or the jump lands with the first heading
   hidden underneath the bar. */
.skip{position:absolute;left:-9999px;top:0;z-index:40}
.skip:focus{left:8px;top:8px;background:var(--acc);color:var(--btnink);padding:10px 14px;
  border-radius:10px;font-weight:700;text-decoration:none}
#content{scroll-margin-top:78px}
@media(max-width:620px){#content{scroll-margin-top:68px}}
/* ...and that max-width:100% is one class, exactly like a plain .w, so it beat
   .w's own max-width on source order and the reading pages ran the full width of
   the window: Privacy, Terms, About, Events, Compare and Plan measured 1920px
   across on a 1920px screen, flush to the left edge, while the logo above them
   sat 280px in. .w.wide was never affected because two classes outrank one, which
   is why only the reading pages looked wrong. Re-stating both clamps as children
   of .shell gives them the weight to survive, the same trick the wide pages got
   for free. Keep them after .shell>*, and keep the min(...,100%) form. */
.shell>.w{max-width:min(820px,100%)}
.shell>.w.wide{max-width:min(1200px,100%)}
.rail{display:none}
.shell.ads{gap:20px}
/* The rails belong beside the words, not out at the edges of the screen. A 1fr
   middle track eats every spare pixel, so on a 2560px monitor the reading column
   stayed 820px in the middle and the ads sat nearly 700px away from it, reading as
   two stray boxes rather than a page. Capping the middle track at the width the
   page actually uses lets justify-content centre all three together instead.
   minmax rather than a flat width, so a screen between 1480 and 1776px shrinks the
   wide pages instead of scrolling sideways. */
@media(min-width:1380px){.shell.ads{grid-template-columns:168px minmax(0,820px) 168px}
.shell.ads.wideads{grid-template-columns:168px minmax(0,1200px) 168px}
.shell.ads .rail{display:block;position:sticky;top:112px;align-self:start;height:600px;overflow:hidden}}
/* The ad rails used to shrink the bar as well, so the logo kept sitting above the
   first word: 376px (two 168px rails and two 20px gaps) came off the band between
   1380 and 1576px. That is 196px at 1440px - the commonest laptop width there is -
   and it pushed the last two links in the bar off the edge of it. The band holds
   at 1200px now whatever else is on the page. See the note by .hdr .in. */
/* The strip along the bottom only exists at all when ads are switched on, and it is
   the ONLY ad slot a phone or a tablet ever sees: the side rails need 1480px. It used
   to start at 900px, which meant every phone and an iPad held upright showed no ads
   at all - and this audience is overwhelmingly on phones, so that was most of the
   site's income switched off. It is deliberately short at 66px (about a 50px banner
   once the padding and rule are taken off), because a bar on a 844px-tall phone is
   spending screen the visitor came for; the laptop strip keeps its 98px.
   z-index 8 is below the header (9), the scrim (25) and the drawer and search sheet
   (30), so an open menu covers the ad rather than fighting it.
   position:sticky, not fixed: a sticky element still takes its space at the end of
   the page, so the footer is never left permanently hidden underneath it - and a
   fixed one would be trapped by the backdrop-filter above it anyway. */
/* The bar across the bottom of a phone. Fixed, so it is there wherever the page
   has been scrolled to - the point of it is that a thumb reaches the bottom of a
   phone and not the top corner.
   z-index 9 matches the header: above the page and above the bottom ad strip (8),
   below the scrim (25) and the drawer and sheet (30), so an open menu still covers
   it. The ad strip is pushed up by exactly this bar's height rather than being
   covered, and .shell gets the same padding so the footer is not hidden under it
   either - the two were the things that broke when this was first tried. */
/* The three ways in, as buttons across the homepage, under the search box. They
   are in the bar across the top on a computer and there is no room for them there
   on a phone, so on a phone they come back to the one page everybody starts on.
   The base rule and the media query are written NEXT TO EACH OTHER on purpose:
   both are one class, a media query adds no specificity, and source order is all
   that decides it - the trap this stylesheet keeps setting. */
.homenav{display:none}
@media(max-width:899px){.homenav{display:grid;
grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0 2px}}
.homenav a{display:flex;align-items:center;justify-content:center;text-align:center;
min-height:46px;padding:9px 6px;border:1px solid var(--line);border-radius:12px;
background:var(--card);color:var(--ink);text-decoration:none;font-weight:700;
font-size:.9rem;line-height:1.2}
.homenav a:hover,.homenav a:focus-visible{border-color:var(--acc);box-shadow:var(--rim)}
.homenav a.on{border-color:var(--acc);color:var(--acc)}
/* The homepage's latest-updates row shows four on a phone, not six. Measured on
   2 Dec 2026: six pushed "All games" from 499px down to 1319px on a 390px phone,
   a whole screen further for somebody who came to browse. An id, so it outranks
   the one-class grid rules whatever their order. The two hidden tiles stay in the
   page, so their links still count for a search engine. */
@media(max-width:620px){#latestupd li:nth-child(n+5),#bigupd li:nth-child(n+5),#bigevt li:nth-child(n+5){display:none}}
.card.answer{margin:0 0 18px}.card.answer p{margin:0 0 8px}.card.answer p:last-child{margin:0}

.tabbar{position:fixed;left:0;right:0;bottom:0;z-index:9;display:grid;
grid-template-columns:repeat(4,minmax(0,1fr));background:var(--glass);
backdrop-filter:saturate(1.4) blur(12px);border-top:1px solid var(--line);
padding-bottom:env(safe-area-inset-bottom)}
.tabbar .tbb{display:flex;flex-direction:column;align-items:center;justify-content:center;
gap:3px;min-height:56px;padding:7px 4px 8px;border:0;background:none;cursor:pointer;
color:var(--mut);font:inherit;font-size:.72rem;font-weight:700;text-decoration:none;
position:relative}
.tabbar .tbb svg{width:21px;height:21px;fill:currentColor}
.tabbar .tbb:hover,.tabbar .tbb:focus-visible{color:var(--ink)}
.tabbar .tbb.on{color:var(--acc)}
/* The same underline the tabs across a game's pages wear, so the two read as one
   idea: here is where you are. */
.tabbar .tbb.on::after{content:'';position:absolute;left:28%;right:28%;top:0;height:3px;
border-radius:0 0 3px 3px;background:hsl(var(--glowh) 92% 72%);
box-shadow:0 0 6px hsl(var(--glowh) 92% 72%/.95),0 0 15px 2px hsl(var(--glowh) 92% 72%/.6)}
@media(min-width:900px){.tabbar{display:none}}
.shell{padding-bottom:62px}
@media(min-width:900px){.shell{padding-bottom:0}}
.railb{display:block;position:sticky;bottom:62px;z-index:8;
padding:6px;text-align:center;height:66px}
@media(min-width:900px){.railb{height:98px;bottom:0}}
/* An ad that did not arrive must not leave a bar across the bottom of every page.
   This is NOT only about the review period. A small site with thin traffic draws
   thin demand, and a slot nobody bid on is ordinary here rather than an edge case.
   (It used to say the cause was non-personalised advertising, which was true while
   the units were tagged as child-directed and stopped being true on 1 Dec 2026 -
   see ad_rail. The behaviour it describes is unchanged either way.)
   Two rules, because there are two ways for nothing to turn up.
   1. AdSense answered and had nothing: it writes data-ad-status="unfilled" on the
      <ins>, and the strip collapses to nothing.
   2. AdSense never answered at all - blocked, offline, or the site not approved
      yet - and no attribute is ever written. So the glass, the blur and the
      border are NOT on .railb itself; they arrive only once a unit says it is
      filled. Anything else is invisible empty space, which is what the side
      rails already are, rather than a grey bar reading as a broken page.
   The strip must keep its size and stay in the layout until then: AdSense
   measures the box to choose an ad, and a box hidden before the ad loads
   measures zero and is never filled at all.
   Specificity: :has() carries its argument's weight, so these beat the plain
   .railb rules above wherever they sit - the one place in this stylesheet a
   later single-class rule does not win. */
.railb:has(>ins[data-ad-status="filled"]){background:var(--glass);
backdrop-filter:blur(10px);border-top:1px solid var(--line)}
.railb:has(>ins[data-ad-status="unfilled"]){display:none}
/* A preview or an un-approved build draws the dashed placeholder instead of an
   <ins>, and that still wants the bar behind it so the shape is visible. */
.railb:has(>.adbox){background:var(--glass);backdrop-filter:blur(10px);
border-top:1px solid var(--line)}
.adbox{width:100%;height:100%;border:1px dashed var(--line);border-radius:12px;color:var(--mut);
display:grid;place-items:center;font-size:.8rem;background:var(--shade);text-align:center;padding:8px}
a{color:var(--acc)}
h1{font-size:clamp(1.7rem,5vw,2.5rem);line-height:1.15;margin:.4em 0 .3em;letter-spacing:-.02em}
h2{font-size:1.15rem;margin:0 0 6px}
h3{font-size:1rem;margin:1.3em 0 .2em}
.lede{font-size:1.05rem;color:var(--mut);margin:.2em 0 1em}
.card,.ghead>div{min-width:0}
.card{background:var(--card);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border:1px solid var(--line);border-radius:18px;padding:18px 20px;margin:16px 0;box-shadow:var(--sh)}
/* The description drawer under the game heading. Its arrow is drawn with two
   borders rather than loaded as a picture, and turns over when the drawer opens. */
.gdesc{position:relative;z-index:2;background:var(--card);backdrop-filter:blur(10px);
-webkit-backdrop-filter:blur(10px);border:1px solid var(--line);border-radius:16px;
box-shadow:var(--sh);margin:0 0 14px}
.gdesc>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:10px;padding:13px 18px}
.gdesc>summary::-webkit-details-marker{display:none}
.gdesc>summary h2{margin:0;font-size:1.03rem}
.gdesc>summary:hover h2,.gdesc[open]>summary h2{color:var(--acc)}
.gdesc>summary::after{content:"";margin-left:auto;flex:none;width:9px;height:9px;
border-right:2.5px solid var(--acc);border-bottom:2.5px solid var(--acc);
transform:translateY(-3px) rotate(45deg);transition:transform .2s}
.gdesc[open]>summary::after{transform:translateY(2px) rotate(225deg)}
.gdesc-in{padding:0 18px 16px}
.gdesc-in>:first-child{margin-top:0}
/* ---- Bento: a page as a grid, not one tall column ---------------------------
   A game page has a dozen sections. Stacked one per row, the last of them is a very
   long way down. Laid out two and three across, a visitor sees several at once.
   Each card keeps its place in the HTML and only its WIDTH changes, so the reading
   order, screen readers and check_seo.py all see exactly what they saw before: the
   grid never reorders anything, which is why there is no grid-auto-flow:dense here.
   Cards keep their own height (align-items:start) rather than stretching to match the
   tallest in the row. What goes in them varies far too much for that: a game with no
   events sits next to a long FAQ, a 7-row table next to a 24-row one, and stretching
   turns the short one into a mostly empty box. The even gaps hold the grid together. */
.bento{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:14px;margin:0 0 16px;align-items:start}
/* min-width:0 matters: a grid item defaults to min-width:auto, so one wide table
   or long word inside a card could otherwise force the whole grid wider. */
/* scroll-margin-top keeps a jumped-to heading clear of the sticky header,
   which is about 65px tall here and 57px on a phone. */
.bento>*{grid-column:1/-1;margin:0;min-width:0;scroll-margin-top:78px}   /* full width by default; the grid owns the spacing */
/* Two short cards sharing one column, so the tall card beside them has something
   to sit against. The grid cannot do this by itself: its rows are rigid, so a card
   shorter than the one next to it simply leaves the space under it empty - "The
   short answer" is 239px tall and "Plan my session" is 735px, which left a 496px
   hole on every game page. A nested column is used rather than grid-row:span 2
   because spanning splits the slack evenly between the rows, which would open an
   arbitrary gap BETWEEN the two cards instead of closing it. Its gap has to be
   kept level with the bento's own, both here and in the wide block above. */
.lstack{display:flex;flex-direction:column;gap:14px}
.lstack>.card{margin:0;min-width:0;scroll-margin-top:78px}
.mut{color:var(--mut)}.small{font-size:.9rem}
.up{color:var(--up)}.down{color:var(--down)}
.wrap{overflow-x:auto}
button,.btn,.chip,select{font:inherit}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.ans p{margin:.35em 0;font-size:1.1rem}
/* The twelve-hour answer on /plan is drawn by script once data.json has come
   down, and it is about 790px tall on a phone and 770 on a computer - measured
   at 320, 390, 620, 900, 1280 and 1920. Holding that space open from the start
   is what keeps the cards under it still: without it the page drew short and
   everything below jumped a screen when the data landed, which measured 0.70 of
   layout shift against Google's limit of 0.1. It is min-height, so the answer
   is free to be taller. */
#out{min-height:760px}
@media(max-width:620px){#out{min-height:800px}}
/* The how-much-it-matters line sits under the busiest and quietest hours and is
   a remark on them rather than a third fact of the same weight, so it is smaller
   and muted. Two classes, because .ans p above is one and so is anything later
   that might claim a plain .swing. */
.ans p.swing{font-size:.95rem;color:var(--mut);margin-top:.6em}

/* top bar, with the sections across the top */
.hdr{position:sticky;top:0;z-index:9;background:var(--glass);backdrop-filter:saturate(1.4) blur(12px);border-bottom:1px solid var(--line);margin-bottom:6px}
/* One slim bar, about 52px tall, holding four things. */
.hdr .in{max-width:min(1200px,100%);margin:0 auto;padding:7px 16px}
/* 16px, not 20px, because .w uses 16px: the logo is meant to start exactly where
   the words below it start, and the phone block already pairs them at 14px. */
/* The band is the SAME on every page, and that is the point of it. It used to
   follow the column underneath - 820px on a reading page so the logo sat exactly
   above the first word - which meant that clicking Events, Compare or Plan in the
   bar shrank the bar itself by 244px, slid the logo 122px to the right and squeezed
   the eight links into a scrolling strip. A cap being respected, and it read as the
   page breaking. The logo now sits left of the words on a reading page, which is
   what most sites do and what nobody notices, and the bar never changes shape. */
/* The spacing of the bar, in one place (19 Nov 2026, owner's call: "the spacing
   is off, some things are really close to each other"). It had grown four
   different gaps with no system behind them - 12px after the logo, 16px before
   the sections, 24px after them and 12px between the controls at the right end -
   so a row of 42px squares 12px apart read as neither a group nor four separate
   buttons. It is three groups now, and the gaps say so:
     8px   INSIDE a group - the bell, the magnifier and the three lines
     14px  between the person and those tools
     18px  between groups - the logo, the game picker, the sections
     16px  to the edge of the bar, which is what the page below it uses
   The 8px base is the smallest of them and every wider gap is a margin added on
   top, so a new control dropped into the bar joins the tools group by default. */
.hrow{display:flex;align-items:center;gap:8px}
/* The same shape as the tabs across a game's pages, because they do the same job:
   here is where you are, here is what else there is. Hidden below 900px, where the
   bar has room for the logo, the game picker and two buttons and nothing else -
   the panel behind the three lines carries the same three links at that width, the
   trick the search magnifier and the bell already use. */
/* min-width:0 and the overflow are the net under all of this: .hnav is a flex item
   in a nowrap row, and a flex item is sized to its contents unless told it may
   shrink - so a link too many pushed the whole bar wider than the phone it was on.
   It can scroll inside itself now and the page never moves. */
/* flex:0 0 auto - the sections do not shrink. They used to (0 1 auto), which is
   what let a long name squeeze them; the overflow is kept as a last net rather
   than as the usual case. */
.hnav{display:none;margin-left:10px;white-space:nowrap;min-width:0;flex:0 0 auto;
overflow-x:auto;scrollbar-width:none}
.hnav::-webkit-scrollbar{display:none}
/* Three links at 900px, all eight once there is room for them. Eight at 900 was
   measured dragging a 900px window sideways; the panel keeps the other five until
   the bar can really hold them. */
.hnav a.more{display:none}
@media(min-width:1200px){.hdr .hnav a.more{display:inline-block}}
/* 11px and .9rem are measured, not chosen: at 12px and .93rem the eight links came
   to 606px and the bar could spare 595 with somebody signed in, so Plan sat over the
   edge and the whole strip scrolled. */
.hnav a{display:inline-block;margin:0 11px 0 0;padding:6px 1px 7px;color:var(--mut);
text-decoration:none;font-weight:700;font-size:.9rem;position:relative}
.hnav a:hover,.hnav a:focus-visible{color:var(--ink)}
.hnav a.on{color:var(--ink)}
/* Half the height and about a third of the glow of the one on a game's tabs. The
   same mark at the same size among eight small links read as a highlighter pen. */
.hnav a.on::after{content:'';position:absolute;left:1px;right:1px;bottom:1px;height:2px;
border-radius:2px;background:hsl(var(--glowh) 92% 72%);
box-shadow:0 0 4px hsl(var(--glowh) 92% 72%/.8),0 0 8px hsl(var(--glowh) 92% 72%/.4)}
.hrow .gap{flex:1 1 auto}
/* The account lives in the bar, beside the search, rather than inside the panel
   behind the three lines: it is the one control that says something about the
   person rather than about the page, and buried in a menu nobody found it.
   Signed out it is a round button that leads to Roblox; signed in, the person's
   own picture takes its place and their name and Sign out move into a small menu
   underneath - the bar has room for a face, not for a name and a verb.
   From 900px up both forms widen into a pill and say what they are, because an
   unlabelled glyph is the one kind of button up here whose meaning cannot be
   guessed, which is why the bell is the only thing in the bar that is new: it is
   drawn for signed-in people, who have already met notifications on a game page.
   :empty is what keeps the bar tidy when the Roblox keys are missing - ptPaint()
   writes nothing at all then, and an empty div would hold a gap open. */
/* THE ACCOUNT IS IN THE PANEL, NOT THE BAR. It was moved into the bar in Nov 2026
   on the grounds that a face is easier to find than a menu item, and moved back out
   in Nov 2026 when the owner wanted the bar down to icons so the notification bell
   could live there. The name and Sign out were already in a menu hanging off the
   bar, so this is the same two things in a place with room for them.
   :empty is what keeps the panel tidy when the Roblox keys are missing - ptPaint()
   writes nothing at all then, and an empty div would hold a gap open. */
.acct{display:flex;flex-direction:column;gap:2px;margin-bottom:8px;padding-bottom:8px;
border-bottom:1px solid var(--line)}
.acct:empty{display:none}
.acct form{margin:0}
.acct .drow,.dtop a.drow{text-decoration:none}
.acct svg{width:18px;height:18px;flex:none;fill:currentColor}
/* The account row in the panel, on a phone: the name, and Sign out folded inside.
   The arrow is two borders rather than a picture, the way .gdesc and .howto do it. */
.apop{margin:0}
.apop>summary{cursor:pointer;list-style:none}
.apop>summary::-webkit-details-marker{display:none}
.apop>summary::after{content:"";margin-left:auto;flex:none;width:8px;height:8px;
border-right:2px solid var(--mut);border-bottom:2px solid var(--mut);
transform:translateY(-2px) rotate(45deg);transition:transform .2s}
.apop[open]>summary::after{transform:translateY(2px) rotate(225deg)}
.aname{font-weight:700;min-width:0;overflow:hidden;text-overflow:ellipsis;
white-space:nowrap}
.asub2{display:block;padding:2px 13px 7px;color:var(--mut);font-size:.78rem;
font-style:normal}
.apop form{margin:0}
/* Width and height are on the tag too, so the panel does not jump when the picture
   arrives. flex:0 0 auto stops a long display name squeezing it. */
.acct .pfp{width:34px;height:34px;border-radius:50%;flex:0 0 auto;object-fit:cover;
border:1px solid var(--line);background:var(--shade)}

/* The notification bell, at the right end of the bar, and the list it opens.
   Drawn only for somebody signed in: notifications are only offered to signed-in
   people, so for anybody else there is nothing it could ever list. */
/* Both of these are computer-only. Written as display:none first and turned on
   inside the 900px block, the same way .deskonly works, so the phone case is the
   default and a new width cannot accidentally reveal them. */
.nots,.acctbar{display:none;flex:none}
/* A long Roblox display name made the pill 182px instead of 94px and pushed
   Compare and Plan off the end of the bar - at EVERY width, 1920px included,
   because the band is capped at 1200px however wide the screen is. The bar is
   navigation first, so the sections hold their width (.hnav is flex:0 0 auto
   below) and the NAME gives way instead: min-width:0 all the way down to .albl,
   which already has the ellipsis. The whole name is still one press away, written
   across the button the menu hangs from. */
/* 14px, so the person is not jammed against the sections on a narrow window.
   This is the only extra margin left at this end of the bar: the four controls
   themselves are evenly spaced on .hrow's own 8px. */
.acctbar{flex:0 1 auto;min-width:0;margin-left:14px}
/* The bell used to carry a further 6px, to hold the tools off the account at 14
   while they sat at 8 from each other - which was right while the account was a
   pill with a name across it and a different shape from everything beside it.
   Signed in it is now the same 42px square as the bell, the magnifier and the
   three lines, and one wider gap among four identical squares reads as a mistake
   rather than as a grouping. They are all 8px apart. The signed-out button still
   carries its words, but it is the same height and corner radius and sits in the
   same place, so an even row is right there too. */
.acctb{display:flex;align-items:center;gap:8px;max-width:210px;min-width:0;height:42px;
padding:0 13px;border:1px solid var(--line);border-radius:12px;background:var(--card);
color:var(--ink);font:inherit;font-weight:700;cursor:pointer}
.acctb:hover,.acctb:focus-visible{border-color:var(--acc)}
/* Signed out this is an <a>, not a <button>, and it keeps its words: a lone
   person-glyph with no label is not an invitation to sign in. Signed in it is the
   picture alone, the same 42px square as the bell, the magnifier and the three
   lines beside it - four squares in a row rather than three and a pill. Two
   classes, because .acctb above and .iconb further down are both one class and a
   later one-class rule would win. */
.acctb{text-decoration:none}
.acctbar .acctb.onlypic{width:42px;padding:0;gap:0;justify-content:center}
.acctbar .acctb.onlypic .pfp{width:30px;height:30px}
.acctb svg{width:18px;height:18px;flex:none;fill:currentColor}
.acctbar .pfp{width:26px;height:26px;border-radius:50%;flex:0 0 auto;object-fit:cover;
border:1px solid var(--line);background:var(--shade)}
.albl{max-width:128px;min-width:0;flex:0 1 auto;overflow:hidden;
text-overflow:ellipsis;white-space:nowrap;font-size:.9rem}
/* The menu under the name in the bar (17 Nov 2026). It holds what the panel used to
   hold for a signed-in person on a computer - who you are and the way out - so the
   panel drops its own copy from 900px up and there is still only ever one of each.
   Below 900px there is no name in the bar, so the panel keeps it and this is never
   drawn.
   It is written OUTSIDE <header> with the drawer and the sheet, and for the same
   reason: .hdr has backdrop-filter, which makes the header the containing block for
   anything position:fixed inside it. Script puts it under the pill. */
.amenu{position:fixed;z-index:30;width:218px;max-width:calc(100vw - 24px);padding:6px;
background:var(--solid);border:1px solid var(--line);border-radius:14px;
box-shadow:var(--sh);animation:dropin .15s ease both}
.amenu[hidden]{display:none}
.amenu .asub{display:block;padding:8px 12px 9px;margin:0 0 4px;color:var(--mut);
font-size:.78rem;border-bottom:1px solid var(--line)}
/* The name, first line of the menu, since the bar no longer carries it. The
   ellipsis is here for the same reason it was on the pill: Roblox display names
   run long, and this box is 218px wide. */
.amenu .aname{display:block;margin-bottom:2px;color:var(--ink);font-size:.95rem;
font-weight:800;font-style:normal;overflow:hidden;text-overflow:ellipsis;
white-space:nowrap}
.amenu form{margin:0}
/* The panel's Notifications row is the other half of the same arrangement: it shows
   on a phone, where the bell is not in the bar, and hides where the bell is. */
.notsrow:empty{display:none}
.notsrow svg{width:18px;height:18px;flex:none;fill:currentColor}
/* One game on /notifications: its name, then its three switches. The switches drop
   onto their own line on a narrow screen rather than squeezing the name out. */
.nlist{list-style:none;margin:0;padding:0}
.nrow{display:flex;align-items:center;gap:10px 14px;flex-wrap:wrap;
padding:12px 0;border-bottom:1px solid var(--line)}
.nrow>a{display:flex;align-items:center;gap:11px;flex:1 1 170px;min-width:0;
text-decoration:none;color:var(--ink)}
.nrow img{width:34px;height:34px;border-radius:9px;flex:none;object-fit:cover}
.nrow>a span{flex:1 1 auto;min-width:0;font-weight:700;
overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* The events tickbox in the notification panel. A real checkbox rather than a third
   pill beside Quiet and Busy: those two are a choice between one and the other, and
   this is an extra on top of whichever was picked. */
/* The numbered steps on /install, each with a screenshot under it. The picture is
   capped well below its own width: these are phone screenshots, tall and narrow, and
   at full size one step would fill the screen and hide the fact that there are four.
   width and height are on the tag so the page does not jump as each one loads. */
.shots{padding-left:22px}
.shots>li{margin:0 0 22px}
.shots>li>p{margin:0 0 10px}
.shots img{display:block;width:100%;max-width:min(270px,100%);height:auto;
border:1px solid var(--line);border-radius:14px;box-shadow:var(--sh)}
/* The computer screenshots are a browser window rather than a phone: landscape, and
   the thing being pointed at is a few pixels of address bar, so 270px would be
   unreadable. Two classes, so it wins over the rule above whatever the order. */
.shots.wide img{max-width:min(520px,100%)}
/* The two-line history chart, and the key under it. The key uses a coloured block
   rather than naming the colours in words: a colour named in text goes stale on the
   next palette change, which the 45-day caption did once already. */
.hist{display:block;width:100%;height:150px;margin:4px 0 2px}
/* A build-time chart that can be dragged (scrub() and SCRUB_JS). The dots are HTML
   rather than SVG circles because these charts stretch to fit with
   preserveAspectRatio none, which would squash a circle into an oval. */
.scrub{position:relative;margin:4px 0 2px;touch-action:pan-y;cursor:crosshair;outline-offset:4px}
/* The verdict sits right on top of this one, so it gets air above it as well as a
   taller box - squeezed between two blocks of text it read as a smudge. */
#dead .scrub{margin:12px 0 4px}
#dead .verdict{margin-top:12px}
.scrub>svg{margin:0}
/* The box that follows the pointer across a chart. Fixed to the window and put on
   <body>, so no card can clip it and no stacking context can bury it. Mouse only:
   under a finger it would be behind the finger, which is why the line of text
   under the chart stays on a phone and this takes its place on a computer. */
.chtip{position:fixed;z-index:40;pointer-events:none;opacity:0;transition:opacity .08s;
background:var(--solid);border:1px solid var(--line);border-radius:12px;
padding:8px 12px;font-size:.88rem;line-height:1.45;box-shadow:var(--sh);
width:max-content;max-width:calc(100vw - 16px)}
.chtip.on{opacity:1}
@media(min-width:900px){.readout.chartout{display:none}}
/* The same glow the HTML cursor dot wears, for the one drawn inside an SVG. */
.graph .lockdot{filter:drop-shadow(0 0 4px hsl(var(--glowh) 92% 66%/.9))}
.scrub .sline{position:absolute;top:0;bottom:0;width:0;border-left:1.5px dashed var(--ink);
pointer-events:none;transform:translateX(-.75px)}
/* Every reading on the line, so the chart shows what it is made of rather than
   only the shape of it. Purple like the line it belongs to, with a thin ring in
   the page's ink so one dot is still tellable from the next where they crowd. */
.scrub .pdot{position:absolute;width:8px;height:8px;border-radius:50%;
border:1.5px solid var(--ink);transform:translate(-50%,-50%);pointer-events:none;
opacity:.95}
/* The one being read is the other way round - ink filled, ringed in the line's own
   colour, with a little glow - so it reads as "this one" and never as another
   point that happens to be bigger. */
.scrub .sdot{position:absolute;width:13px;height:13px;border-radius:50%;
background:var(--ink);border:2.5px solid var(--acc);transform:translate(-50%,-50%);
pointer-events:none;display:none;
box-shadow:0 0 7px hsl(var(--glowh) 92% 66%/.85),0 0 16px hsl(var(--glowh) 92% 66%/.5)}
.scrub.on .sdot{display:block}
.hleg{margin:0 0 6px;font-size:.85rem;line-height:1.6;color:var(--mut)}
.hleg .k{display:inline-block;width:13px;height:3px;border-radius:2px;
margin:0 6px 3px 0;vertical-align:middle}
.hleg .k.acc{background:var(--acc)}
.hleg .k.alt{background:var(--alt)}
.nevt{display:flex;align-items:flex-start;gap:9px;margin:10px 0 2px;
font-size:.9rem;font-weight:600;cursor:pointer;line-height:1.45}
.nevt input{width:18px;height:18px;margin:1px 0 0;flex:none;accent-color:var(--acc);cursor:pointer}
/* The three switches. Each is on or off by itself - they were one Quiet-or-Busy
   choice until 16 Nov 2026, which made two perfectly compatible things exclusive.
   aria-pressed carries the state, so the styling and the screen reader cannot
   disagree about which are on. */
/* A bell sits under the heading of the section it belongs to, or in the row of
   buttons at the top of a game page. Same object in both places. */
.bellb{display:inline-flex;align-items:center;gap:8px;margin:0 0 10px;
padding:8px 15px;border:1px solid var(--line);border-radius:999px;background:var(--card);
color:var(--mut);font:inherit;font-size:.86rem;font-weight:700;cursor:pointer}
.bellb svg{width:15px;height:15px;flex:none;fill:currentColor}
.bellb:hover:not([disabled]),.bellb:focus-visible{color:var(--ink);box-shadow:var(--rim)}
.bellb[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--btnink)}
.bellb[disabled]{opacity:.55;cursor:default}
a.bellb{text-decoration:none}
/* "Next event in 2d 4h 11m" - the one line somebody opening these cards is after. */
.nextline{margin:0 0 10px;font-size:.95rem;font-weight:600}
.nextline:empty{display:none}
.nextline .cd{font-variant-numeric:tabular-nums;color:var(--acc)}
.actions .bellb{margin:0}
/* A bell on a calendar row: smaller than one under a heading, because it is one of
   forty and the row above it is the thing being read. :empty is what keeps a row
   that cannot offer one from holding a gap open - the same trick .acct uses. */
.evt .evbell{display:block}
.evt .evbell .bellb{margin:9px 0 2px;padding:5px 12px;font-size:.78rem}
.evt .evbell .bellb svg{width:13px;height:13px}
#planbell{margin:12px 0 2px}
#planbell:empty{display:none}
.togs{display:flex;gap:7px;flex-wrap:wrap}
.tog{padding:8px 15px;border:1px solid var(--line);border-radius:999px;
background:var(--card);color:var(--mut);font:inherit;font-size:.88rem;font-weight:700;
cursor:pointer}
.tog:hover:not([disabled]),.tog:focus-visible{color:var(--ink);box-shadow:var(--rim)}
.tog[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--btnink)}
.tog[disabled]{opacity:.55;cursor:default}
.saidit{margin:12px 0;padding:11px 13px;border:1px solid var(--line);
border-radius:12px;background:var(--shade);font-size:.92rem}
/* A game that is only on this list because it was saved, so the row reads as an
   offer rather than as something already switched on. */
.svd{display:block;font-style:normal;font-size:.72rem;font-weight:700;
letter-spacing:.04em;text-transform:uppercase;color:var(--mut)}
.logo{display:flex;align-items:center;gap:9px;font-weight:800;font-size:1.35rem;color:var(--ink);text-decoration:none;letter-spacing:-.02em;white-space:nowrap;margin-right:10px}
.logo .mark{width:32px;height:32px;flex:none}
.logo b{background:linear-gradient(95deg,var(--acc),var(--acc2));-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
/* The header is logo, name and game picker on the left, then the account, the
   search magnifier and the three-line button on the right. Light and dark is the
   one control still kept in the panel that button opens; search joins it below
   900px, where the bar has no room to offer both. */
/* the game switcher, top left */
/* The box is ONE size, the size it is when it says "Pick a game", whatever game is
   picked (owner's call, 20 Nov 2026). It used to grow with the name up to 240px,
   and signed in - with the person's name taking room at the other end of the bar -
   the bar squeezed .gpick narrower than the button inside it, so the button spilled
   out over Busy now. A fixed width cannot grow and flex:none stops the bar
   squeezing it; the name ends in an ellipsis inside it instead. 134px is the
   measured "Pick a game" box (133px in WebKit and Chrome) with a pixel spare, so
   those words never get an ellipsis of their own; the phone rule below is 130. */
.gpick{position:relative;min-width:0;flex:none}
.gpick>button{display:flex;align-items:center;gap:8px;width:134px;max-width:134px;min-width:0;padding:8px 13px;border-radius:12px;
border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;font-size:.95rem;font-weight:700}
.gpick>button:hover{border-color:var(--acc)}
.gpick img,.gpick .ph{width:24px;height:24px;border-radius:7px;flex:none;object-fit:cover;background:var(--line);font-size:.8rem}
.gpick .nm{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gpick .caret{color:var(--mut);flex:none;font-size:.7rem}
.gmenu{position:absolute;left:0;top:calc(100% + 6px);min-width:252px;max-width:84vw;background:var(--solid);
border:1px solid var(--line);border-radius:14px;box-shadow:var(--sh);padding:6px;z-index:20}
.gmenu[hidden]{display:none}
.gmenu p{margin:7px 10px 4px;font-size:.74rem;color:var(--mut);text-transform:uppercase;letter-spacing:.05em}
.gmenu a{display:flex;align-items:center;gap:9px;padding:7px 10px;border-radius:10px;text-decoration:none;color:var(--ink);font-size:.92rem}
.gmenu a:hover,.gmenu a:focus-visible{background:var(--shade)}
.gmenu a img,.gmenu a .ph{width:26px;height:26px;border-radius:7px;flex:none;object-fit:cover;background:var(--line);font-size:.9rem}
.gmenu .all{border-top:1px solid var(--line);margin-top:4px;padding-top:9px;font-weight:700;color:var(--acc)}
/* A long name in the list ends in an ellipsis rather than stretching it: sized to
   its longest name the list reached 387px. On a computer it is capped at 300px.
   It was briefly held to the box's own width, but the box is now a fixed 134px
   (see .gpick), which would leave a few letters per name - and an open dropdown
   covering the links beside it is what a dropdown does. Two classes throughout,
   because .gmenu's own rules are one class, and so is the overflow-wrap rule
   further down that would otherwise break a name over two lines instead of
   cutting it. The full name is in the row's title, for a mouse to hover. */
.gpick .gmenu a .nm{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;
white-space:nowrap;overflow-wrap:normal}
@media(min-width:900px){.gpick .gmenu{max-width:300px}}
/* round icon button on the right of the header */
.iconb{display:grid;place-items:center;width:42px;height:42px;flex:none;border-radius:12px;
border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;padding:0}
.iconb:hover{border-color:var(--acc)}
/* The bell is an anchor, so it needs saying that it is not an underlined link. */
.iconb{text-decoration:none}
/* Shown only inside the min-width:900px block near the top of this stylesheet. */
.deskonly{display:none}
.iconb svg{width:19px;height:19px;fill:currentColor}
.themeic .moon{display:none}
:root[data-theme=dark] .themeic .moon{display:block}
:root[data-theme=dark] .themeic .sun{display:none}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]) .themeic .moon{display:block}
:root:not([data-theme=light]) .themeic .sun{display:none}}
/* the side drawer and the search sheet, used on the pages about one game */
/* It drops straight down from the three-line button with a gap at the side and
   rounded corners, rather than sliding in from the edge of the screen as a
   full-height drawer (17 Nov 2026, owner's call, after demand.gg). top clears the
   bar - about 65px, 57px on a phone - and max-height keeps a long list scrolling
   inside the card instead of running off the bottom of the window. */
/* top/right here are only a sane starting point: script places the card under the
   three-line button before it is ever shown, because the bar's band is capped and
   centred and the button is not at the window edge on a wide screen. */
.drawer{position:fixed;top:72px;right:16px;width:262px;max-width:calc(100vw - 32px);
z-index:30;background:var(--solid);border:1px solid var(--line);border-radius:16px;
box-shadow:var(--sh);padding:8px;max-height:calc(100vh - 88px);overflow-y:auto;
animation:dropin .15s ease both}
.drawer[hidden]{display:none}
/* The panel's top section: the controls that are in the header on a wide screen. */
/* The panel never offers search: the bar across the top carries a magnifier from
   900px up, and the bar across the bottom of a phone carries one below that. Two
   buttons for one sheet in one menu is the thing this header keeps avoiding. */
.dtop .drow[data-search]{display:none}
/* Same for the event calendar and Plan a session, which are in that bottom bar -
   but only on a phone, since the bottom bar is not there on a computer. */
@media(max-width:899px){.drawer nav a[data-sec=events],
.drawer nav a[data-sec=plan]{display:none}}
/* The sections leave the panel only once the bar is wide enough to show all of
   them, which is 1200px - not 900, where only the first three fit. */
@media(min-width:1200px){.drawer nav a[data-sec]{display:none}}
.dtop{display:flex;flex-direction:column;gap:2px;margin-bottom:10px;padding-bottom:10px;
border-bottom:1px solid var(--line)}
/* The theme button, under the sections. Its own block so the rule above it stays
   whether or not anything else is in there. */
.dbot{margin-top:10px;padding-top:10px;border-top:1px solid var(--line)}
.dbot .drow{text-decoration:none}
.drow{display:flex;align-items:center;gap:11px;width:100%;padding:11px 13px;border:0;
border-radius:11px;background:none;color:var(--ink);font:inherit;font-weight:600;
text-align:left;cursor:pointer}
.drow:hover,.drow:focus-visible{background:var(--shade)}
.drow svg{width:18px;height:18px;flex:none;fill:currentColor}
.drawer nav{display:flex;flex-direction:column;gap:2px}
.drawer a{padding:11px 13px;border-radius:11px;text-decoration:none;color:var(--ink);font-weight:600}
.drawer a:hover,.drawer a:focus-visible{background:var(--shade)}
.scrim{position:fixed;inset:0;z-index:25}
.scrim[hidden]{display:none}
@keyframes dropin{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
.sheet{position:fixed;inset:0;z-index:30;display:grid;place-items:start center;
padding:76px 16px 16px;background:rgba(0,0,0,.45)}
.sheet[hidden]{display:none}
/* The device sections on /install, collapsed so nobody scrolls past two
   platforms to reach their own. Built like .gdesc: the <h2> stays inside the
   <summary> so the page keeps its headings for search engines and for
   heading-by-heading navigation, and the arrow is two borders rather than a
   picture. */
.howto{background:var(--card);border:1px solid var(--line);border-radius:14px;
margin:0 0 12px}
.howto>summary{cursor:pointer;list-style:none;display:flex;align-items:center;
gap:10px;padding:14px 16px}
.howto>summary::-webkit-details-marker{display:none}
.howto>summary h2{margin:0;font-size:1.05rem}
.howto>summary:hover h2,.howto[open]>summary h2{color:var(--acc)}
.howto>summary::after{content:"";margin-left:auto;flex:none;width:9px;height:9px;
border-right:2.5px solid var(--acc);border-bottom:2.5px solid var(--acc);
transform:translateY(-3px) rotate(45deg);transition:transform .2s}
.howto[open]>summary::after{transform:translateY(2px) rotate(225deg)}
.howto-in{padding:0 16px 14px}
.howto-in>:first-child{margin-top:0}
/* "I have already added it". A <details> rather than a button because it needs no
   JavaScript and so cannot be thrown away when the notifications page redraws. */
.already{margin:12px 0 0;font-size:.9rem}
.already>summary{cursor:pointer;color:var(--acc);font-weight:600;
list-style:none;padding:4px 0}
.already>summary::-webkit-details-marker{display:none}
.already p{margin:8px 0 0;color:var(--mut)}
/* Asked for: a phone or tablet is told how to add it by hand instead. The button
   only ever appeared where the browser had actually offered, so it was never shown
   on an iPhone anyway - this takes it off Android and small tablets. Two parts to
   the selector because .remind is a single class written further down. */
@media(max-width:899px){.doc [data-install]{display:none}}
.phonetip{display:none;margin:9px 0 0;font-size:.82rem;line-height:1.45;
color:var(--mut)}
@media(max-width:899px){.phonetip{display:block}}
.ipop{position:fixed;inset:0;z-index:31;display:grid;place-items:center;padding:16px;
background:rgba(0,0,0,.45)}
.ipop[hidden]{display:none}
/* --solid, not --card: --card is translucent for the glass look, which is right for
   a card sitting on the page and wrong for a popup, where the words behind it showed
   straight through the instructions. */
.ipop .ibox{position:relative;background:var(--solid);border:1px solid var(--line);
border-radius:18px;padding:22px 20px 20px;max-width:min(430px,100%);box-shadow:var(--sh)}
.ipop h2{margin:0 36px 8px 0;font-size:1.15rem}
.ipop ol{margin:12px 0 20px;padding-left:22px}
.ipop ol li{margin:7px 0}
.ipop .ix{position:absolute;top:10px;right:10px;width:34px;height:34px;display:grid;
place-items:center;border-radius:10px;border:1px solid var(--line);background:var(--bg);
color:var(--ink);font-size:1.1rem;line-height:1;cursor:pointer}
.sheetbox{width:min(560px,100%);background:var(--solid);border:1px solid var(--line);
border-radius:16px;box-shadow:var(--sh);padding:12px}
.qout{max-height:50vh;overflow-y:auto;margin-top:8px}
.qout a{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:10px;
text-decoration:none;color:var(--ink)}
.qout a:hover,.qout a:focus-visible{background:var(--shade)}
.qout img,.qout .ph{width:30px;height:30px;border-radius:8px;flex:none;object-fit:cover;background:var(--line)}
.qout p{margin:8px 10px;color:var(--mut);font-size:.9rem}
/* game passes: picture, what it contains, what it costs */
.passes{list-style:none;padding:0;margin:14px 0 6px;display:grid;gap:10px;
grid-template-columns:repeat(auto-fill,minmax(min(290px,100%),1fr))}
.pass{display:flex;gap:12px;padding:11px 13px;border:1px solid var(--line);border-radius:14px;background:var(--shade)}
.pass img,.pass .ph{width:64px;height:64px;flex:none;border-radius:12px;object-fit:cover;
background:var(--line);display:grid;place-items:center;font-weight:800;color:var(--mut);font-size:.95rem}
.pass>div{min-width:0}
.pass b{display:block;line-height:1.25}
.pass p{margin:.3em 0;font-size:.9rem;color:var(--mut);line-height:1.4}
.pass .price{font-weight:700;font-size:.92rem}
.ptag{display:inline-block;font-size:.7rem;font-weight:700;padding:2px 7px;border-radius:999px;
margin:3px 4px 0 0;vertical-align:1px;background:var(--soft);color:var(--acc)}
.ptag.sale{background:#E5AD2A;color:#10131c}
.ptag.cheap{background:var(--sky);color:#10131c}
/* grid or list */
.vtog{display:inline-flex;gap:2px;padding:3px;border:1px solid var(--line);border-radius:11px;background:var(--card)}
.vtog button{display:grid;place-items:center;width:34px;height:30px;border:0;border-radius:8px;background:none;color:var(--mut);cursor:pointer;padding:0}
.vtog button svg{width:16px;height:16px;fill:currentColor}
.vtog button[aria-pressed=true]{background:var(--acc);color:var(--btnink)}
.rowhead{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:24px}
.rowhead h2{margin:0}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
:root[data-view=list] .grid{grid-template-columns:minmax(0,1fr);gap:8px}
:root[data-view=list] .tile{display:flex;align-items:center;gap:14px;padding:8px 12px;background:var(--card);
border:1px solid var(--line);border-radius:13px}
:root[data-view=list] .tile:hover{border-color:var(--acc)}
:root[data-view=list] .thumb{width:52px;height:52px;flex:none;border-radius:10px}
:root[data-view=list] .tile:hover .thumb{transform:none;box-shadow:none}
:root[data-view=list] .ph{font-size:1.4rem}
:root[data-view=list] .tname{-webkit-line-clamp:1;margin:0;flex:1 1 auto;min-width:0}
:root[data-view=list] .tmeta{margin:0;flex:none}
/* A scrolling strip is written as a block with nowrap text, never as a nowrap
   flex row: a nowrap flex container hands its parent the total width of its
   items, so the page grows to fit a strip that was supposed to scroll. */
.drawer a[aria-current=page]{background:var(--soft);color:var(--acc)}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
.pills a{padding:6px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;font-size:.9rem;transition:border-color .12s,box-shadow .18s}
.pills a:hover{border-color:var(--acc)}
.hero h1 em{font-style:normal;background:linear-gradient(95deg,var(--acc),var(--acc2));-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}

/* "what are you looking for?" */
.ask{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(min(215px,100%),1fr));margin:14px 0}
.chip{display:block;width:100%;text-align:left;padding:13px 16px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;box-shadow:var(--sh);transition:transform .12s,border-color .12s,box-shadow .18s}
.chip:hover{transform:translateY(-2px);border-color:var(--acc)}
.chip[aria-pressed=true]{border-color:var(--acc);box-shadow:inset 0 0 0 2px var(--acc)}
.note{border:1px solid var(--acc);border-radius:14px;padding:12px 15px;margin:12px 0;
background:var(--card);font-size:.95rem;line-height:1.5;box-shadow:var(--sh)}
.back{display:inline-flex;align-items:center;gap:6px;margin:4px 0 2px;padding:7px 13px;border-radius:999px;
border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;
font-size:.9rem;font-weight:600}
.back:hover{border-color:var(--acc)}
.chip b{display:block;font-size:1rem}
.chip i{display:block;font-style:normal;font-size:.85rem;color:var(--mut);line-height:1.35}

/* A thin rim of light around the two rows of controls above the games, so they
   answer a hover the way a game tile does without being painted like one.
   Deliberately different from the tile glow on both counts:
   - It is a box-shadow, not a blob behind the control, so the light follows the
     border and stops there. A halo the size of the whole chip read as the chip
     changing colour rather than as it lighting up.
   - Every one of them is the accent. A tile borrows the hue of its own icon
     because it HAS one; a category and a question do not, and a different
     colour per category read as decoration pretending to mean something.
   --glowh is the accent's hue and --glowa the strength, both already tuned per
   theme for the tiles, so this stays in step with them. z-index lifts the one
   being pointed at, or the next pill along paints over its light. */
.chip,.pills a{position:relative;
--rim:0 0 0 1px hsl(var(--glowh) 92% 62%/.5),0 0 12px hsl(var(--glowh) 92% 62%/var(--glowa))}
.chip:hover,.chip:focus-visible,.pills a:hover,.pills a:focus-visible{z-index:1}
.chip:hover,.chip:focus-visible{box-shadow:var(--sh),var(--rim)}
.pills a:hover,.pills a:focus-visible{box-shadow:var(--rim)}
/* The chosen chip is marked by its inset ring and does NOT glow on its own: a
   light that is always on stops reading as a response to anything. It still
   lights up while it is the one being pointed at, which needs a rule of its own
   because [aria-pressed=true] and :hover have equal specificity. */
.chip[aria-pressed=true]:hover,.chip[aria-pressed=true]:focus-visible{
box-shadow:inset 0 0 0 2px var(--acc),var(--rim)}

/* game tiles */
.grid{list-style:none;padding:0;margin:14px 0;overflow-x:clip;overflow-y:visible;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(150px,100%),1fr));gap:22px 14px}
.grid>li{animation:up .45s cubic-bezier(.2,.75,.3,1) both;animation-delay:calc(var(--i,0)*28ms)}
.tile{display:block;text-decoration:none;color:var(--ink);position:relative;isolation:isolate}
.thumb{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover;border-radius:14px;background:var(--line);transition:transform .15s,box-shadow .15s}
.ph{display:grid;place-items:center;font-size:2.6rem;font-weight:800;color:var(--mut)}
.tile:hover .thumb{transform:translateY(-4px) scale(1.015);
box-shadow:0 10px 24px hsl(var(--glow,var(--glowh)) 75% 38%/.45)}
/* The glow behind a tile is that game's own colour. --glow is the hue of its
   picture, worked out while the site is built (roblox_api.fetch_icon_hues) and
   written onto the tile as a single number; a game whose picture has no colour
   in it never gets one, and falls back to --glowh, the site accent's hue. Only
   the hue is stored, because the saturation and lightness are fixed here: left
   to themselves some icons would glow in a muddy brown and others in a glare.
   isolation:isolate keeps the glow inside the tile's own stack, so z-index:-1
   puts it behind the picture and the words without dropping it behind the page.
   The picture itself is not see-through, so a glow the size of the tile would be
   hidden behind it: this one is half as wide again, centred on the picture, and
   holds full strength to 35% of its radius so that what spills past the edge is
   still bright. :hover lifts the whole tile so its glow is not painted under the
   next tile along. */
.tile:hover,.tile:focus-visible{z-index:2}
.tile::before{content:"";position:absolute;left:50%;top:-25%;width:150%;aspect-ratio:1;
transform:translateX(-50%);z-index:-1;pointer-events:none;border-radius:50%;opacity:0;
transition:opacity .22s ease;
background:radial-gradient(closest-side,hsl(var(--glow,var(--glowh)) 92% 62%/var(--glowa)) 35%,transparent)}
.tile:hover::before,.tile:focus-visible::before{opacity:1}
/* In a list a tile is a wide card, so the glow spreads out of the picture on the
   left rather than sitting as a circle on top of the words. */
:root[data-view=list] .tile::before{left:0;top:0;width:100%;height:100%;aspect-ratio:auto;
transform:none;border-radius:13px;
background:radial-gradient(44% 150% at 38px 50%,hsl(var(--glow,var(--glowh)) 92% 62%/var(--glowa)),transparent 74%)}
.tname{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-weight:700;font-size:.95rem;line-height:1.3;margin-top:8px}
.tmeta{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font-size:.82rem;color:var(--mut);margin-top:3px}
.tmeta svg{width:14px;height:14px;vertical-align:-2px;fill:currentColor}

/* charts */
/* The chooser reads as one question with two answers, instead of a label on one
   row and two buttons on another. */
.planpick{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:12px 0 2px}
.planpick .days{margin:0}
#session .cd{font-size:1.5rem}
#session #plantxt{margin:6px 0 2px}
/* The bell is the last thing in this card now, so its margin belongs above it.
   .bellb carries a bottom margin for the bells that sit UNDER a heading, which
   left this one jammed against the sentence and hanging off the bottom. */
#session .bellb{margin:14px 0 2px}
.days{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.days button{font-size:.95rem;padding:6px 14px;min-height:44px;border-radius:999px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}
.days button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--btnink);font-weight:700}
/* Quiet/Busy in Plan my session and the days of the week under the hourly graph are
   the same control, so one rule covers both. The rim follows the border and stops
   there, the way the chips and the category pills do, rather than the tile glow
   that sits behind a whole card. The chosen one keeps its filled accent and only
   gains the glow, so hovering cannot be mistaken for choosing. */
.days button:hover,.days button:focus-visible{border-color:var(--acc);box-shadow:var(--rim)}
.days button:not([aria-pressed=true]):hover,
.days button:not([aria-pressed=true]):focus-visible{color:var(--ink);font-weight:700}
.bars{margin-top:12px}
/* The compare page still puts two games side by side as columns. */
.bars.cols{display:grid;grid-template-columns:repeat(24,1fr);gap:3px;align-items:end;height:170px}
.graph{width:100%;height:auto;display:block;overflow:visible}
.graph{touch-action:pan-y;cursor:crosshair}
.graph .cursor{transition:opacity .12s}
.readout{min-height:1.6em;margin:.2em 0 0;font-size:1.05rem}
/* Roblox text: names, descriptions, event blurbs, game-pass names. Any of it can
   be a pasted link or an unbroken run of characters, so it may break anywhere. */
.desc,.gdesc-in,.evt b,.evt p,.pass b,.pass p,.tname,.qout a,.gmenu a{overflow-wrap:anywhere}
.bar{border-radius:5px 5px 0 0;min-height:4px;transform-origin:bottom;animation:grow .5s cubic-bezier(.2,.8,.3,1) both;animation-delay:calc(var(--i,0)*11ms)}
.bar.b2{opacity:.72}
.axis{display:grid;grid-template-columns:repeat(24,1fr);font-size:.8rem;color:var(--mut);margin-top:4px}
.axis span{grid-column:span 6}
.hm{display:grid;grid-template-columns:44px repeat(24,minmax(0,1fr));gap:2px;font-size:.8rem;color:var(--mut);align-items:center}
.hm .c{height:26px;border-radius:4px}
.hm .now{outline:2px solid #10131c;outline-offset:-1px;box-shadow:inset 0 0 0 4px rgba(255,255,255,.82)}
/* Every square answers when it is pointed at or pressed. The ring is the ACCENT
   and sits outside the square, where .now's is white and inside it - drawn the
   same way the two were indistinguishable on the grid, and "right now" and "the
   one you picked" are different answers to different questions. It is a ring and
   never a fill, so it cannot be mistaken for a sixth band of the traffic light. */
.hm .c[data-d]{cursor:pointer}
/* padding:0 is NOT spare. `.sel` is also the class on every <select> on the site
   (.sel{padding:10px 13px}, further down and one class), and a one-class rule that
   declares something this one does not simply applies - so the square you tapped
   picked up a dropdown's padding and went from 11x17 to 28x22 on a phone. It was
   hidden for as long as the tapped square was scaled up anyway. */
.hm .c.sel{outline:2.5px solid var(--acc);outline-offset:2px;border-radius:5px;padding:0}
.legend{display:flex;align-items:center;gap:4px;font-size:.85rem;color:var(--mut);margin-top:10px;flex-wrap:wrap}
.legend i{width:26px;height:12px;border-radius:3px;display:inline-block}
.spark{width:100%;height:190px;display:block}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(165px,100%),1fr));gap:12px}
.stats b{display:block;font-size:1.5rem}
.key{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:4px}

/* game page */
/* The heading sits on its own glass panel over the game's artwork, and the picture
   lifts out of the top of it, so the page opens with depth instead of two flat things
   stacked. z-index keeps the panel above the cards that tuck up underneath it. */
.ghead{position:relative;z-index:2;display:flex;gap:20px;align-items:center;flex-wrap:wrap;
background:var(--card);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
border:1px solid var(--line);border-radius:20px;box-shadow:var(--sh);padding:20px 22px;margin:48px 0 12px}
.ghead .thumb{width:132px;flex:none;margin-top:-40px;border:3px solid var(--solid);box-shadow:var(--sh)}
.ghead>div{flex:1 1 280px}
.ghead h1{margin:0 0 .2em}.ghead p{margin:.2em 0}
.btn{display:inline-block;background:linear-gradient(95deg,var(--acc),var(--acc2));color:var(--btnink);padding:11px 20px;border-radius:13px;text-decoration:none;font-weight:700;box-shadow:var(--sh)}
/* The three at the top of a game page are one set of buttons and are sized as one.
   Two classes, so this beats the single-class rules for each of them wherever they
   fall in the sheet - including the phone block, which shrinks .btn and .fav by
   different amounts and so would pull them apart again. The transparent border on
   .btn is not spare: a 1px border adds 2px of height, so without it the filled
   button would sit 2px shorter than the two outlined ones. */
.actions .btn,.actions .fav,.actions .bellb{display:inline-flex;align-items:center;
justify-content:center;gap:8px;margin:0;padding:10px 18px;border-radius:13px;
border:1px solid transparent;font-size:.95rem;font-weight:700;line-height:1.3;
min-height:46px}
.actions .fav,.actions .bellb{border-color:var(--line);background:var(--card);color:var(--ink)}
.actions .bellb svg{width:16px;height:16px}
/* A bell's slot holds the bell's space before the bell is drawn. Every bell is
   written into the page EMPTY and filled by PUSH_JS once /api/push/state has
   answered, about a second after the page is on screen - so the row of buttons on
   a game page grew a button and wrapped on a phone, pushing the tabs and the whole
   page down, and every row of the event calendar grew by a button's height. That
   was measured as layout shift of up to 0.11 on the updates pages and 0.15 on
   /events. The slot now draws an invisible copy of the signed-out bell, sized by
   the same rules, and the real one replaces it at the same size. The words are
   bellLabel()'s in PUSH_JS: if one of those changes, change it here too, or the
   slot is the old word's width. The cost is a bell-sized gap where a bell can
   never be drawn (no Roblox keys, or a browser that cannot do push), which on the
   live site is nearly nobody. Not inherited from *{box-sizing}, which does not
   reach a pseudo-element, hence the explicit one. */
[data-bell]:empty::before{content:'Remind me';visibility:hidden;box-sizing:border-box;
display:inline-flex;align-items:center;margin:0 0 10px;padding:8px 15px 8px 38px;
border:1px solid transparent;border-radius:999px;font-size:.86rem;font-weight:700}
[data-bell=all]:empty::before{content:'Notify me'}
[data-bell=events]:empty::before{content:'Remind me before events'}
[data-bell=updates]:empty::before{content:'Remind me about updates'}
[data-bell=plan]:empty::before{content:'Remind me before quiet'}
[data-bell][data-short]:empty::before{content:'Remind me'}
.actions [data-bell]:empty::before{margin:0;padding:10px 18px 10px 42px;border-radius:13px;
font-size:.95rem;line-height:1.3;min-height:46px}
.evt .evbell:empty::before{margin:9px 0 2px;padding:5px 12px 5px 33px;font-size:.78rem}
#session [data-bell]:empty::before{margin:14px 0 2px}
/* /compare draws its answer into #verdict, #nums and the legend once data.json
   is down. They hold their height from the start so the games table under the
   card does not jump when it lands (0.58 of layout shift on a phone before).
   Each figure is the SHORTEST that box was across five pairs of games, the
   longest names and the shortest included, measured at 320, 360, 390, 430,
   620, 768, 900, 1280 and 1920 - the shortest rather than the usual, so no pair
   ever shows a gap it did not have before, and the rest move a line at most.
   min-height, so a longer answer is free to be taller. */
#verdict{margin:14px 0 1em;min-height:86px}
#verdict #load{margin:0}
#nums{min-height:96px}
#cmp .legend{min-height:22px}
@media(max-width:620px){#verdict{min-height:109px}#nums{min-height:88px}}
@media(max-width:420px){#verdict{min-height:136px}#nums{min-height:184px}}
@media(max-width:340px){#verdict{min-height:190px}}
.gcat{margin:8px 0 0;font-size:.92rem}
.gcat a{color:var(--acc);font-weight:600;text-decoration:underline;text-underline-offset:3px}
.actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:10px}
/* The tabs across a game's pages. Written as a BLOCK with nowrap, never a nowrap
   flex row: a nowrap flex container reports the full width of its items as its own
   max-content width and drags its parent out with it, even while it scrolls - which
   is what the category pills did to the homepage on a phone. The rule sits under the
   whole row and the chosen tab covers its own inch of it, so the two must stay on
   the same pixel: hence the -1px bottom margin against the row's 1px border. */
.gtabs{display:block;white-space:nowrap;overflow-x:auto;overflow-y:hidden;
margin:14px 0 0;border-bottom:1px solid var(--line);scrollbar-width:none}
.gtabs::-webkit-scrollbar{display:none}
.gtab{position:relative;display:inline-block;margin:0 20px -1px 0;padding:9px 1px 12px;
color:var(--mut);text-decoration:none;font-weight:700;font-size:.97rem}
.gtab:hover,.gtab:focus-visible{color:var(--ink)}
.gtab.on{color:var(--ink)}
/* hsl off --glowh rather than --acc, because the bar wants to be LIGHTER than the
   accent in both themes - light mode's accent is a deep purple that reads as a
   shadow here, not a glow. --glowh is set in the light palette and never
   overridden, so it is the one hue both themes share. */
/* The glow is thrown UPWARDS, and that is not a style choice - it is the only
   direction anybody can see it. .gtabs scrolls sideways, and a box that scrolls on
   one axis clips the other whatever you write, so every pixel of halo below the
   line is cut off; the game's heading panel sits under the row as well, above it
   in the stacking order, so it would cover that half even unclipped. Measured on a
   real page before this: the column of pixels under the line went straight from
   the bar to the flat page colour, which is a glow with half of itself missing.
   Offsetting it up puts all of it where it shows. If the row is ever made to not
   scroll, this can go back to an even halo. */
.gtab.on::after{content:'';position:absolute;left:0;right:0;bottom:-1px;height:3px;
border-radius:3px;background:hsl(var(--glowh) 92% 72%);
box-shadow:0 -2px 7px hsl(var(--glowh) 92% 72%/.95),
0 -5px 18px 3px hsl(var(--glowh) 92% 72%/.6)}
.fav{font-weight:700;padding:10px 17px;border-radius:13px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;text-decoration:none}
.fav:hover,.fav:focus-visible{border-color:var(--acc);box-shadow:var(--rim)}
.btn:hover,.btn:focus-visible{box-shadow:var(--sh),var(--rim)}
.fav[aria-pressed=true]{border-color:var(--acc);color:var(--favink);background:var(--favbg)}
.verdict{display:flex;gap:14px;align-items:center;flex-wrap:wrap}
.vbadge{font-size:1.05rem;font-weight:800;padding:8px 16px;border-radius:999px;white-space:nowrap;color:#10131c}
.tbl{width:100%;border-collapse:collapse;font-size:.95rem}
.tbl td,.tbl th{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.tbl td:last-child,.tbl th:last-child{text-align:right;white-space:nowrap}
details summary{cursor:pointer;color:var(--acc);font-weight:700;margin:6px 0}
.desc{white-space:pre-line;margin:.3em 0}
.evt{list-style:none;padding:0;margin:8px 0}
/* "Remind me" is a quiet offer, not a call to action: it sits under the thing it
   is about and only picks up the accent when the pointer is on it. */
/* The day picker: seven boxes that look like the pills elsewhere on the site. The
   real checkbox stays where it is for screen readers and the keyboard and is simply
   not drawn, and the pill beside it follows its state.
   Deliberately "input:checked + span" and not ":has()": a lot of this audience is on
   a handed-down iPad, and :has needs Safari 15.4 while the sibling selector has
   worked for as long as anyone here has been alive. The fieldset stays a block for
   the same sort of reason - a legend inside a flex container lands differently in
   different browsers - and the labels flow as inline blocks instead. */
/* The reminder is its own question, so it is ruled off from the countdown above it
   rather than running on from it. */
/* Kept: the notification panel sits in this same spot under the countdown, where
   the calendar day-picker used to be. */
.rem{border-top:1px solid var(--line);margin-top:18px;padding-top:14px}
.rem>p:first-child{margin:0 0 8px}
.rem .days{margin:0}
.remind{display:inline-flex;align-items:center;gap:6px;margin-top:8px;padding:8px 14px;
font-size:.85rem;font-weight:600;border-radius:999px;border:1px solid var(--line);
background:var(--card);color:var(--mut);cursor:pointer;text-decoration:none;min-height:40px}
.remind:hover{border-color:var(--acc);color:var(--ink)}
.evt li{border-left:3px solid var(--line);padding:2px 0 2px 14px;margin:16px 0}
.evt li.soon{border-left-color:var(--acc2);background:var(--soft);border-radius:0 10px 10px 0;padding:8px 12px 8px 14px}
.evt li.live{border-left-color:var(--up)}
.evt b{display:block}
.evt .d{font-size:.85rem;color:var(--mut)}
.evt .esub{display:block}
.evt .nb{white-space:nowrap}
.evt p{margin:.3em 0;font-size:.95rem;white-space:pre-line}
.habits{margin:10px 0 0;padding-left:20px}
.habits li{margin:.4em 0}
/* The changelog list on /updates/<game>. Every selector is written under .chg
   so it is two classes deep: a bare .cnum or .ctitle would be one class and, in
   this stylesheet, a later one-class rule elsewhere would quietly beat it. */
.chg{list-style:none;padding:0;margin:10px 0}
.chg li{border-top:1px solid var(--line)}
.chg li:last-child{border-bottom:1px solid var(--line)}
.chg summary,.chg .cflat{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;
  padding:9px 2px}
.chg summary{cursor:pointer;color:inherit;font-weight:400;margin:0}
.chg summary:hover{background:var(--soft)}
.chg summary:hover .ctitle,.chg details[open] .ctitle{color:var(--acc)}
/* The little triangle, drawn as two rotated borders the way .gdesc and .howto
   draw theirs - no character and no escape, because this CSS lives inside an
   ordinary Python string and a backslash would be eaten before the browser saw
   it. Giving a <summary> a display of flex REMOVES the browser's own marker, so
   without this the rows look like plain text: the intro promised a triangle and
   nothing on the page was clickable-looking. Caught in a screenshot, not in the
   markup. It leads rather than trails, so on a phone, where the row wraps, it
   stays next to the number instead of stranding itself on a line of its own. */
.chg summary::-webkit-details-marker{display:none}
.chg summary{list-style:none}
.chg summary::before{content:"";flex:none;align-self:center;width:7px;height:7px;
  border-right:2px solid var(--acc);border-bottom:2px solid var(--acc);
  transform:translateX(-1px) rotate(-45deg);transition:transform .2s}
.chg details[open]>summary::before{transform:translateY(-2px) rotate(45deg)}
.chg .cflat{padding-left:19px}
.chg .cnum{color:var(--mut);font-size:.85rem;min-width:2.4em;
  font-variant-numeric:tabular-nums}
.chg .ctitle{flex:1 1 200px;min-width:0;font-weight:600;overflow-wrap:anywhere}
.chg .cdate{color:var(--mut);font-size:.85rem}
.chg p{margin:0 0 10px;padding:0 2px 0 calc(2.4em + 27px);font-size:.95rem;
  color:var(--mut);white-space:pre-line;overflow-wrap:anywhere}
.chg .csub{font-weight:600;color:var(--ink)}
@media(max-width:620px){.chg p{padding-left:2px}}
.cd{font-size:1.4rem;font-weight:800;display:block;margin:.1em 0}
.sel{padding:10px 13px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);max-width:100%}
.two{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr))}
input[type=search]{width:100%;padding:13px 17px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);box-shadow:var(--sh);font:inherit}
.foot{border-top:1px solid var(--line);margin-top:36px;padding-top:12px}
.foot nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:6px}
.doc h2{margin-top:1.4em}.doc ul{padding-left:1.2em}
.none{color:var(--mut)}
/* The breadcrumb trail. Small and muted, so it tells search engines (and anyone
   who landed from Google) where the page sits without shouting. */
.topnav{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:4px 0 2px}
.topnav .back{margin:0}
.crumbs{font-size:.84rem;color:var(--mut);margin:0;display:flex;flex-wrap:wrap;gap:4px 7px;align-items:center;min-width:0}
.crumbs a{color:var(--mut);text-decoration:none;border-bottom:1px solid var(--line)}
.crumbs a:hover{color:var(--acc);border-bottom-color:var(--acc)}
.crumbs span[aria-current]{color:var(--ink);font-weight:600}
/* The facts list under each game's heading. Written into the page by the builder,
   not by the browser, so a search engine reads the numbers without running any code. */
/* Written in the graph itself, so it needs no room under it. */
.gsc{fill:var(--mut);font-size:15px;font-weight:700;opacity:.75}
/* One row per fact: what it is on the left, the number on the right, a hairline
   between. It used to be a grid of auto-fitting columns, each holding a label, a
   number and a note stacked three deep - so at two or three columns wide nothing
   lined up with anything and you could not tell which number belonged to which
   label. A list reads down; that is the whole fix. */
.facts{display:block;margin:12px 0 0}
.facts div{display:flex;justify-content:space-between;align-items:baseline;gap:14px;
padding:9px 0;border-bottom:1px solid var(--line);min-width:0}
.facts div:last-child{border-bottom:0;padding-bottom:0}
.facts dt{font-size:.95rem;color:var(--ink);font-weight:600;min-width:0}
.facts dt span{display:block;font-size:.8rem;color:var(--mut);font-weight:400;margin-top:1px}
.facts dd{margin:0;font-weight:800;font-size:1.12rem;white-space:nowrap;text-align:right}
/* Below 900px the stats card is full width and about a screen tall, so only its
   first three rows show and the rest open behind "More stats". GAME_JS adds .fold,
   so with no script every row simply shows. The base display:none and the media
   query sit together because .fold+.morestats must beat .morestats on weight,
   not on order. From 900px up the card fills its column beside the stack, so
   nothing folds. */
.morestats{display:none}
@media(max-width:899.98px){
.facts.fold:not(.open)>div.x{display:none}
.facts.fold:not(.open)>div:nth-child(3){border-bottom:0;padding-bottom:0}
.facts.fold+.morestats{display:inline-block;margin-top:12px;padding:8px 16px;font:inherit;
font-size:.92rem;font-weight:700;color:var(--acc);background:none;border:1px solid var(--line);
border-radius:999px;cursor:pointer}
}
/* The hour-by-hour table, kept inside a <details> so it does not crowd the page.
   Collapsed text is still read by search engines, and it works with no JavaScript. */
.hourtbl{font-size:.8rem;border-collapse:collapse;min-width:620px}
.hourtbl th,.hourtbl td{padding:3px 5px;border:1px solid var(--line);text-align:right;white-space:nowrap}
.hourtbl th:first-child,.hourtbl td:first-child{text-align:left;font-weight:700}
.hourtbl thead th{color:var(--mut);font-weight:600}
.faq h3{margin:1.1em 0 .1em;font-size:1.02rem}
.faq p{margin:.2em 0 .7em}

/* ---- phones ---------------------------------------------------------------
   Everything above is written as though there is room. A phone has about a
   quarter of the width, so anything that sat side by side stacks up and the page
   becomes a long column of half-empty boxes, which is what made it feel
   cluttered. These rules do not hide anything: they tighten the padding and put
   the rows of buttons back into single rows, so more of the screen is the answer
   the visitor came for. Add new phone rules here rather than in a new block, so
   there is one place to look. */
@media(max-width:620px){
body{font-size:17px}
.w{padding:6px 14px 48px}
.card{padding:14px 15px;margin:12px 0;border-radius:15px}
h2{font-size:1.06rem}
.lede{font-size:1rem}
.rowhead{margin-top:18px}
/* the same four things, a little tighter, so the bar is not a third of the screen */
.hdr .in{padding:8px 14px}
/* The bar is shorter here - about 57px - so the panel starts higher, and its gap
   follows the bar's own 14px padding rather than the 16px a computer uses. */
.drawer{top:63px;right:14px;max-width:calc(100vw - 28px);max-height:calc(100vh - 79px)}
.iconb{width:38px;height:38px}
.hrow{gap:9px}
.logo{font-size:1.2rem;margin-right:0}
.logo .mark{width:29px;height:29px}
.gpick>button{width:130px;max-width:130px;padding:7px 11px}
/* two games across even on the narrowest phone, with less air between them */
.grid{gap:15px 10px;grid-template-columns:repeat(auto-fill,minmax(min(132px,100%),1fr));margin:12px 0}
/* busy / quiet / browsing becomes one row of three. The line under each one goes:
   there is no room for it, and the heading above already asks the question. */
.ask{grid-template-columns:repeat(3,1fr);gap:6px;margin:10px 0}
.chip{padding:9px 7px;text-align:center;border-radius:12px;box-shadow:none}
/* The chips drop their shadow on a phone, so the rim must not quietly hand it
   back on a tap - a tap leaves :hover stuck on in most mobile browsers. */
.chip:hover,.chip:focus-visible{box-shadow:var(--rim)}
.chip i{display:none}
.chip b{font-size:.84rem;line-height:1.25}
/* the categories become one sideways row instead of five stacked ones */
.pills{display:block;white-space:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 -14px;padding:12px 14px}
.pills::-webkit-scrollbar{display:none}
.pills a{display:inline-block;margin-right:8px}
.pills a:last-child{margin-right:0}
.bento>*,.lstack>.card{scroll-margin-top:68px}
/* all seven days fit across, so the chart below does not jump when you change day */
.days{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;margin:10px 0}
.days button{padding:6px 0;font-size:.82rem}
/* ...but Plan my session has two buttons, not seven, and the seven-column grid
   left each of them about 48px wide on a phone - a target smaller than a
   fingertip, carrying a word that did not fit in it. */
/* width:100% is not spare. #planbtns is a grid INSIDE a flex row, and a flex item
   is sized to its contents unless told otherwise - so 1fr resolved to the width of
   the word in the button and the two stayed 43px wide, exactly as before. */
#planbtns{grid-template-columns:1fr 1fr;gap:8px;width:100%;flex:1 1 100%}
#planbtns button{padding:11px 0;font-size:1rem;min-height:48px}
/* the week grid: 24 columns on a phone, so the squares have to be small */
.hm{grid-template-columns:30px repeat(24,minmax(0,1fr));gap:1.5px;font-size:.68rem}
.hm .c{height:17px;border-radius:3px;transition:transform .12s}
/* The square that was tapped is RINGED, not grown (19 Nov 2026, owner's call). It
   used to scale to 2.2 so there was something finger-sized to tap again, and the
   owner would rather the grid held still: a square that jumps out from under the
   finger that pressed it reads as the page moving about. z-index keeps the ring
   above its neighbours, since the squares are only 1.5px apart. Every other square
   stays live - a chart that stops answering because one square is open would be a
   fault, not a feature. */
.hm .c.sel{position:relative;z-index:3;border-radius:4px;
outline:2px solid var(--acc);outline-offset:1px}
.axis{font-size:.72rem}
/* a game's icon beside its name, instead of a 150px square pushing the name down */
.ghead{gap:13px;margin:38px 0 12px;padding:14px 15px;border-radius:16px}
.ghead .thumb{width:72px;border-radius:12px;margin-top:-30px;border-width:2px}
/* On a phone the picture goes on its own line and the words get the full width.
   Beside a 72px picture the text column was about 250px, which broke a heading
   into three lines and the opening paragraph into eleven. */
.ghead>div{flex:1 1 100%}
h1{font-size:1.5rem}
.actions{gap:7px}
.gtab{margin-right:16px;font-size:.92rem}
.btn{padding:10px 16px}
.fav{padding:9px 13px;font-size:.92rem;border-radius:11px}
.stats{gap:9px}
.stats b{font-size:1.3rem}
.foot nav{gap:4px 14px}
/* the trail wraps onto three lines at this width, and Back already covers leaving */
.crumbs{display:none}
}

/* A 320px phone cannot hold the bar at the phone sizes above, and the thing that
   fell off the end was the three-line button - measured 11px of it past the right
   edge of the window on the live site. 14+122(logo)+9+130(picker)+9+38(button)+14
   comes to 336 inside 320. The picker is left alone on purpose: it was fixed at one
   width on 20 Nov 2026 so "Pick a game" never gets an ellipsis of its own, and the
   brand is the one thing here that can give up a few pixels without losing anything
   it has to say. Written AFTER the 620px block, because both are one class and a
   media query adds no specificity - source order is all that decides it, the trap
   this stylesheet keeps setting.
   320px is the narrowest screen the site is measured at, so this is the floor
   rather than a width nobody has. */
@media(max-width:360px){
.hdr .in{padding:8px 10px}
.hrow{gap:7px}
.logo{font-size:1.05rem;gap:7px}
.logo .mark{width:26px;height:26px}
}

/* the gentle opening effects */
@keyframes up{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleY(.02)}to{transform:scaleY(1)}}
@keyframes fade{from{opacity:0}to{opacity:1}}
.rise{animation:up .5s cubic-bezier(.2,.75,.3,1) both}
.rise2{animation:up .5s cubic-bezier(.2,.75,.3,1) .08s both}
.rise3{animation:up .5s cubic-bezier(.2,.75,.3,1) .16s both}
.card{animation:fade .7s both}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}

/* The "<A> vs <B>" pages (sitegen/versus.py): the two game pictures side by side
   above the heading. Two classes, so they beat the one-class .thumb above. */
.vsicons{display:flex;align-items:center;gap:12px;margin:8px 0 6px}
.vsicons .thumb{width:84px;flex:none;border-radius:16px}
.vsicons b{color:var(--mut);font-size:1.1rem}
.vstbl th{font-weight:600}
@media(max-width:620px){.vsicons .thumb{width:60px;border-radius:12px}}
.embedlink{margin:10px 0 0}.embedlink a{color:var(--mut)}
.emb .embox{margin:12px 0}.emb .embox label{display:block;font-weight:600;margin-bottom:4px}
.emb .emcode{width:100%;box-sizing:border-box;font:.85rem/1.4 ui-monospace,Menlo,Consolas,monospace;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:var(--solid);color:var(--ink);resize:vertical;overflow-wrap:anywhere}
.emb .emcopy{margin-top:6px;padding:6px 14px;border:0;cursor:pointer;font:inherit;font-weight:700}
.emb .emstyle{border:0;padding:0;margin:0 0 8px}.emb .emstyle legend{font-weight:600;padding:0}
.emb .emstyle label{display:inline-block;margin:4px 16px 4px 0}
.emb .empre img{max-width:100%;height:auto}
.emb .emlist{columns:2 260px;padding-left:18px}.emb .emlist li{overflow-wrap:anywhere}

/* The weekly recap (sitegen/weekly.py). The share button starts hidden and the
   script shows it; .btn sets display, so [hidden] needs the extra weight. */
.wkbtn[hidden]{display:none}
.wktext{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;font-size:.92rem;
background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:10px 0 0}
.wkshare summary,.wkmore summary{cursor:pointer}
.wkmore{margin-top:10px}

/* Your recent comparisons on /compare (CMPREC_JS). Each link is a 40px pill with
   its own remove button, so both are finger-sized on a phone. Two classes, per
   the rule that a later one-class rule wins. */
.card.cmprec[hidden]{display:none}
.cmprec h2.small{font-size:1rem;margin:0 0 8px}
.cmprec ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.cmprec li{display:flex;align-items:stretch;min-width:0;max-width:100%;border:1px solid var(--line);border-radius:999px;background:var(--bg)}
.cmprec li a{display:block;box-sizing:border-box;min-height:40px;min-width:0;padding:10px 4px 10px 14px;line-height:1.25;color:var(--ink);text-decoration:none;font-size:.9rem;overflow-wrap:anywhere}
.cmprec li a .mut{white-space:nowrap;margin-left:4px}
.cmprec li a:hover,.cmprec li a:focus-visible{color:var(--acc)}
.cmprec li button{flex:none;width:40px;min-height:40px;border:0;background:none;color:var(--mut);font-size:1.2rem;cursor:pointer;border-radius:999px}
.cmprec li button:hover,.cmprec li button:focus-visible{color:var(--ink)}
.cmprec p.small{margin:8px 0 0}

/* Phone pass over the 2 Dec 2026 pages, measured at 320, 390 and 768 with real
   device emulation. Nothing scrolled the PAGE sideways; what was wrong was inside.
   - Ranking tables (/most-popular-roblox-games/<month>, /game-updates,
     /roblox-week/<week>, /vs/) were 24-140px wider than their .wrap on a 390px
     phone, so the last column sat off the edge with nothing to say it was there.
     The last column was nowrap for the sake of its numbers, which also kept its
     HEADING ("Days counted") on one line at 117px; a number has no space in it,
     so letting that column wrap moves no number, only words. The cell padding
     comes in a little on a phone as well. The 168-hour table is .hourtbl and is
     meant to scroll, so it is not touched.
   - Tap targets: the grid/list toggle was 34x30, plain drawers ("Every day as a
     table", "See the text to copy", "Show 56 more") 27px tall and the /embed
     style choices about 35px. All are 40px or more below 900px now.
   Two classes or an element plus a class throughout, per the specificity rule. */
@media(max-width:620px){
.wrap .tbl th:last-child,.wrap .tbl td:last-child{white-space:normal}
.wrap .tbl td,.wrap .tbl th{padding:7px 5px}
}
@media(max-width:420px){.wrap .tbl{font-size:.88rem}}
@media(max-width:900px){
div.vtog button{width:40px;height:40px}
details:not([class])>summary,details.wkmore>summary{padding-top:9px;padding-bottom:9px;margin:0}
.emb .emstyle label{display:inline-flex;align-items:center;gap:6px;min-height:40px;margin:0 16px 0 0}
}
/* Tables that cannot be tables on a phone (Dec 2026 UX pass). fit_tables() in
   layout.py marks them at build time; nothing here guesses. `table.tbl.tX` is an
   element plus two classes, so it beats `.tbl td:last-child` and the `.wrap .tbl`
   phone rules above wherever they sit - the specificity rule again.
   tlong: the last column is sentences, so it reads from the left at every width. */
table.tbl.tlong td:last-child,table.tbl.tlong th:last-child{text-align:left;white-space:normal}
@media(max-width:620px){
table.tbl.tstack,table.tbl.tstack>thead,table.tbl.tstack>tbody{display:block;width:100%}
/* The header row stays in the page for screen readers; only its drawing goes,
   because every value below now carries its own heading. */
table.tbl.tstack>thead,table.tbl.tstack tr.thr{position:absolute;width:1px;height:1px;
overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
table.tbl.tstack tr{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;
padding:11px 2px;border-bottom:1px solid var(--line)}
table.tbl.tstack td,table.tbl.tstack td:last-child{display:block;flex:1 1 100%;min-width:0;
padding:0;border:0;text-align:left;white-space:normal}
/* A rank or a short date sits on the same line as the name beside it. The name's
   60% basis is what pushes the labelled values onto the next line: with a basis
   of 0 they shared its line and squeezed the name to one letter per line. */
table.tbl.tsk1 td:first-child{flex:0 0 auto;font-weight:700}
table.tbl.tsk1 td:nth-child(2){flex:1 1 60%}
/* Every other value under its own heading, two to a line; a sentence gets the line. */
table.tbl.tstack td[data-label]{flex:1 1 40%}
table.tbl.tstack td.tfull{flex-basis:100%}
table.tbl.tstack td[data-label]::before{content:attr(data-label);display:block;
font-size:.78rem;font-weight:600;color:var(--mut);margin-bottom:1px}
/* The buttons under a game's heading: Play gets the whole first line, the bell and
   Save share the second. They wrapped raggedly before - Play and the bell on one
   line and Save alone under them - and the main thing on the page was not the
   widest thing to press. Same two lines, same height. */
.ghead .actions{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.ghead .actions>.btn{grid-column:1/-1}
.ghead .actions>[data-bell]{display:grid}
.ghead .actions .bellb,.ghead .actions .fav,.ghead .actions [data-bell]:empty::before{width:100%}
}"""

CSS = CSS.replace("__LIGHT__", LIGHT).replace("__DARK__", DARK)
