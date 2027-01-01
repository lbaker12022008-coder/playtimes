# Part of build_site.py: Small helpers: addresses, names, dates, titles, tiles and grids.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- small helpers

def slug(s, fallback="game"):
    """A name -> the form that goes in an address: "Break In (Story)" -> break-in-story.

    Accents are folded to the plain letter first ("Pokemon" rather than "pok-mon"),
    because an address is read by people typing it and by Google matching it, and a
    name's accents carry none of that. NFKD splits an accented letter into the letter
    plus its mark, and the marks are then dropped. It is stdlib, so the build server
    still installs nothing.

    Folding does not reach a name written in another script: Arabic, Chinese, Korean
    and Cyrillic have no ASCII to fall back to, so nothing survives and the caller's
    fallback is used. Pass one that is unique to the game - see name_slugs(), which
    passes the universe id. The bare default would put two such games at the same
    address.
    """
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or fallback


# Pictures and symbols that creators sprinkle through a game's name.
EMOJI = re.compile("[\U0001F000-\U0001FAFF\U0001F1E6-\U0001F1FF"
                   "\u2190-\u21FF\u2300-\u27BF\u2B00-\u2BFF\uFE0F\u20E3]+")
# Anything in square brackets. On Roblox that is nearly always an advert:
# [UPD], [ALPHA], [HALLOWEEN PT 3], [X3 LUCK].
BRACKET = re.compile(r"\[[^\]]*\]")
# A round bracket group at the START of a name is an advert too:
# "(TOWING x LIMITED UPDATE Halloween-pumpkin) Drag Drive Simulator". One at the
# END is usually part of the real name, so it stays - of the five games on the
# site whose names carry round brackets, four are "BEAR (Alpha)",
# "Break In (Story)" and two "(Anomaly)"s, and only the leading one is promo.
LEAD_PAREN = re.compile(r"^\s*(?:\([^)]*\)\s*)+")


def clean_name(name):
    """The core of a Roblox game's name, with the seasonal advertising taken off.

    "[HALLOWEEN PT 3] Grand Piece Online" -> "Grand Piece Online"
    "DOORS 🍬🍭"                           -> "DOORS"
    "3008 [2.75]"                         -> "3008"

    This is what goes in the heading, the page title and the address, because it is
    what people actually type into Google and because it does not change when the
    creators swap one event banner for the next. The full name is still shown on the
    game's own page.

    Deliberately cautious. Square brackets and symbols always go. A round bracket
    group goes only when it is at the FRONT, where creators put promo tags; one at
    the end is left alone, because for a lot of games it is part of the real name
    ("Clone Baby Care (Anomaly)", "BEAR (Alpha)", "Break In (Story)").

    That matters for the address rather than just the heading: while the promo tag
    was in the name, this game's page lived at
    /game/towing-x-limited-update-drag-drive-simulator, so the day the creators
    took the tag off, prune() would delete that page and build a new one at a new
    address - losing every link to it and its standing in Google. Which is the
    whole reason this function exists.
    """
    out = EMOJI.sub(" ", BRACKET.sub(" ", name))
    # Only if there is still a real name left afterwards: a game called nothing
    # but "(Anomaly)" keeps it rather than ending up blank.
    lead = LEAD_PAREN.sub("", out)
    if says_something(lead):
        out = lead
    out = re.sub(r"\s+", " ", out).strip(" -\u2013\u2014|,:;!.")
    if out:
        return out
    # The whole name was brackets or symbols; keep whatever letters there were.
    out = re.sub(r"\s+", " ", EMOJI.sub(" ", name)).strip(" -|,:;!.")
    return out or name


