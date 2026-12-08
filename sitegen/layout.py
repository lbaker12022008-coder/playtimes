# Part of build_site.py: The frame around every page: header, menu, footer, ad slots, page().
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

SUN = ('<svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.6"/>'
       '<path d="M12 1.6v3.1m0 14.6v3.1M4.6 4.6l2.2 2.2m10.4 10.4 2.2 2.2M1.6 12h3.1m14.6 0h3.1'
       'M4.6 19.4l2.2-2.2M17.2 6.8l2.2-2.2" stroke="currentColor" stroke-width="2" '
       'stroke-linecap="round" fill="none"/></svg>')
MOON = ('<svg class="moon" viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M21 14.2A9.2 9.2 0 1 1 9.8 3 7.4 7.4 0 0 0 21 14.2z"/></svg>')
ICON_MENU = ('<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="2.5" width="14" height="2" rx="1"/>'
             '<rect x="1" y="7" width="14" height="2" rx="1"/><rect x="1" y="11.5" width="14" height="2" rx="1"/></svg>')
ICON_SEARCH = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M7 1.5a5.5 5.5 0 1 0 3.37 9.85l3.14 '
               '3.14a1 1 0 0 0 1.42-1.42l-3.14-3.14A5.5 5.5 0 0 0 7 1.5zm0 2a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7z"/></svg>')
ICON_GRID = ('<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="1" width="6" height="6" rx="1.6"/>'
             '<rect x="9" y="1" width="6" height="6" rx="1.6"/><rect x="1" y="9" width="6" height="6" rx="1.6"/>'
             '<rect x="9" y="9" width="6" height="6" rx="1.6"/></svg>')
# An arrow coming down onto a tray: the one glyph every app store and download
# button has settled on, so it needs no label to be understood.
ICON_BELL = ('<svg viewBox="0 0 16 16" aria-hidden="true">'
             '<path d="M8 1.3a4.2 4.2 0 0 0-4.2 4.2v2.3L2.4 10a1 1 0 0 0 .85 1.5h9.5A1 1 0 0 0 '
             '13.6 10l-1.4-2.2V5.5A4.2 4.2 0 0 0 8 1.3z"/>'
             '<path d="M6.2 12.6a1.9 1.9 0 0 0 3.6 0z"/></svg>')
ICON_INSTALL = ('<svg viewBox="0 0 16 16" aria-hidden="true">'
                '<path d="M7 1.4h2v5.2l1.9-1.9 1.4 1.4L8 10.4 3.7 6.1l1.4-1.4L7 6.6z"/>'
                '<path d="M2.6 12h10.8a1 1 0 0 1 0 2H2.6a1 1 0 0 1 0-2z"/></svg>')
ICON_STAR = ('<svg viewBox="0 0 16 16" aria-hidden="true">'
             '<path d="M8 1.6l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.4l-3.8 2 .7-4.3-3.1-3 '
             '4.3-.6z" fill="none" stroke="currentColor" stroke-width="1.6" '
             'stroke-linejoin="round"/></svg>')
ICON_CAL = ('<svg viewBox="0 0 16 16" aria-hidden="true">'
            '<rect x="1.3" y="2.8" width="13.4" height="11.9" rx="2" fill="none" '
            'stroke="currentColor" stroke-width="1.6"/>'
            '<path d="M1.3 6.4h13.4M5 1.3v2.8M11 1.3v2.8" fill="none" '
            'stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>')
