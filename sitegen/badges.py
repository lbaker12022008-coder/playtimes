# Part of build_site.py: embeddable player-count badges (/badge/<slug>.svg,
# /badge/card/<slug>.svg) and the /embed page that hands out the code for them.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.
#
# Why this exists: creators and fans put a small picture on their own site, README,
# or forum post, and the picture links back to the game's page here.
#
# Where a picture CANNOT go, and the page says so: Fandom wikis refuse pictures from
# other sites, Discord does not draw SVG at all, and a Roblox game description takes
# neither pictures nor outside links. The labels used to promise "fan wikis" and
# "Discord-style text", so somebody following them pasted code and saw nothing.
# Those places get the fifth box, a plain link to the game page, which Discord turns
# into a preview card with the game's own picture.
#
# What the badge says, and why that and not the latest reading:
#   The site is built as files four times a day, so a badge is a picture that was
#   drawn up to six hours ago and may sit in somebody's cache for longer. A single
#   reading ("12,345 players") pasted on another site reads as a live count, which
#   it is not and never can be. The typical moment over the last 7 days is an
#   ESTIMATE, it is labelled "typical", and it is still true a few hours later. The
#   <title> says exactly what it is and the date it runs to.
#
# What it does NOT do: it carries no script and no tracking. It is a plain picture
# file served like any other, and nothing counts who loads it - the page-view
# beacon lives in the pages' JavaScript, which a picture does not run.

BADGE_DIR = "badge"
BADGE_FONT = "Verdana,DejaVu Sans,Geneva,sans-serif"

# Rough Verdana widths at 1px font size. Verdana is the widest common fallback, so
# a width worked out from it leaves room for any narrower font that stands in. The
# small badge also pins each label with textLength, so it can never overflow.
_NARROW = set("iljtfI.,:;!|' ")
_WIDE = set("mwMW@%")
_CAPS = set("ABCDEFGHJKLNOPQRSTUVXYZ")


def text_width(s, size):
    w = 0.0
    for ch in s:
        if ord(ch) >= 0x2E80:          # CJK, Hangul, Kana: about a full em each
            w += 1.0
        elif ch in _WIDE:
            w += 0.92
        elif ch in _NARROW:
            w += 0.36
        elif ch in _CAPS:
            w += 0.70
        elif ch.isdigit():
            w += 0.64
        else:
            w += 0.60
    return w * size


def fit_text(s, size, room):
    """Cuts s with an ellipsis until it fits in `room` pixels."""
    if text_width(s, size) <= room:
        return s
    while s and text_width(s + "…", size) > room:
        s = s[:-1]
    return s.rstrip() + "…"


def badge_title(c):
    a = c["a"]
    return (f'{c["name"]}: about {a["avg7"]:,} players at a typical moment, '
            f'the average of our readings over the 7 days to {when(a["last"])}. '
            f'An estimate from {SITE} (playtimestats.com), rebuilt four times a day, '
            f'not a live count.')


def badge_svg(c):
    """The small flat badge: 'Roblox players | 12.3K typical'."""
    left, right = "Roblox players", f'{short(c["a"]["avg7"])} typical'
    lw = round(text_width(left, 11)) + 12
    rw = round(text_width(right, 11)) + 12
    w = lw + rw
    t = html.escape(badge_title(c))
    lt, rt = round(text_width(left, 11)), round(text_width(right, 11))

    def label(x, s, tl):
        s = html.escape(s)
        return (f'<text x="{x}" y="15" fill="#000" fill-opacity=".3" textLength="{tl}" lengthAdjust="spacingAndGlyphs">{s}</text>'
                f'<text x="{x}" y="14" textLength="{tl}" lengthAdjust="spacingAndGlyphs">{s}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="20" '
            f'viewBox="0 0 {w} 20" role="img" aria-label="{t}"><title>{t}</title>'
            f'<clipPath id="r"><rect width="{w}" height="20" rx="4"/></clipPath>'
            f'<g clip-path="url(#r)"><rect width="{lw}" height="20" fill="#2A2733"/>'
            f'<rect x="{lw}" width="{rw}" height="20" fill="#7E22CE"/></g>'
            f'<g fill="#fff" text-anchor="middle" font-family="{BADGE_FONT}" font-size="11">'
            + label(lw / 2, left, lt) + label(lw + rw / 2, right, rt)
            + "</g></svg>")