def name_slugs(games):
    """{universe_id: (display name, address)} for every game, with no two the same.

    Two games can tidy down to the same name, and two pages cannot share an address.
    Ties are settled by universe id, which never changes, so a given game keeps the
    same address build after build however the list is sorted.
    """
    out, taken = {}, {}
    for uid, name in sorted((g[0], g[1]) for g in games):
        nice = clean_name(name)
        # The fallback carries the universe id because a name in a non-Latin script
        # leaves nothing to build an address from. A shared literal ("game") would be
        # taken by whichever such game sorts first, and the next one to be added would
        # take it instead - moving a live page to a new address, which prune() then
        # deletes. The whole point of clean_name() is that an address does not move.
        key = slug(nice, f"game-{uid}")
        if key in taken:
            key = f"{key}-{uid}"
        taken[key] = uid
        out[uid] = (nice, key)
    return out


def short(n):
    """9400 -> '9.4K', so big numbers still fit on a phone."""
    n = n or 0
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.1f}".rstrip("0").rstrip(".") + unit
    return str(int(n))


def ago(ts, now=None):
    """A point in time -> 'today', '3 days ago', '2 months ago'."""
    if not ts:
        return ""
    d = ((now or time.time()) - ts) / 86400
    if d < 0:
        return "soon"
    if d < 1:
        return "today"
    if d < 2:
        return "yesterday"
    if d < 31:
        return f"{int(d)} days ago"
    if d < 365:
        # Rounded, not floored. Flooring understated every age by up to a month -
        # 59 days read as "1 month ago" and 89 days as "2 months ago" - which
        # always erred towards making things look fresher than they were. On a
        # site whose whole claim is that its numbers are recent, the rounding
        # should not lean that way. Capped at 11 so it never says "12 months"
        # when the next branch would call it a year.
        m = min(11, max(1, round(d / 30.4)))
        return f"{m} month{'s' if m > 1 else ''} ago"
    y = max(1, round(d / 365))
    return f"{y} year{'s' if y > 1 else ''} ago"


def when(ts):
    """A point in time -> 'Sat 14 Nov' (plus the year if it is not this year)."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    s = f"{d:%a} {d.day} {d:%b}"
    if d.year != datetime.now(timezone.utc).year:
        s += f" {d.year}"
    return s


def index_ok(c):
    """Is there enough real data on this game's page to be worth a place in Google?

    A page that only says "too new to say" is a thin page: it helps nobody who
    searched for it, and a site full of them makes Google trust the rest of the site
    less. These games still get a page, still appear in every list and still work; we
    simply leave them out of the sitemap and ask Google not to list them until the
    numbers arrive. The test is about how much we have *seen*, not how popular the
    game is:

      days  >= 3    enough history for the week to mean anything
      hours >= 48   we have really seen the game in a third of the week's 168 hours
    """
    a = c["a"]
    return a["days"] >= 3 and a["hours"] >= 48


# The short names players actually type into Google for a few games - "jjs player
# count", "tsb player count", "bss player count", "aotr likes" all turned up in
# Search Console. Written by hand, by slug, because nothing in Roblox's data says
# what a game is nicknamed. Add one only when people really search for it.
ALIASES = {
    "jujutsu-shenanigans": "JJS",
    "the-strongest-battlegrounds": "TSB",
    "bee-swarm-simulator": "BSS",
    "attack-on-titan-revolution": "AOTR",
    "bubble-gum-simulator-infinity": "BGSI",
    # The rest are the standard short names these games go by on their own wikis,
    # Discords and Reddit. Only ones the players themselves use - never invented.
    "tower-defense-simulator": "TDS",
    "toilet-tower-defense": "TTD",
    "pet-simulator-99": "PS99",
    "grow-a-garden": "GAG",
    "steal-a-brainrot": "SAB",
    "dress-to-impress": "DTI",
    "grand-piece-online": "GPO",
    "natural-disaster-survival": "NDS",
    "build-a-boat-for-treasure": "BABFT",
    "car-dealership-tycoon": "CDT",
    "lumber-tycoon-2": "LT2",
    "theme-park-tycoon-2": "TPT2",
    "tower-of-hell": "TOH",
    "murderers-vs-sheriffs": "MVS",
    "untitled-boxing-game": "UBG",
    "fling-things-and-people": "FTAP",
    "warrior-cats-ultimate-edition": "WCUE",
    "wild-horse-islands": "WHI",
    "flee-the-facility": "FTF",
    "survive-the-killer": "STK",
    "creatures-of-sonaria-survive-kaiju-animals": "CoS",
}


def search_key(c):
    """What the search boxes match against: the name plus its nickname, lower case,
    with apostrophes taken out so "sols rng" finds Sol's RNG. The browser strips the
    same characters from what was typed, so the two always compare like with like."""
    k = f'{c["name"]} {ALIASES.get(c["slug"], "")}'.lower().strip()
    return k.replace("'", "").replace("’", "")


def stamp(ts):
    """A reading's exact time -> '4:30 PM UTC on Wed 18 Nov'."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f"{d.hour % 12 or 12}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'} UTC on {when(ts)}"