ICON_CLOCK = ('<svg viewBox="0 0 16 16" aria-hidden="true">'
              '<circle cx="8" cy="8" r="6.4" fill="none" stroke="currentColor" stroke-width="1.6"/>'
              '<path d="M8 4.3v4l2.6 1.6" fill="none" stroke="currentColor" '
              'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
ICON_LIST = ('<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="1" y="2" width="14" height="3" rx="1.4"/>'
             '<rect x="1" y="6.5" width="14" height="3" rx="1.4"/><rect x="1" y="11" width="14" height="3" rx="1.4"/></svg>')

# Runs before anything is drawn, so the page never flashes the wrong theme or view.
BOOT = ("<script>try{var d=document.documentElement,t=localStorage.getItem('pt_theme');"
        "if(t)d.setAttribute('data-theme',t);"
        "d.setAttribute('data-view',localStorage.getItem('pt_view')==='list'?'list':'grid')}"
        "catch(e){document.documentElement.setAttribute('data-view','grid')}</script>")

# Counts one page view. No cookies, no login, nothing about the visitor is stored.
#
# A browser being driven by a test script is not a visitor, and counting one makes
# the whole dashboard say nothing. On 22 Nov 2026 the figures were mostly us: the
# site recorded 156 views across 114 DIFFERENT pages in a day, which is a sweep
# rather than a person, and hundreds of one-second loads had dragged the homepage's
# average reading time down to 19 seconds while the pages real people had read sat
# at 35-70. `navigator.webdriver` is the browser's own flag, set by Puppeteer,
# Selenium and Playwright and false in an ordinary browser, so one check keeps our
# sweeps out of the numbers. It is read and thrown away: nothing further is
# collected about anybody, and a visitor who is not a robot is unaffected.
#
# It is not proof against a robot that wants to hide - the flag can be switched off,
# and a crawler that runs no JavaScript was never counted in the first place. It is
# aimed at our own testing, which is what the numbers were actually full of.
HIT = ('<script>if(!navigator.webdriver){'
       'try{fetch("/api/hit",{method:"POST",headers:{"content-type":"text/plain"},'
       'body:location.pathname,keepalive:true})}catch(e){}'
       # Then measure how long the page is actually being looked at, and send the
       # total once, as the visitor leaves. Nothing identifying is sent.
       '(function(){var seen=0,since=document.hidden?0:Date.now(),sent=false;'
       'function stop(){if(since){seen+=Date.now()-since;since=0}}'
       'function start(){if(!since)since=Date.now()}'
       'document.addEventListener("visibilitychange",function(){document.hidden?stop():start()});'
       'function send(){if(sent)return;stop();var s=Math.round(seen/1000);'
       'if(s<1||s>3600)return;sent=true;'
       'try{navigator.sendBeacon("/api/time",location.pathname+"|"+s)}catch(e){}}'
       'addEventListener("pagehide",send);'
       'document.addEventListener("visibilitychange",function(){if(document.hidden)send()})})();'
       '}</script>')

# The sections along the top of every page: (key, label, address)
TABS = [("home", "All games", "/"),
        ("popular", "Most popular", "/popular"),
        ("trending", "Trending", "/trending"),
        ("growing", "Growing", "/growing"),
        ("shrinking", "Shrinking", "/shrinking"),
        ("events", "Event calendar", "/events"),
        ("compare", "Compare games", "/compare"),
        ("plan", "Plan a session", "/plan")]

# TABS is still the whole section list - sitemap.xml is built from it, and a page
# left out here is a page we never ask Google to look at. This is what the panel
# behind the three-line button leaves out (17 Nov 2026, owner's call). Growing and
# Shrinking were taken out with these two and put back the same day, so do not
# assume the grouping means anything: it is the two the owner did not want listed.
# Both of these are still reachable from the footer, which is what stops them
# becoming pages we ask Google to crawl and then link from nowhere.
PANEL_HIDE = {"popular", "trending"}

# The panel's own list of rows, and how they are grouped, is MENU_GROUPS in
# sitegen/feat_menu.py (3 Dec 2026): the TABS sections not in PANEL_HIDE plus the
# hubs that are not in TABS. /embed is left out of the panel on purpose: it is for
# people who run their own site rather than for players, so the footer is enough.
# /records and /genres are NOT here, on a measurement (2 Dec 2026): on a 390x844
# phone the panel already scrolls inside its card once sign-in is available
# (822px of rows in a 763px card signed out, 798px signed in), and each extra row
# adds 51px to that. The footer and the pages that link them are enough.

# The footer, in four labelled columns rather than one wall of sixteen links. It is
# the one place every section is linked from every page, which is what keeps a page
# the panel leaves out (Most played, Trending) from becoming an orphan - so before
# taking anything out of here, check something else links to it.
FOOT_COLS = [
    ("Games", [("/", "All games"), ("/popular", "Most played"),
               ("/most-popular", "Most popular by month"), ("/trending", "Trending"),
               ("/growing", "Growing"), ("/shrinking", "Shrinking"),
               ("/records", "Player count records"), ("/genres", "Games by genre")]),
    ("Updates and events", [("/game-updates", "Game updates"),
                            ("/this-week", "This week in numbers"),
                            ("/events", "Event calendar")]),
    ("Tools", [("/compare", "Compare games"), ("/plan", "Plan a session"),
               ("/busiest-hours", "When is Roblox busiest?"), ("/install", "Get the app"),
               ] + ([("/embed", "Embed a player count")] if DEV else [])),
    ("PlayTime", [("/about", "About"), ("/contact", "Contact us"), ("/privacy", "Privacy Policy"),
                  ("/terms", "Terms of Service")]),
]
# The column labels are deliberately not <h2>: a heading in the footer of every
# page would join every page's outline and check_seo's heading-level check.
# NAV_CSS is written as ".foot nav.fcols" so it beats ".foot nav" (flex, in style.py) and that
# rule's phone copy whatever the order - the one-class trap these notes warn of.
NAV_CSS = (".foot nav.fcols{display:grid;grid-template-columns:repeat(auto-fit,"
            "minmax(min(130px,100%),1fr));gap:12px 18px;margin-bottom:12px}"
            ".foot .fcol{display:flex;flex-direction:column;gap:5px;min-width:0}"
            ".foot .fh{font-weight:700;color:var(--ink);margin:0 0 1px}"
            # The search sheet's stand-in square (a game with no picture, or a page
            # of the site, which gets an arrow) at a size that fits it: .ph alone is 2.6rem,
            # for the big tiles, and spilled out of this 30px square.
            ".qout .ph{display:grid;place-items:center;font-size:1rem;font-weight:700;color:var(--mut)}")

# Words for the five busy-ness levels, used all over the site.
WORDS = ["no data", "very quiet", "quiet", "average", "busy", "very busy"]


# Where ads go once AdSense is approved. The side columns and the strip along the
# bottom only exist once AD_SLOTS names real ad units, so the live site is not
# covered in empty boxes while the review runs - the loader alone is what the
# review needs. A preview build shows them outlined, so the shape is visible.
SHOW_RAILS = bool(AD_SLOTS) or OUT != "docs"


# The shape of each slot, which is what decides the AdSense unit written into it.
# The side rails sit in a 168px column 600px tall with overflow:hidden, which is a
# 160x600 wide skyscraper and nothing else - so they are asked for at a FIXED size.
# A responsive unit there can come back taller than its box and be clipped, and a
# clipped ad is an AdSense policy breach rather than a cosmetic fault. The bottom
# strip is the opposite case: 66px tall on a phone and 98px from 900px up, so it
# has to be told to fit the width it is given.
AD_SHAPE = {
    "left":   'style="display:inline-block;width:160px;height:600px"',
    "right":  'style="display:inline-block;width:160px;height:600px"',
    "bottom": 'style="display:block" data-ad-format="horizontal" '
              'data-full-width-responsive="true"',
}


def ad_rail(where):
    """One place an ad may appear. The AdSense loader goes in the page head once (the
    ADS setting) and is never repeated here; what each rail carries is the per-unit
    <ins> and the one push() that fills it, which is a different thing.

    Three states: no AdSense at all (nothing), a preview or a site under review
    (an outlined box, so the shape is visible), and a real unit."""
    if not SHOW_RAILS:
        return ""
    cls = "railb" if where == "bottom" else "rail"
    # A real ad unit is written into the LIVE site only. A preview that loaded
    # real ads would be scoring real impressions from a page nobody is reading,
    # which is invalid traffic: Google counts it against the account and has
    # closed accounts over it. So a preview always gets the outline, however
    # much of AD_SLOTS is filled in.
    slot = AD_SLOTS.get(where) if OUT == "docs" else None
    if not slot:
        # A preview build, or the live site while AdSense is still reviewing it.
        # Hidden from screen readers because there is genuinely nothing in it.
        return (f'<aside class="{cls}" id="ad-{where}" aria-hidden="true">'
                f'<div class="adbox">Ad space<br>({where})</div></aside>')
    # data-tag-for-age-treatment is Google's TFAT signal, which replaced the
    # deprecated TFCD and TFUA tags. 1 is child treatment, 2 is teen, and 0 is no
    # age treatment. BOTH 1 and 2 switch personalised advertising and remarketing
    # off, so 0 is the only value that leaves them on - there is no middle setting.
    #
    # It is 0 by the owner's decision of 1 Dec 2026, who as the operator of the
    # site is the person who determines its audience. It had been 1 for about two
    # hours, written on the assumption that much of this audience is nine years
    # old - and that assumption had never been measured. What HAS been measured
    # says otherwise: Search Console reports 45 desktop clicks against 44 mobile,
    # and the searches arriving here include "practical basketball patch notes"
    # and "build a boat for treasure update log", which is not how a nine-year-old
    # types. Roblox sign-in is 13+ by Roblox's own rule. The same notes already
    # record one audience assumption ("overwhelmingly on phones") being asserted,
    # used to justify an ads decision, and then disproved by the numbers.
    #
    # WHAT IS NOW RESTING ON THAT CALL, so it can be revisited rather than
    # rediscovered:
    #   - Google classifies content itself, whatever this tag says, and much of
    #     the subject matter here (Adopt Me, Grow a Garden) is played by children.
    #     If they disagree, the usual outcome is ad serving switched off.
    #   - A site-level setting in the AdSense dashboard would override this, and
    #     Google applies whichever treatment is the more conservative. So check
    #     there too before concluding the tag is doing anything.
    #   - Personalised ads in the EEA and the UK need a consent message. That is
    #     configured in AdSense under Privacy and messaging, not here.
    # The Privacy Policy's Ads section describes whichever value this is. If it
    # changes, that prose changes with it and POLICY_DATE moves.
    #
    # It is written out as 0 rather than left off the tag. An explicit value is a
    # decision somebody can find and argue with; an absent attribute is one nobody
    # can tell from an oversight.
    #
    # NO aria-hidden on a real unit. An ad is a focusable iframe, and hiding a
    # focusable thing from a screen reader while the keyboard still tabs into it
    # is worse than not hiding it at all. The empty box above is a different
    # case: there is nothing in it.
    return (f'<aside class="{cls}" id="ad-{where}">'
            f'<ins class="adsbygoogle" {AD_SHAPE[where]} '
            f'data-ad-client="{AD_CLIENT}" data-ad-slot="{slot}" '
            f'data-tag-for-age-treatment="0"></ins>'
            f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}})</script>'
            f'</aside>')