def badge_card_svg(c):
    """The larger card: game name, the typical figure, and a 14-day line."""
    a = c["a"]
    W, H = 360, 88
    name = html.escape(fit_text(c["name"], 14, 236))
    t = html.escape(badge_title(c) + " The line is typical players per day over the "
                    "last 14 whole days.")
    days = [v for _, v in a["daily"][-14:]]
    spark = ""
    if len(days) >= 2:
        x0, x1, y0, y1 = 258, 344, 18, 58
        lo, hi = min(days), max(days)
        span = (hi - lo) or 1
        pts = [(x0 + (x1 - x0) * i / (len(days) - 1),
                y1 - (y1 - y0) * (v - lo) / span) for i, v in enumerate(days)]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        spark = (f'<polygon points="{x0},{y1} {line} {x1},{y1}" fill="#A855F7" fill-opacity=".18"/>'
                 f'<polyline points="{line}" fill="none" stroke="#A855F7" stroke-width="2" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<text x="{(x0 + x1) // 2}" y="74" text-anchor="middle" font-size="9" '
                 f'fill="#B9B2CC">last 14 days</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}" role="img" aria-label="{t}"><title>{t}</title>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="#171521" '
            f'stroke="#3A3350"/>'
            f'<g font-family="{BADGE_FONT}" fill="#F5F3FF">'
            f'<text x="14" y="26" font-size="14" font-weight="700">{name}</text>'
            f'<text x="14" y="53"><tspan font-size="18" font-weight="700" fill="#C084FC">'
            f'{short(a["avg7"])}</tspan><tspan dx="6" font-size="11">players at a typical moment'
            f'</tspan></text>'
            f'<text x="14" y="74" font-size="9" fill="#B9B2CC">7-day average to '
            f'{html.escape(when(a["last"]))} &#183; playtimestats.com</text>'
            + spark + "</g></svg>")


def write_badges(cards):
    """Writes both badges for every game good enough for the sitemap.

    The same gate as the sitemap (index_ok), so a badge never says "typical" about a
    game we have only watched for a day. Returns those games, most played first.
    """
    out = [c for c in cards if index_ok(c)]
    for c in out:
        write(f'{BADGE_DIR}/{c["slug"]}.svg', badge_svg(c))
        write(f'{BADGE_DIR}/card/{c["slug"]}.svg', badge_card_svg(c))
    return out


def embed_snippets(slug, name, card=False):
    """(label, code) for each format. EMBED_JS builds the same strings in the browser."""
    page = f"{DOMAIN}/game/{slug}"
    img = f'{DOMAIN}/{BADGE_DIR}/{"card/" if card else ""}{slug}.svg'
    alt = f"{name} player count on {SITE}"
    md_alt = alt.replace("[", "").replace("]", "")
    return [("HTML (your own website or blog)",
             f'<a href="{page}"><img src="{img}" alt="{html.escape(alt, quote=True)}"></a>'),
            ("Markdown (GitHub README, forums that use Markdown)",
             f"[![{md_alt}]({img})]({page})"),
            ("BBCode (older forums)", f"[url={page}][img]{img}[/img][/url]"),
            ("Just the picture's address", img),
            ("Just a link (Discord, Fandom wikis, YouTube, X)", page)]


def embed_body(badged):
    first = badged[0]
    opts = "".join(f'<option value="{c["slug"]}"{" selected" if c is first else ""}>'
                   f'{html.escape(c["name"])}</option>'
                   for c in sorted(badged, key=lambda c: c["name"].lower()))
    boxes = "".join(
        f'<div class="embox"><label for="emb{i}">{html.escape(lbl)}</label>'
        f'<textarea id="emb{i}" class="emcode" rows="3" readonly spellcheck="false">'
        f'{html.escape(code)}</textarea></div>'
        for i, (lbl, code) in enumerate(embed_snippets(first["slug"], first["name"])))
    listing = "".join(
        f'<li><a href="/game/{c["slug"]}">{html.escape(c["name"])}</a>: '
        f'<code>/{BADGE_DIR}/{c["slug"]}.svg</code></li>'
        for c in sorted(badged, key=lambda c: c["name"].lower()))
    return f"""<div class="doc emb"><h1>Put a player count badge on your site</h1>
<p class="lede">Show how many people play a Roblox game, on your own website, GitHub page or forum post.
The badge is a small picture. Clicking it opens that game's page here.</p>
<div class="card"><h2>Pick a game</h2>
<p><label for="emgame">Game</label><br><select id="emgame" class="sel">{opts}</select></p>
<fieldset class="emstyle"><legend>Style</legend>
<label><input type="radio" name="emstyle" value="small" checked> Small badge</label>
<label><input type="radio" name="emstyle" value="card"> Card with a 14-day line</label></fieldset>
<p class="empre" id="empre"><a href="/game/{first["slug"]}"><img src="/{BADGE_DIR}/{first["slug"]}.svg" alt="{html.escape(first["name"])} player count on {SITE}"></a></p>
{boxes}
<p class="mut small">Copy the box for the place you are posting, and paste it in.
Without JavaScript the boxes show {html.escape(first["name"])}: swap <code>{first["slug"]}</code> for your game's name from the list below.
For the card, put <code>card/</code> after <code>/{BADGE_DIR}/</code>.</p></div>
<h2>Discord, wikis, YouTube and X</h2>
<p>These places will not show the badge picture. Fandom wikis block pictures from other sites, Discord does not show this kind of picture, and YouTube and X only take text.
Use the last box, <b>Just a link</b>, instead.</p>
<p>On Discord the link turns into a small preview with the game's picture. On a wiki, put it under External links, for example: <i>Player count history (PlayTime)</i>.</p>
<h2>What the number means</h2>
<p>It is the number of players at a typical moment. We work it out from all our player counts over the last 7 days.
So it is our estimate, not a live count. It will not match what Roblox shows at this second.</p>
<p>The badge says "typical" so nobody reads it as a live number. Hold your mouse over it to see the date it runs to.</p>
<h2>How often it changes</h2>
<p>We rebuild every badge four times a day. Some sites, like GitHub, keep their own copy of pictures for a while.
So the badge you see there can be a few hours older than ours.</p>
<h2>What it does not do</h2>
<p>The badge is a plain picture file. It has no tracking in it, and we do not count who loads it.</p>
<p>Some forums do not show this kind of picture (SVG). If yours shows a broken picture, use a plain link to the game's page instead.</p>
<h2>Which games have a badge</h2>
<p>Every game with enough player counts to be worth a place in search results: {len(badged)} right now.
A game we only started watching gets one after a few days.</p>
<details><summary>All {len(badged)} badge addresses</summary><ul class="emlist">{listing}</ul></details>
<p><a href="/">&larr; All Roblox player counts</a></p></div>
<script>window.PT_EMBED={jsdata([[c["slug"], c["name"]] for c in badged])};</script>"""