def seo_title(*headlines):
    """A page title for Google, trimmed to a length it will actually show.

    Google cuts a title off at roughly 60 characters, and a title cut off mid-word
    looks broken in the results. Pass the fullest wording first and shorter fallbacks
    after it. Some Roblox game names are 40 characters on their own, which is why
    the shortest fallback matters.

    Each headline is tried with the site name and then WITHOUT it, before moving on
    to the next, shorter headline. So the brand is the first thing to go and the
    words people search for are the last. It used to be the other way round: every
    headline was tried with the brand first, so on 2 Dec 2026 273 of 277 questions
    pages had come down to "<game> Questions | PlayTime" - a title that answers
    nothing anybody types - when "<game> ... Is It Dead" fitted perfectly well
    without the brand. Google usually shows the site's name beside a result on its
    own, so " | PlayTime" is the cheapest eleven characters on the page to lose.
    """
    for h in headlines:
        # A headline that already names the site ("Privacy Policy - PlayTime") must
        # not have it added again: until 2 Dec 2026 four pages were titled
        # "... - PlayTime | PlayTime".
        if SITE in h and len(h) <= 62:
            return h
        if len(f"{h} | {SITE}") <= 62:
            return f"{h} | {SITE}"
        if len(h) <= 62:
            return h
    return min(headlines, key=len)


def questions_titles(name):
    """The title candidates for a game's questions page, fullest first.

    Two rules, both from Search Console (28 days to 5 Dec 2026: 112 questions
    pages shown, 538 impressions, ONE click):

    - **It must not target what the game page targets.** "Player Count" and
      "Best Time to Play" are the game page's title, and a second page of ours
      chasing the same words only competes with it. The questions page is now
      noindex as well (see build_site.py), but a title still says what a page
      is for, so it says "is it dead / still popular" and nothing else.
    - **It must not depend on optional data.** It used to name "Visits" only
      when that fetch had worked, so the same page changed title between
      builds. Only the name goes in now, so it is the same every build.
    """
    return [f"Is {name} Dead? Is It Still Popular?",
            f"Is {name} Dead? Still Popular?",
            f"Is {name} Dead?",
            f"{name} Questions"]


def _words(text):
    """Words in a piece of creators' text, the way the page shows it."""
    return len(text.split()) if text and says_something(text) else 0


def events_own_words(name, events, now):
    """How much on a game's events page is about THIS game rather than template.

    The creators' own words for the events the calendar lists (title, subtitle,
    description, cut exactly as event_item cuts them) plus ten for each fact
    the habits card can state, since each of those is one short sentence worked
    out from this game's own dates. Everything else on the page - the intro,
    the "last looked" line, the notes - is the same on every events page.

    Measured on 6 Dec 2026 across the 191 indexable events pages: median 91
    words of non-template text, and 140 of them under 100.
    """
    soon = sorted((e for e in (events or [])
                   if (e["end"] or e["start"] + 86400) >= now), key=lambda e: e["start"])
    n = 0
    for e in soon[:8]:
        desc = clean_desc(e.get("description") or "")[:900]
        n += len((e.get("title") or "").split()) + _words(e.get("subtitle") or "") + _words(desc)
    return n + 10 * event_habits(name, events, now).count("<li>")


