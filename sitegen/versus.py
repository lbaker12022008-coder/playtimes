# Part of build_site.py: the "<Game A> vs <Game B>" pages at /vs/<a>-vs-<b>.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

"""Head-to-head pages for a short, hand-picked list of rival games.

WHY SO FEW. With a few hundred games there are tens of thousands of possible
pairs, and a page for each would be a textbook doorway-page pattern: thousands of
near-identical pages that exist only to catch a search. The SEO audit of 2 Dec
2026 said build "only a curated set of about 10-15 same-genre rival pairs, judged
on a month of Search Console before adding more". So the list is written by hand
(VS_PAIRS) and capped (VS_MAX). The interactive /compare tool still covers every
other pair, and its ?a=&b= addresses stay out of the index.

HOW A PAIR IS CHOSEN. A pair goes in VS_PAIRS only when people really set the two
games against each other: the same kind of game, played by the same kind of
player, often the one somebody leaves the other for. Most are the same Roblox
genre; the two that are not (Murder Duels vs Murderers VS Sheriffs, BedWars vs
Arsenal) are labelled differently by Roblox but are played as the same thing.
Every game in the list is already in games.txt, so it is Minimal or Mild.

WHEN A PAIR IS BUILT. Writing a pair down is not enough. vs_ok() must pass for
BOTH games, every build:
  - the game has a page this build (it is in `cards`) and index_ok() says it is
    worth a place in Google,
  - we have at least VS_MIN_DAYS whole days of its daily figures, so a 7-day
    trend and a history chart both mean something,
  - it has a 7-day trend and enough of its week seen for week_facts().
and the two must be within VS_MAX_RATIO of each other in size, because a page
saying "one has 40 times the players of the other" answers a question nobody
asks and draws one line flat along the bottom of every chart.
A pair that fails is simply not built - never a page with nothing to say - and
prune() removes its old page. If a game is renamed its slug moves and so does
the address of every pair it is in; that is the same trade the game pages make.

WHAT IS ON THE PAGE. Every number is one this site worked out itself, with the
estimate/observation line kept: "typical" is a 7-day average (an estimate),
"highest seen" is one real reading (an observation). Hours are UTC in the HTML
and the browser adds the reader's own clock underneath, as /busiest-hours does.
"""

# (first, second) by slug. The order is the order in the address, and it never
# changes, so an address stays the same from build to build.
VS_PAIRS = [
    ("adopt-me", "brookhaven-rp"),
    ("brookhaven-rp", "berry-avenue-rp"),
    ("adopt-me", "welcome-to-bloxburg"),
    ("grow-a-garden", "steal-a-brainrot"),
    ("blox-fruits", "grand-piece-online"),
    ("the-strongest-battlegrounds", "jujutsu-shenanigans"),
    ("fisch", "fish-it"),
    ("doors", "the-mimic"),
    ("rivals", "arsenal"),
    ("bedwars", "arsenal"),
    ("tower-defense-simulator", "toilet-tower-defense"),
    ("flee-the-facility", "survive-the-killer"),
    ("murder-duels", "murderers-vs-sheriffs"),
    ("dress-to-impress", "royale-high"),
    ("pet-simulator-99", "bubble-gum-simulator-infinity"),
]
VS_MAX = 15            # never more than this many pages, whatever the list grows to
VS_MIN_DAYS = 14       # whole days of daily figures each game needs
VS_MAX_RATIO = 25      # the bigger game may be at most this many times the smaller
VS_CHART_DAYS = 30     # days shown on the side-by-side history chart

_VS_CACHE = {}


def vs_ok(c):
    """Has this game enough behind it to stand on one side of a vs page?"""
    a = c["a"]
    return (index_ok(c) and len(a["daily"]) >= VS_MIN_DAYS and a["days"] >= VS_MIN_DAYS
            and c["trend"] is not None and week_facts(c["week"]) is not None)