# No backslash anywhere in here: this is an ordinary Python string, and Python
# would eat it before the browser saw it (see "Never write a backslash escape").
EMBED_JS = """(function(){
var sel=document.getElementById('emgame');if(!sel||!window.PT_EMBED)return;
var names={};PT_EMBED.forEach(function(g){names[g[0]]=g[1];});
var D='""" + DOMAIN + """';
function attr(s){return s.split('&').join('&amp;').split('"').join('&quot;').split('<').join('&lt;');}
function style(){var r=document.querySelector('input[name=emstyle]:checked');return r?r.value:'small';}
function draw(){
 var s=sel.value,n=names[s]||s,card=style()==='card';
 var page=D+'/game/'+s,img=D+'/badge/'+(card?'card/':'')+s+'.svg';
 var alt=n+' player count on PlayTime',md=alt.split('[').join('').split(']').join('');
 var codes=['<a href="'+page+'"><img src="'+img+'" alt="'+attr(alt)+'"></a>',
  '[!['+md+']('+img+')]('+page+')','[url='+page+'][img]'+img+'[/img][/url]',img,page];
 codes.forEach(function(c,i){var t=document.getElementById('emb'+i);if(t)t.value=c;});
 var pre=document.getElementById('empre');
 if(pre){pre.innerHTML='';var a=document.createElement('a');a.href='/game/'+s;
  var im=document.createElement('img');im.src='/badge/'+(card?'card/':'')+s+'.svg';im.alt=alt;
  a.appendChild(im);pre.appendChild(a);}
}
var q=new URLSearchParams(location.search).get('game')||location.hash.slice(1);
if(q&&names[q])sel.value=q;
sel.addEventListener('change',function(){draw();
 try{history.replaceState(null,'','?game='+sel.value);}catch(e){}});
document.querySelectorAll('input[name=emstyle]').forEach(function(r){r.addEventListener('change',draw);});
document.querySelectorAll('.emcode').forEach(function(t){
 var b=document.createElement('button');b.type='button';b.className='btn emcopy';b.textContent='Copy';
 b.addEventListener('click',function(){
  function done(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy';},1600);}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t.value).then(done,function(){t.select();});}
  else{t.select();try{document.execCommand('copy');done();}catch(e){}}
 });
 t.parentNode.appendChild(b);
 t.addEventListener('focus',function(){t.select();});
});
draw();
})();"""


def embed_page(badged):
    return page(
        seo_title("Roblox Player Count Badge for Your Site or README",
                  "Roblox Player Count Badges"),
        embed_body(badged),
        "Free player count badges for any Roblox game we track. Copy the code for your "
        "website, blog, GitHub README or forum, or a plain link for Discord and wikis. "
        "Rebuilt four times a day.",
        canon="/embed",
        trail=[("All games", "/"), ("Player count badges", "/embed")],
        tail=f"<script>{EMBED_JS}</script>")