# An events page is offered to Google only with something upcoming AND at least
# this much of its own (events_own_words). Chosen from the 6 Dec 2026 build: 191
# pages were indexable, 80 keeps about a third - the ones with real announcements
# on them - and drops the single-line ones Search Console showed earning nothing
# (848 impressions, 13 clicks across 50 events pages in 28 days).
EVENTS_MIN_OWN = 80


def passes_own_words(passes):
    """The creators' own words on a game's passes page: every pass name (the
    first six as cards, the rest in the table) and the descriptions of the six
    shown as cards, cut at 260 characters exactly as pass_card cuts them."""
    ps = sorted(passes or [], key=lambda p: p["price"])
    n = sum(len((p.get("name") or "").split()) for p in ps)
    for p in ps[:6]:
        n += len(clean_desc(p.get("description") or "")[:260].split())
    return n


# A passes page is offered to Google only with PASSES_MIN game passes and
# PASSES_MIN_OWN words of the creators' own. The rest of the page is the same
# few sentences on every passes page, so 100 creator words is a page of roughly
# 250 words in all. Measured 6 Dec 2026: 266 indexable before, 102 clear both;
# Search Console showed 707 impressions and 7 clicks across 70 passes pages.
PASSES_MIN = 3
PASSES_MIN_OWN = 100


def clip(text, limit=158):
    """Trims a meta description to the length Google will actually show."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "..."


def fit_desc(lead, extras, tail, limit=158):
    """A meta description built to fit, instead of written long and then cut.

    clip() trims to the length Google shows and marks the cut with an ellipsis.
    That is the right behaviour for prose it is handed, but it meant 96% of game
    pages and 47% of updates pages ended mid-phrase - and the phrase being eaten
    was always the last one, which is where the keywords were. Every game page
    was losing "busiest hours and best time to play" off the end of a sentence it
    had been given room for.

    So the pieces that must survive are stated: `lead` opens, `tail` closes, and
    the optional `extras` are added in the order given, each one only if what is
    left still fits around the tail. The result always ends on a full stop and
    never on an ellipsis, and the facts that drop out are the least important
    ones rather than the last ones.
    """
    lead, tail = lead.strip(), tail.strip()
    out = lead
    for e in extras:
        e = e.strip()
        if not e:
            continue
        if len(out) + 1 + len(e) + 1 + len(tail) <= limit:
            out += " " + e
    return (out + " " + tail).strip()


def icon_alt(name):
    """Alt text for a game's picture. Describes it, and says what kind of thing it is."""
    return f"{name} Roblox game icon"


def iso_day(ts):
    """A point in time -> '2026-10-31'. The form sitemaps and structured data want."""
    return datetime.fromtimestamp(ts, timezone.utc).date().isoformat()


def policy_day():
    """POLICY_DATE as a sitemap date. Derived, never typed twice.

    POLICY_DATE is written in words because the pages print it to be read. The
    sitemap and article:modified_time want the ISO form of the same day, and the
    two must not be able to drift, so it is parsed rather than repeated. A
    POLICY_DATE reworded by hand into something unparseable returns "" and the
    caller falls back, which is wrong but is not a false claim.
    """
    try:
        return datetime.strptime(POLICY_DATE, "%B %d, %Y").date().isoformat()
    except ValueError:
        return ""