def vs_pairs(cards):
    """[(card_a, card_b)] for every listed pair that passes this build. Worked out
    once per build: the game pages ask for it too, to link their own pairs."""
    key = id(cards)
    if key not in _VS_CACHE:
        by = {c["slug"]: c for c in cards}
        out = []
        for sa, sb in VS_PAIRS:
            ca, cb = by.get(sa), by.get(sb)
            if not (ca and cb and vs_ok(ca) and vs_ok(cb)):
                continue
            big, small = max(ca["avg"], cb["avg"]), max(min(ca["avg"], cb["avg"]), 1)
            if big / small > VS_MAX_RATIO:
                continue
            out.append((ca, cb))
        _VS_CACHE.clear()
        _VS_CACHE[key] = out[:VS_MAX]
    return _VS_CACHE[key]


def vs_url(ca, cb):
    return f'/vs/{ca["slug"]}-vs-{cb["slug"]}'


def vs_title_words(ca, cb):
    return f'{ca["name"]} vs {cb["name"]}'


def vs_links_html(card, cards):
    """A line under "Similar games" on a game page: the vs pages this game is in."""
    mine = [(a, b) for a, b in vs_pairs(cards) if card["slug"] in (a["slug"], b["slug"])]
    if not mine:
        return ""
    links = " &middot; ".join(
        f'<a href="{vs_url(a, b)}">Compare with '
        f'{html.escape((b if a["slug"] == card["slug"] else a)["name"])}</a>'
        for a, b in mine)
    return f'<p class="small">{links}</p>'


def vs_list_html(cards):
    """"Popular comparisons" for /compare: every vs page that was built."""
    pairs = vs_pairs(cards)
    if not pairs:
        return ""
    return ('<h2 style="margin-top:28px">Popular comparisons</h2>'
            '<p class="mut small">Games people often pick between, side by side.</p><ul>'
            + "".join(f'<li><a href="{vs_url(a, b)}">{html.escape(vs_title_words(a, b))}</a></li>'
                      for a, b in pairs)
            + '</ul>')


def day_profile(week):
    """A game's typical day: each UTC hour averaged over the seven days of its week."""
    out = []
    for h in range(24):
        vals = [week[d][h] for d in range(7) if week[d][h] is not None]
        out.append(sum(vals) / len(vals) if vals else None)
    return out


def _shares(prof):
    """The typical day as a share (0-100) of its own busiest hour."""
    top = max((v for v in prof if v is not None), default=0) or 1
    return [None if v is None else round(v / top * 100) for v in prof]


def _times(ratio):
    """How much bigger, in words a nine-year-old can read."""
    if ratio < 1.1:
        return None
    if ratio < 2:
        return f"about {round((ratio - 1) * 100)}% more players than"
    return f"about {ratio:.1f} times as many players as"


def _trend_words(t):
    if t >= 5:
        return f"up {t:.0f}% on the week before"
    if t <= -5:
        return f"down {-t:.0f}% on the week before"
    return f"level with the week before ({t:+.0f}%)"