BANNER_SMALL = "/256/144/"


def banner_html(url, name=""):
    """The game's wide artwork, faded out behind the top of the page. Decorative, so it
    is hidden from screen readers and left out entirely when Roblox has no picture."""
    if not url:
        return ""
    # The page asks for a 256x144 copy, not the 768x432 one we hold (which stays the
    # og:image a shared link shows). Blurred and faded it looks the same - compared by
    # pixel diff at 390, 1920 and 2560px in both themes - at about a fifth of the bytes,
    # and at full size it was the page's LCP element on a phone. Roblox serves every
    # size from one address with only the size part changed (checked on all 316 games),
    # so the small one is that address rewritten; anything else falls back unchanged.
    url = url.replace("/768/432/", BANNER_SMALL, 1)
    return (f'<div class="banner" aria-hidden="true"><img src="{html.escape(url)}" alt="" '
            f'decoding="async" fetchpriority="low"></div>')


def back_link(href="/", label="All games"):
    """A back button at the top of a page. It just says "Back"; the label only
    describes where it lands, for screen readers and the hover tooltip.

    The href is a real link, so it works without JavaScript and gives someone
    arriving from Google somewhere to go; if the visitor came from elsewhere on
    the site, a small script turns it into a true Back instead, returning them
    to their place in the list."""
    where = f"Back to {html.escape(label.lower())}"
    return f'<a class="back" href="{href}" data-back aria-label="{where}" title="{where}">&larr; Back</a>'