def content_day(stamps, now, fallback, floor=""):
    """The day a page's own content last changed, from the moments that make it up.

    lastmod is supposed to mean "when this page's content last changed", and until
    1 Dec 2026 every game sub-page used the newest player-count reading instead -
    always minutes old, so the sitemap told Google that the whole site changed on
    every one of the four daily builds. That is not a small untruth: a lastmod
    nobody can rely on is one Google learns to ignore, and 1,185 pages all moving
    at once reads as churn rather than as a site being looked after.

    A game page is the defensible case and keeps the reading date: its averages,
    its trend and its verdict really are recomputed from new readings every day.
    The sub-pages are not - a game-pass page changes when the creators change a
    pass - so each one is dated from its own content instead.

    Anything missing, zero, or in the future is dropped rather than trusted: dates
    arrive from Roblox, and `_iso` already answers 0 for "no date". With nothing
    left to go on it falls back rather than inventing a date.

    The error this can make is being a little STALE, never too fresh, and that is
    the safe direction: lastmod is a hint and Google re-crawls regardless, whereas
    a page claiming to have changed when it has not is the thing being fixed here.

    `floor` is the day the page could first have existed, and it is not optional
    padding. Game passes are often years old - Natural Disaster Survival's were
    made in 2017 - and a page cannot have changed before it was first built, so
    without the floor the sitemap claimed a 2017 lastmod for a page written in
    November 2026. That is the same kind of untruth as stamping everything with
    today, pointing the other way, and it invites Google to treat a current page
    as ancient. ISO dates compare correctly as plain strings, so max() is enough.
    """
    good = [int(t) for t in stamps if t and 0 < int(t) <= now]
    day = iso_day(max(good)) if good else fallback
    return max(day, floor) if floor else day


def iso_moment(ts):
    """A point in time -> '2026-11-16T14:00:00Z'.

    What structured data wants for a moment, as opposed to iso_day() which is only
    the date. Always UTC and always says so with the Z, because the builder cannot
    know where the reader is and a time without a zone is a time nobody can place.
    """
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def thumb(name, url, alt="", cls="thumb", eager=False):
    """A game's square picture.

    eager=True is for the big picture at the top of a game page: it is the first thing
    a visitor sees, so letting the browser put it off (the default everywhere else)
    would only make the page feel slower to load.
    """
    if url:
        load = ('loading="eager" fetchpriority="high"' if eager
                else 'loading="lazy" fetchpriority="low"')
        return (f'<img class="{cls}" src="{html.escape(url)}" alt="{html.escape(alt)}" '
                f'width="256" height="256" {load} decoding="async">')
    letter = next((c for c in name if c.isalnum()), "?").upper()
    return f'<div class="{cls} ph" aria-hidden="true">{html.escape(letter)}</div>'


PERSON = ('<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="5" r="3"/>'
          '<path d="M2 15c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5z"/></svg>')


def trend_short(t):
    if t is None:
        return ""
    if t >= 5:
        return f'<span class="up">&#9650; {t:.0f}%</span>'
    if t <= -5:
        return f'<span class="down">&#9660; {-t:.0f}%</span>'
    return ""


def trend_html(t):
    if t is None:
        return '<span class="mut">Not enough history yet</span>'
    if t >= 5:
        return f'<span class="up">Growing ({t:+.0f}%)</span>'
    if t <= -5:
        return f'<span class="down">Shrinking ({t:+.0f}%)</span>'
    return '<span class="mut">Steady</span>'


# A Share button (1 Jan 2027, owner's request). It shares the page's canonical
# address: the phone's own share sheet where the browser has one, otherwise the
# address is copied and the button says so. CHROME_JS binds every [data-share] by
# delegation, so a copy added anywhere needs no script. Nothing is sent to us or to
# anybody else: no counter, no third-party share widget.
SHARE_BTN = '<button class="fav" type="button" data-share>Share</button>'