def vs_rhythm_chart(ca, cb):
    """Two typical days on one chart, each as a share of its own busiest hour.

    A share rather than a player count, because this chart is about WHEN, and two
    games of different sizes on one player scale would flatten the smaller one's
    shape into a line along the bottom. The real counts are in the readout.
    """
    pa, pb = day_profile(ca["week"]), day_profile(cb["week"])
    sa, sb = _shares(pa), _shares(pb)
    hrs = [h for h in range(24) if sa[h] is not None and sb[h] is not None]
    if len(hrs) < 12:
        return ""
    w, h = 600, 180
    x = lambda i: round(i / (len(hrs) - 1) * w, 1)
    y = lambda v: round(GRAPH_PAD_TOP + (100 - v) / 100 * (h - GRAPH_PAD_TOP - GRAPH_PAD_BOT), 1)
    la = " ".join(f"{x(i)},{y(sa[hr])}" for i, hr in enumerate(hrs))
    lb = " ".join(f"{x(i)},{y(sb[hr])}" for i, hr in enumerate(hrs))
    na, nb = html.escape(ca["name"]), html.escape(cb["name"])
    svg = (f'<svg class="hist" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" '
           f'aria-label="A typical day of {na} and {nb}, hour by hour in UTC">'
           f'<polyline points="{la}" fill="none" stroke="var(--acc)" stroke-width="2.5" '
           f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"/>'
           f'<polyline points="{lb}" fill="none" stroke="var(--alt)" stroke-width="2.5" '
           f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"/>'
           f'</svg>')
    texts = [f'<b>{hour12(hr)} UTC</b> &middot; {na} about <b>{round(pa[hr]):,}</b> '
             f'&middot; {nb} about <b>{round(pb[hr]):,}</b>' for hr in hrs]
    behind, front = graph_frame(h, None, [0, 25, 50, 75, 100], y, [], lab=lambda t: f"{t}%")
    return (scrub(svg, h, hrs, [[y(sa[hr]), y(sb[hr])] for hr in hrs], texts, ["acc", "alt"],
                  pre=behind, post=front, cls="gax gnod")
            + '<div class="axis"><span>12 AM</span><span>6 AM</span><span>12 PM</span>'
              '<span>6 PM</span></div>')


def vs_history(ca, cb):
    """The last few weeks, day by day, both games on ONE player scale from zero.

    One scale on purpose: this is the chart that answers "which has more", and the
    gap between the lines is that answer. Days missing for either game are left out
    rather than guessed. Returns (chart html, table html), or ("", "") when the two
    share too few days.
    """
    da, db_ = dict(ca["a"]["daily"]), dict(cb["a"]["daily"])
    days = sorted(set(da) & set(db_))[-VS_CHART_DAYS:]
    if len(days) < 7:
        return "", ""
    lo, top, ticks = nice_scale([da[d] for d in days] + [db_[d] for d in days], zero=True)
    w, h = 600, 180
    x = lambda i: round(i / (len(days) - 1) * w, 1)
    y = lambda v: round(GRAPH_PAD_TOP + (top - v) / (top - lo)
                        * (h - GRAPH_PAD_TOP - GRAPH_PAD_BOT), 1)
    la = " ".join(f"{x(i)},{y(da[d])}" for i, d in enumerate(days))
    lb = " ".join(f"{x(i)},{y(db_[d])}" for i, d in enumerate(days))
    na, nb = html.escape(ca["name"]), html.escape(cb["name"])
    svg = (f'<svg class="hist" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" '
           f'aria-label="Typical players in {na} and {nb} for each of the last {len(days)} days">'
           f'<defs>{wash("gwvs", "acc", .26)}</defs>'
           f'<polygon points="0,{y(0)} {la} {w},{y(0)}" fill="url(#gwvs)"/>'
           f'<polyline points="{la}" fill="none" stroke="var(--acc)" stroke-width="2.5" '
           f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"/>'
           f'<polyline points="{lb}" fill="none" stroke="var(--alt)" stroke-width="2.5" '
           f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"/>'
           f'</svg>')
    texts = [f'<b>{when(d)}</b> &middot; {na} <b>{da[d]:,}</b> &middot; {nb} <b>{db_[d]:,}</b>'
             for d in days]
    behind, front = graph_frame(h, days, ticks, y,
                                [(da[days[-1]], "acc"), (db_[days[-1]], "alt")])
    chart = scrub(svg, h, days, [[y(da[d]), y(db_[d])] for d in days], texts, ["acc", "alt"],
                  pre=behind, post=front, cls="gax")
    rows = "".join(f'<tr><td>{when(d)}</td><td>{da[d]:,}</td><td>{db_[d]:,}</td></tr>'
                   for d in reversed(days))
    table = (f'<details><summary>Every day as a table</summary><div class="wrap">'
             f'<table class="tbl"><thead><tr><th>Day</th><th>{na}</th><th>{nb}</th></tr></thead>'
             f'<tbody>{rows}</tbody></table></div></details>')
    return chart, table