# Tables on a phone (Dec 2026 UX pass). Every .tbl right-aligns and nowraps its last
# column for the sake of numbers, and a phone has about 330px for the whole table.
# Measured at 390px before this: /records' "biggest one-day jumps" ran rows 263px
# tall with a sentence squeezed into a right-aligned 129px column, its top-25 table
# 150px a row, and /plan's five columns were 396px inside a 330px box with the last
# column cut off at the edge. So each table is looked at ONCE, at build time, and:
#   tlong  - its last column holds sentences, not numbers, so it reads left-aligned
#            at every width (right-aligned prose is hard to read anywhere);
#   tstack - below 620px each row becomes a small card: the first column (or the
#            first two, when the first is a rank or a short date) on one line, then
#            every other value under its own column heading. Only for tables that
#            cannot fit a phone - prose in a column after the first, too wide a
#            minimum width, or long values in a table of five columns (thresholds
#            by _fit_table's measurements) - so the ranking lists that fit keep
#            their rows. The labels come from the table's own header row, so nothing
#            is written that the table did not already say, and the header row stays
#            in the page for screen readers and search engines (visually hidden only
#            on a phone). Explicit ARIA roles go on, because a table that is no
#            longer drawn as a table loses its table meaning in some browsers.
# Only attributes and classes are added; no text changes. A table with a colspan,
# or with header cells inside its body rows, is left alone.
_TBL = re.compile(r'<table class="tbl([^"]*)">(.*?)</table>', re.S)
_TR = re.compile(r'<tr([^>]*)>(.*?)</tr>', re.S)
_CELL = re.compile(r'<(t[dh])([^>]*)>(.*?)</t[dh]>', re.S)