def tile(c, i=0, href=None, meta=None):
    """One game as a tile.

    href and meta exist so a row of tiles can point somewhere other than the game
    page and say something other than the player count - the updates pages use
    both. They default to what every other row on the site shows, so a caller that
    does not care about either writes nothing.
    """
    # --glow is the hue of this game's own picture, so the glow behind the tile is
    # the game's colour. Left off entirely when the picture has no colour in it, so
    # that the stylesheet's fallback (the site accent) takes over.
    glow = "" if c.get("hue") is None else f';--glow:{c["hue"]}'
    if meta is None:
        meta = (f'<span title="Typical players over the last 7 days">{PERSON} '
                f'{short(c["avg"])}</span>{trend_short(c["trend"])}')
    return (f'<li style="--i:{min(i, 14)}{glow}" data-n="{html.escape(search_key(c))}" data-s="{c["slug"]}">'
            f'<a class="tile" href="{href or "/game/" + c["slug"]}">'
            f'{thumb(c["name"], c["icon"], icon_alt(c["name"]))}'
            f'<span class="tname">{html.escape(c["name"])}</span>'
            f'<span class="tmeta">{meta}</span></a></li>')


def grid(cards, gid="", href=None, meta=None):
    """A row of game tiles. href and meta, when given, are functions of the card."""
    idattr = f' id="{gid}"' if gid else ""
    return (f'<ul class="grid"{idattr}>'
            + "".join(tile(c, i,
                           href(c) if href else None,
                           meta(c) if meta else None)
                      for i, c in enumerate(cards))
            + '</ul>')


def view_toggle():
    """The grid/list switch. Grid is the default; the choice is remembered per browser
    and applies to every list of games on the site, because it only sets an attribute
    on the page that the stylesheet reads."""
    return ('<div class="vtog" role="group" aria-label="How to show the games">'
            f'<button type="button" data-v="grid" aria-pressed="true" title="Grid">{ICON_GRID}'
            '<span class="sr">Grid</span></button>'
            f'<button type="button" data-v="list" aria-pressed="false" title="List">{ICON_LIST}'
            '<span class="sr">List</span></button></div>')


def ask_html(lede="Showing the most popular games first."):
    """The busy / quiet / just-browsing chooser. Used on the homepage and on every
    category page, where it narrows that category only."""
    # The three chips became Busy now / Quiet now / Popular in the header bar, where
    # they are on every page instead of halfway down one. What is left is the two
    # lines the filter writes into: which games are being shown, and the admission
    # when nothing is properly quiet and the band had to be widened to find any.
    return ('<div id="asknote" class="note" hidden></div>'
            f'<p id="asktxt" class="mut small">{lede}</p>')


def ask_js(cards, grid_id="all"):
    """The script behind ask_html(), pointed at one grid of games."""
    data = [{"s": c["slug"], "n": c["name"], "i": c["icon"] or "", "a": c["avg"], "l": c["levels"]}
            for c in cards]
    return (f'<script>{SHARED_JS}</script><script>'
            + HOME_JS.replace("__GAMES__", jsdata(data)).replace("__GRID__", grid_id)
            + '</script>')


def row_head(title, extra=""):
    """The bar that sits above every grid of games: a heading on the left, the
    count and the grid/list switch on the right. Pass an empty title on pages
    whose <h1> already names the list, so it is not said twice."""
    return (f'<div class="rowhead">{f"<h2>{title}</h2>" if title else "<span></span>"}'
            f'<div class="actions" style="margin:0">{extra}{view_toggle()}</div></div>')


def jsdata(obj):
    """JSON that is safe to drop inside a <script> tag."""
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def contact_html():
    if not CONTACT:
        return ""
    e = html.escape(CONTACT)
    return f'<h2>Contact</h2><p>Questions or problems? Email <a href="mailto:{e}">{e}</a>.</p>'


def foot_contact():
    """The same address at the very bottom of every page (19 Nov 2026, owner's
    call: it was a section inside the Terms of Service, which is the last place
    somebody with a question would think to look). About and the Privacy Policy
    keep their own Contact heading - a privacy policy that cannot be replied to is
    not much of one - but the Terms no longer carry one, because the foot of the
    page is on that page too."""
    if not CONTACT:
        return ""
    e = html.escape(CONTACT)
    return f' Questions or problems? Email <a href="mailto:{e}">{e}</a>.'