def vs_page(ca, cb, pairs):
    """The whole page for one pair. `pairs` is every pair built this time, for the
    "More comparisons" list. Returns (html, lastmod day)."""
    A, B = ca["name"], cb["name"]
    na, nb = html.escape(A), html.escape(B)
    aa, ab = ca["a"], cb["a"]
    fa, fb = week_facts(ca["week"]), week_facts(cb["week"])
    url = vs_url(ca, cb)

    # Who is bigger, from the 7-day typical count (an average, so an estimate).
    big, small = (ca, cb) if ca["avg"] >= cb["avg"] else (cb, ca)
    more = _times(big["avg"] / max(small["avg"], 1))
    if more:
        short_answer = f'{big["name"]} has {more} {small["name"]}.'
        answer = f'{big["name"]} has {more} {small["name"]} at a typical moment.'
    else:
        short_answer = f'{A} and {B} have about the same number of players.'
        answer = f'{A} and {B} have about the same number of players at a typical moment.'
    answer_nums = (f'Over the last 7 days a typical moment had about {ca["avg"]:,} people in '
                   f'{A} and {cb["avg"]:,} in {B}.')

    # The rhythm of a day: when each is at its own busiest, and how far apart.
    pa, pb = day_profile(ca["week"]), day_profile(cb["week"])
    sa, sb = _shares(pa), _shares(pb)
    ha = max((h for h in range(24) if pa[h] is not None), key=lambda h: pa[h])
    hb = max((h for h in range(24) if pb[h] is not None), key=lambda h: pb[h])
    shift = (hb - ha) % 24
    if shift > 12:
        shift -= 24
    if shift == 0:
        rhythm = (f'Both games are at their busiest around the same time of day, about '
                  f'{hour12(ha)} UTC.')
    else:
        rhythm = (f'{A} is usually busiest around {hour12(ha)} UTC and {B} around '
                  f'{hour12(hb)} UTC. So {B} peaks about {abs(shift)} hour'
                  f'{"s" if abs(shift) != 1 else ""} {"later" if shift > 0 else "earlier"}.')
    both_q = [h for h in range(24) if sa[h] is not None and sb[h] is not None]
    calm = min(both_q, key=lambda h: max(sa[h], sb[h])) if both_q else None
    calm_txt = (f'If you play both, the hour that is quiet for both at once is around '
                f'{hour12(calm)} UTC. Then {A} is at about {sa[calm]}% of its busiest and '
                f'{B} at about {sb[calm]}%.' if calm is not None else "")

    # Growing or shrinking: the plain 7-day change, the same figure as /growing.
    ta, tb = ca["trend"], cb["trend"]
    if abs(ta - tb) < 5:
        grow = (f'Neither is pulling ahead. {A} is {_trend_words(ta)}, '
                f'and {B} is {_trend_words(tb)}.')
    else:
        lead_, lag = (ca, cb) if ta > tb else (cb, ca)
        grow = (f'{lead_["name"]} is doing better this week. It is '
                f'{_trend_words(lead_["trend"])}, while {lag["name"]} is '
                f'{_trend_words(lag["trend"])}.')

    def peak_line(c):
        a = c["a"]
        return (f'The most people we have ever seen in {c["name"]} at once is '
                f'{a["peak"]:,}, on {when(a["peak_at"])}.')

    if ca["genre"] and ca["genre"] == cb["genre"] and ca["genre"] != "All":
        kind = f'Roblox lists both as {html.escape(ca["genre"].lower())} games.'
    else:
        kind = " ".join(f'Roblox lists {html.escape(c["name"])} as '
                        f'{html.escape((c["genre"] or "uncategorised").lower())}.'
                        for c in (ca, cb) if c["genre"] and c["genre"] != "All")

    def cell(*parts):
        return "<br>".join(parts)

    def small_(t):
        return f'<span class="mut small">{t}</span>'

    rows = [
        ("Players at a typical moment", f'{ca["avg"]:,}', f'{cb["avg"]:,}',
         "average over the last 7 days"),
        ("Latest player count", cell(f'{aa["latest"][1]:,}', small_(when(aa["latest"][0]))),
         cell(f'{ab["latest"][1]:,}', small_(when(ab["latest"][0]))), "one real reading"),
        ("Highest we have seen", cell(f'{aa["peak"]:,}', small_(when(aa["peak_at"]))),
         cell(f'{ab["peak"]:,}', small_(when(ab["peak_at"]))), "one real reading"),
        ("Change on the week before", f'{ta:+.0f}%', f'{tb:+.0f}%', "7 days against 7"),
        ("Busiest hour (UTC)", f'{DAYS[fa["busy"][0]][:3]} {hour12(fa["busy"][1])}',
         f'{DAYS[fb["busy"][0]][:3]} {hour12(fb["busy"][1])}', "a typical week"),
        ("Quietest hour (UTC)", f'{DAYS[fa["quiet"][0]][:3]} {hour12(fa["quiet"][1])}',
         f'{DAYS[fb["quiet"][0]][:3]} {hour12(fb["quiet"][1])}', "a typical week"),
    ]
    if fa["busy_day"] is not None and fb["busy_day"] is not None:
        rows.append(("Busiest day", DAYS[fa["busy_day"]], DAYS[fb["busy_day"]], "a typical week"))
    rows.append(("Player counts collected", f'{ca["samples"]:,}', f'{cb["samples"]:,}',
                 f'since {when(min(aa["first"], ab["first"]))}'))
    table = ('<div class="wrap"><table class="tbl vstbl"><thead><tr><th></th>'
             f'<th><a href="/game/{ca["slug"]}">{na}</a></th>'
             f'<th><a href="/game/{cb["slug"]}">{nb}</a></th></tr></thead><tbody>'
             + "".join(f'<tr><th>{k}<br>{small_(note)}</th><td>{va}</td><td>{vb}</td></tr>'
                       for k, va, vb, note in rows)
             + '</tbody></table></div>')

    hist_chart, hist_table = vs_history(ca, cb)
    rhythm_chart = vs_rhythm_chart(ca, cb)
    key = (f'<p class="hleg"><span class="k acc"></span>{na} '
           f'<span class="k alt"></span>{nb}</p>')
    cmp_link = (f'/compare?a={html.escape(ca["slug"])}&amp;b={html.escape(cb["slug"])}')

    def hour_of(f, k):
        return f'{DAYS[f[k][0]]} around {hour12(f[k][1])} UTC'

    others = [(a, b) for a, b in pairs if vs_url(a, b) != url]

    body = (
        f'<div class="hero vshero"><div class="vsicons">'
        f'{thumb(A, ca["icon"], icon_alt(A), eager=True)}<b aria-hidden="true">vs</b>'
        f'{thumb(B, cb["icon"], icon_alt(B), eager=True)}</div>'
        f'<h1>{na} vs {nb}: which has more players?</h1>'
        f'<p class="lede">{html.escape(answer)} {html.escape(answer_nums)}</p>'
        f'<p class="mut small">Two Roblox games we track, compared using the player '
        f'counts we take ourselves, about three times an hour. {kind}</p></div>'
        f'<div class="bento">'
        f'<div class="sp7 card"><h2>{na} and {nb} side by side</h2>{table}'
        f'<p class="mut small">&ldquo;Typical&rdquo; is our average, so it is a good guess. '
        f'&ldquo;Highest we have seen&rdquo; and the latest count are single readings we '
        f'really took.</p></div>'
        f'<div class="sp5 card"><h2>Which is growing?</h2><p>{html.escape(grow)}</p>'
        f'<p>{html.escape(peak_line(ca))} {html.escape(peak_line(cb))}</p>'
        f'<p class="small"><a href="/game/{ca["slug"]}">{na} player count</a> &middot; '
        f'<a href="/game/{cb["slug"]}">{nb} player count</a></p></div>'
        + (f'<div class="card"><h2>{na} vs {nb} player count, day by day</h2>'
           f'{key}{hist_chart}<p class="mut small">Typical players each day, both on the '
           f'same scale, starting at zero. Drag across the graph to read any day.</p>'
           f'{hist_table}</div>' if hist_chart else "")
        + (f'<div class="sp7 card"><h2>When each one is busy</h2>{key}{rhythm_chart}'
           f'<p class="mut small">A typical day in UTC. Each line is that game against its '
           f'own busiest hour, so you can see when each one fills up, whatever its size.</p>'
           f'</div>' if rhythm_chart else "")
        + f'<div class="sp5 card"><h2>Best times to play</h2><p>{html.escape(rhythm)}</p>'
          f'<p>{html.escape(calm_txt)}</p>'
          f'<p>{na} is quietest on {hour_of(fa, "quiet")}. {nb} is quietest on '
          f'{hour_of(fb, "quiet")}.</p><p class="mut small" id="vstz"></p>'
          f'<p><a class="btn" href="{cmp_link}">Compare them hour by hour</a></p></div>'
        + f'<div class="card"><h2>Common questions</h2>'
          f'<h3>Which is more popular, {na} or {nb}?</h3>'
          f'<p>{html.escape(answer)} {html.escape(answer_nums)}</p>'
          f'<h3>Is {na} or {nb} growing faster?</h3><p>{html.escape(grow)}</p>'
          f'<h3>When is {na} busiest, and when is {nb}?</h3>'
          f'<p>{na} is busiest on {hour_of(fa, "busy")}. {nb} is busiest on '
          f'{hour_of(fb, "busy")}.</p></div>'
        + '</div>'
        + row_head("The two games") + grid([ca, cb])
        + (('<h2 style="margin-top:28px">More comparisons</h2><ul>'
            + "".join(f'<li><a href="{vs_url(a, b)}">{html.escape(vs_title_words(a, b))}</a></li>'
                      for a, b in others) + '</ul>') if others else "")
        + '<p><a href="/compare">Compare any two games</a> &middot; '
          '<a href="/">&larr; All Roblox player counts</a></p>'
        + f'<script>{SHARED_JS}</script><script>'
          "Array.prototype.forEach.call(document.querySelectorAll('[data-scrub]'),scrubChart);"
          f'var VZ={jsdata([fa["busy"][0], fa["busy"][1], fb["busy"][0], fb["busy"][1]])},'
          f'VN={jsdata([A, B])};'
          '(function(){var o=tzOff();function loc(d,h){var t=h+o;'
          'while(t<0){t+=24;d=(d+6)%7}while(t>=24){t-=24;d=(d+1)%7}return DAY[d]+" around "+fmt(t)}'
          'var n=$("vstz");if(n)n.innerHTML="On your own clock, "+esc(VN[0])+" is busiest on <b>"+'
          'loc(VZ[0],VZ[1])+"</b> and "+esc(VN[1])+" on <b>"+loc(VZ[2],VZ[3])+"</b>."})();</script>')

    desc = fit_desc(short_answer,
                    [grow,
                     f'Peaks seen: {aa["peak"]:,} and {ab["peak"]:,}.'],
                    "Busiest hours and player graphs for both.")
    mod = iso_day(max(aa["last"], ab["last"]))
    schema = [{"@type": "WebPage", "name": f"{A} vs {B}",
               "url": abs_url(url), "dateModified": mod,
               "about": [{"@type": "VideoGame", "name": c["name"],
                          "url": abs_url(f'/game/{c["slug"]}')} for c in (ca, cb)]}]
    out = page(
        seo_title(f"{A} vs {B}: Which Has More Players?",
                  f"{A} vs {B}: Player Count Compared",
                  f"{A} vs {B} Player Count",
                  f"{A} vs {B}"),
        body, desc, wide=True, banner=ca["banner"], canon=url,
        image=ca["banner"] or ca["icon"] or "",
        trail=[("All games", "/"), ("Compare", "/compare"), (f"{A} vs {B}", url)],
        schema=schema, modified=mod)
    return out, mod