def _txt(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _fit_table(m):
    cls, inner = m.group(1), m.group(2)
    if "colspan" in inner or "rowspan" in inner:
        return m.group(0)
    rows = [(a, _CELL.findall(b)) for a, b in _TR.findall(inner)]
    if len(rows) < 2 or not rows[0][1] or any(t != "th" for t, _, _ in rows[0][1]):
        return m.group(0)
    head = [_txt(c) for _, _, c in rows[0][1]]
    body = [cells for _, cells in rows[1:]]
    n = len(head)
    if any(len(cells) != n or any(t != "td" for t, _, _ in cells) for cells in body):
        return m.group(0)
    texts = [[_txt(c[2]) for c in cells] for cells in body]
    avg = [sum(len(r[i]) for r in texts) / len(texts) for i in range(n)]
    longest = [max([len(w) for r in texts for w in r[i].split()] +
                   [len(w) for w in head[i].split()] + [1]) for i in range(n)]
    est = sum(w * 8.2 + 10 for w in longest)
    prose = [a > 32 for a in avg]
    extra = []
    if prose[-1]:
        extra.append("tlong")
    # Calibrated against what a 390px phone really drew (Dec 2026): /popular's five
    # short columns fit in 60px rows and stay a table; /shrinking (est 413) and /plan
    # (427) overflowed their box; /records' top 25 ("When" averages 23 characters,
    # five columns) ran 150px rows. /game-updates (rows up to 131px) was tried as
    # cards and came out LONGER - four lines a row across 268 rows - so a table that
    # merely wraps a little stays a table; cards are for overflow and sentences.
    # The key of a row is its first cell, or its first two when the first is a rank
    # or a short date; a long game NAME is what a key is for, so only the values
    # after it count towards making a row too long.
    pair = max(len(r[0]) for r in texts) <= 12
    k = 2 if pair else 1
    wide = est > 400 or (n >= 5 and any(a >= 20 for a in avg[k:]))
    if not (n >= 3 and (any(prose[1:]) or wide)):
        return m.group(0) if not extra else m.group(0).replace(
            f'<table class="tbl{cls}">', f'<table class="tbl{cls} {" ".join(extra)}">', 1)
    extra += ["tstack"] + (["tsk1"] if pair else [])
    first_lab = k
    out = []
    for k, (attrs, src) in enumerate(_TR.findall(inner)):
        cells = _CELL.findall(src)
        cs = []
        for i, (tag, a, c) in enumerate(cells):
            if k == 0:
                cs.append(f'<th{a} role="columnheader">{c}</th>')
                continue
            add = ' role="cell"'
            if i >= first_lab and head[i]:
                add += f' data-label="{html.escape(head[i])}"'
                if prose[i]:
                    add += ' class="tfull"' if "class=" not in a else ""
            cs.append(f'<td{a}{add}>{c}</td>')
        rcls = ' class="thr"' if k == 0 and "class=" not in attrs else ""
        out.append(f'<tr{attrs}{rcls} role="row">{"".join(cs)}</tr>')
    # Keep any thead/tbody wrappers exactly where they were: rebuild by replacing
    # each <tr> in order rather than reassembling the table from scratch.
    it = iter(out)
    new_inner = _TR.sub(lambda _: next(it), inner)
    return f'<table class="tbl{cls} {" ".join(extra)}" role="table">{new_inner}</table>'


def fit_tables(body):
    """Marks the tables in a page body that a phone cannot show as tables. See above."""
    return _TBL.sub(_fit_table, body) if '<table class="tbl' in body else body



def page(title, body, desc="", wide=False, nav="", tail="", banner="",
         back=("/", "All games"), canon="", image="", trail=None,
         schema=None, noindex=False, modified=""):
    """Every page gets the same top bar, and the stylesheet decides how much of it fits.

    The row of sections is eight pills. On a phone they do not fit, and a row you have
    to drag sideways was the most cluttered thing on the page, so there the stylesheet
    hides the row and the menu button holds the same links instead. On a screen wide
    enough for the row it hides the menu button instead. Either way the links are on
    the page exactly once, and every page works the same way, which is the point.

    The search-engine arguments:
      canon     this page's one true address, e.g. "/game/doors". Addresses have no
                ".html" on the end: Cloudflare serves the file "game/doors.html" at
                "/game/doors" and bounces "/game/doors.html" to it with a 307. The
                page a visitor actually lands on is therefore the one without it, so
                that is the one the canonical tag, the breadcrumbs, the links and the
                sitemap all have to name. They used to say ".html", which pointed
                every canonical tag at an address that redirected somewhere else -
                conflicting advice to Google on all 304 pages. The file written to
                disk still keeps its ".html"; only the address drops it.
      image     a picture for when the page is shared on Discord, WhatsApp or X.
      trail     the breadcrumb trail, [(label, address)], ending with this page.
      schema    extra structured data dictionaries for jsonld().
      noindex   keep this one page out of Google even when the rest of the site is in.
      modified  the date the page's facts last changed, as YYYY-MM-DD.
    """
    # The menu marks the page you are on, so it is clear where you already are
    # without having to read every link.
    # (The row of section pills that used to sit under the header is gone. It was a
    # second navigation that only ever appeared on a wide screen, and the panel
    # already holds the same links plus two more. The footer still lists them as
    # plain visible links, so nothing is hidden from a search engine.)
    body = fit_tables(body)              # phone-friendly tables: see fit_tables()
    drawer = menu_nav(nav, canon)        # grouped rows with icons: feat_menu.py
    foot = "".join(f'<div class="fcol"><p class="fh">{html.escape(h)}</p>'
                   + "".join(f'<a href="{u}">{html.escape(t)}</a>' for u, t in links)
                   + '</div>' for h, links in FOOT_COLS)
    # The same shape at every width: logo, name, game picker, then the buttons on
    # the right. The account is the first of those buttons, next to the search, at
    # every width - it is about the person rather than about the page, and while it
    # sat inside the panel it went unfound. It is written EMPTY here: ptPaint() in
    # FAVJS fills it once /api/me has answered, because only the worker knows
    # whether anybody is signed in and a built page is the same file for everyone.
    # Light/dark stays in the panel. Search is in both: a wide screen has room, so
    # the magnifier sits in the bar from 900px up (.deskonly) and the panel hides
    # its own search row to match. Nothing in the scripts had to change for that
    # second copy, because they bind every [data-search] and [data-themebtn]
    # rather than an id - keep it that way.
    # The account used to be here and is now the first thing in the panel: the owner
    # wanted the bar down to icons so the notification bell could have a place in it.
    # Both are written EMPTY - ptPaint() fills them once /api/me has answered, because
    # a built page is the same file for everyone and only the worker knows who is
    # signed in. :empty collapses whichever of them has nothing to say.
    # The name and the bell are BOTH computer-only, and the stylesheet is what does
    # it: a phone's bar has room for the logo, the game picker and two buttons, and
    # a name in there pushed the picker down to a stub. Everything they lead to is
    # still reachable on a phone - the account and a Notifications row both sit in
    # the panel behind the three lines, which is where a phone was always going.
    buttons = (f'<div class="acctbar"></div>'
               f'<div class="nots"></div>'
               f'<button class="iconb deskonly" data-search type="button" '
               f'aria-label="Search for a game">{ICON_SEARCH}</button>'
               f'<button class="iconb" id="menubtn" type="button" aria-expanded="false" '
               f'aria-controls="drawer" aria-label="Menu">{ICON_MENU}</button>')
    # These two are position:fixed and must be written OUTSIDE <header>. The header
    # has backdrop-filter, and that makes it the containing block for any fixed
    # descendant: inside it, the side menu was 88px tall instead of the height of
    # the screen, and the search panel was pinned to the header's own box rather
    # than the page. They sit after </header> as siblings instead.
    # The panel, in order: who you are and the controls that are in the bar on a
    # computer, then Get the app, then the sections, then the theme at the very
    # bottom. On a computer the first three collapse, so Get the app is the first
    # thing in the panel and Light mode the last - which is the order asked for at
    # both widths, out of one piece of markup rather than two.
    extras = (f'<div class="drawer" id="drawer" hidden>'
              f'<div class="dtop">'
              f'<div class="acct"></div>'
              # Filled by ptPaint only for somebody signed in, and hidden from 900px
              # up where the bell is in the bar - the same trick the search row uses,
              # so the one control is never offered twice on the same screen.
              f'<div class="notsrow"></div>'
              f'<button class="drow" data-search type="button">{ICON_SEARCH}'
              f'<span>Search for a game</span></button>'
              # Busy, Quiet and Popular are NOT here (19 Nov 2026, owner's call:
              # "remove them from the side menu since it's on the home page").
              # They only ever showed below 900px - from 900 up the bar carries
              # them - and below 900px they are three buttons under the homepage
              # search box, which is the page everybody starts on. Nothing is cut
              # off: Popular is in the footer, and busy and quiet are the homepage
              # asked a question rather than pages of their own, so they are also
              # the chips the homepage already offers.
              # The footer has linked /install since it was built, but the footer is
              # at the bottom of a long page and this menu is how people actually get
              # about: without a row here the page could only be reached by typing it.
              # It sits with the controls rather than among the sections because it is
              # a thing to do, not a part of the site to go and read.
              f'<a class="drow" href="/install">{ICON_INSTALL}'
              f'<span>Get the app</span></a>'
              f'</div>'
              f'<nav class="mnav" aria-label="Sections">{drawer}</nav>'
              # Last of all, under its own rule: it is the one row nobody comes to the
              # menu for, and it was sitting above every section.
              f'<div class="dbot">{menu_about(canon)}'
              f'<button class="drow themeic" data-themebtn type="button">{SUN}{MOON}'
              f'<span class="tlab">Dark mode</span></button>'
              f'</div></div>'
              f'<div class="amenu" id="amenu" hidden></div>'
              f'<div class="sheet" id="sheet" hidden><div class="sheetbox">'
              f'<input id="q" type="search" placeholder="Search games and pages" aria-label="Search games and pages">'
              f'<div id="qout" class="qout"></div></div></div>'
              # Outside <header>, like the drawer and the sheet: .hdr carries
              # backdrop-filter, which makes it the containing block for anything
              # fixed inside it, and this is fixed to the window.
              f'<nav class="tabbar" aria-label="Quick links">'
              f'<button class="tbb" data-search type="button">{ICON_SEARCH}'
              f'<span>Search</span></button>'
              f'<a class="tbb" href="/#favs" data-tb="favs">{ICON_STAR}'
              f'<span>Saved</span></a>'
              f'<a class="tbb" href="/events" data-tb="events">{ICON_CAL}'
              f'<span>Events</span></a>'
              f'<a class="tbb" href="/plan" data-tb="plan">{ICON_CLOCK}'
              f'<span>Plan</span></a></nav>')
    # The bar is the same shape on every page of the site and at every width -
    # see the note by `.hdr .in` in the stylesheet for why it stopped following the
    # column of words underneath it.
    crumb_html, crumb_data = crumbs(trail or [])
    # Back and the trail are both "where am I and how do I leave", so they share one
    # line instead of taking a line each. The trail is the one that goes on a phone:
    # it wraps onto three lines there, and the copy Google reads is the structured
    # data below, not this, so hiding it costs nothing.
    topnav = ((f'<div class="topnav">{back_link(*back) if back else ""}{crumb_html}</div>')
              if (back or crumb_html) else "")
    blocks = jsonld(*([crumb_data] + list(schema or [])))
    # Where the page lives. This is the address a visitor really ends up on (no
    # ".html"), which is the only one worth telling Google about.
    url = abs_url(canon or "/")
    social = ""
    # Every page gets a picture when it is shared. A game page has its own
    # artwork; everything else falls back to the brand card, because a bare link
    # with no preview is the one that does not get clicked.
    image = image or abs_url("/og.png")
    if image:
        social = (f'<meta property="og:image" content="{html.escape(image)}">'
                  f'<meta name="twitter:card" content="summary_large_image">')
    else:
        social = '<meta name="twitter:card" content="summary">'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}"><meta name="theme-color" content="#A855F7">
{robots_meta(noindex)}<link rel="canonical" href="{html.escape(url)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{html.escape(SITE)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{html.escape(url)}">{social}
{f'<meta property="article:modified_time" content="{modified}">' if modified else ''}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{html.escape(SITE)}">
<link rel="preconnect" href="https://tr.rbxcdn.com">
{BOOT}<style>{CSS}{NAV_CSS}{GRAPH_CSS}{COMPARE_CSS}{BUSY_CSS}{CAL_CSS}{MENU_CSS}{CONSENT_CSS}</style>{blocks}<script>{FAVJS}</script>{ADS}{CONSENT_HEAD}</head><body>
<a class="skip" href="#content">Skip to the page</a>
{banner_html(banner)}<header class="hdr"><div class="in"><div class="hrow">
<a class="logo" href="/">{logo_svg()}<span class="wordmark">Play<b>Time</b></span></a>
<div class="gpick" id="gpick"></div>
<nav class="hnav" aria-label="Find games"><a href="/?for=busy" data-hn="busy">Busy now</a>
<a href="/?for=quiet" data-hn="quiet">Quiet now</a>
<a href="/popular" data-hn="popular">Popular</a>
<a class="more" href="/growing" data-hn="growing">Growing</a>
<a class="more" href="/shrinking" data-hn="shrinking">Shrinking</a>
<a class="more" href="/events" data-hn="events">Events</a>
<a class="more" href="/compare" data-hn="compare">Compare</a>
<a class="more" href="/plan" data-hn="plan">Plan</a></nav><div class="gap"></div>
{buttons}</div></div></header>{extras}
<div class="shell{' ads' if SHOW_RAILS else ''}{' wideads' if SHOW_RAILS and wide else ''}">{ad_rail('left')}
<div class="w{' wide' if wide else ''}">{topnav}<main id="content">{body}</main>
<footer class="foot"><nav class="small fcols" aria-label="Every section">{foot}</nav>
<p class="mut small">Not affiliated with or endorsed by Roblox Corporation. Based on public player counts, so it
shows when people play, not whether a game is good or safe.{' <button type="button" class="cookieset" data-cookieset>Cookie settings</button>' if CONSENT_HEAD else ''}</p></footer>
</div>{ad_rail('right')}</div>{ad_rail('bottom')}
{tail}<script>{CHROME_JS}</script>{HIT}</body></html>"""
