# Part of build_site.py: The sections of a game page: facts, hours, history, questions, structured data,
# description, events.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- page sections
#
# Everything from here to clean_desc() writes a game's numbers straight into the
# page as plain HTML. The charts and the countdown are still drawn by the browser in
# the visitor's own timezone, but a search engine (or anyone with JavaScript switched
# off) now reads the same facts without running a single line of code.
# Times in this section are always UTC and always labelled as such, because the
# builder cannot know where the reader is.

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def hour12(h):
    """17 -> '5 PM'."""
    return f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"


def band_of(week):
    """The five busy-ness thresholds for one game: the same split the browser uses."""
    vals = sorted(v for row in week for v in row if v is not None)
    if not vals:
        return lambda v: 0
    q = [vals[int(p * (len(vals) - 1))] for p in (.2, .4, .6, .8)]
    return lambda v: 0 if v is None else 1 + sum(1 for t in q if v > t)


def week_facts(week):
    """The headline facts about a game's week, worked out here instead of in the browser.

    Returns None when we have not seen enough of the week to say anything, and
    otherwise the busiest and quietest hour, the quietest hour that is still in the
    daytime, and the busiest and quietest whole day. All in UTC.
    """
    cells = [(d, h, v) for d in range(7) for h, v in enumerate(week[d]) if v is not None]
    if len(cells) < 12:
        return None
    busy = max(cells, key=lambda c: c[2])
    quiet = min(cells, key=lambda c: c[2])
    day_cells = [c for c in cells if 8 <= c[1] <= 21]
    by_day = {}
    for d, _, v in cells:
        by_day.setdefault(d, []).append(v)
    means = {d: sum(v) / len(v) for d, v in by_day.items() if len(v) >= 6}
    return {"busy": busy, "quiet": quiet,
            "day_quiet": min(day_cells, key=lambda c: c[2]) if day_cells else None,
            "busy_day": max(means, key=means.get) if means else None,
            "quiet_day": min(means, key=means.get) if means else None,
            "covered": len(cells),
            # Weekend lift and the like, set by analyze() for this very grid, or
            # None before HABIT_DAYS whole days. See day_habits().
            "habits": SITE_HABITS.get(id(week))}


def swing_text(name, f):
    """How much the time of day actually matters for this game.

    The whole site answers "when should I play", and until now no page anywhere
    said whether the answer was worth acting on. Some games are five times busier
    at their peak than at their lowest point; others barely move all week, and
    somebody reading about one of those deserves to be told that picking a moment
    will not change much.

    It is arithmetic on the two numbers printed directly above it, nothing more,
    so it cannot disagree with them and it claims nothing new. Both are averages,
    so the wording keeps "about" and "typical" on it - see "Estimate vs
    observation". The quietest hour can be zero on a game we have barely seen, so
    a ratio is only drawn when there is something to divide by.
    """
    if not f:
        return ""
    # The game's own habits follow the swing, each saying something only this
    # game's numbers can - see weekend_text().
    tail = " ".join(t for t in (weekend_text(f.get("habits")),
                                time_of_day_text(f.get("habits"))) if t)
    bv, qv = f["busy"][2], f["quiet"][2]
    if qv < 1 or bv <= qv:
        return tail
    r = bv / qv
    if r >= 3:
        verdict = "so picking your moment makes a big difference"
    elif r >= 1.8:
        verdict = "so it is worth picking your moment"
    else:
        verdict = f"so {html.escape(name)} is fairly steady whenever you play"
    how = f"{r:.0f}" if r >= 10 else f"{r:.1f}"
    out = f'At its busiest there are about <b>{how} times</b> as many players as at its quietest'
    # Against the median game's gap, so "3.8 times" says whether that is a lot
    # for a game on this site. 30% either side of the median, about the top and
    # bottom fifth of games, replaces the fixed verdict; in between it stays.
    M = site_habit("swing")
    if M and r >= M * 1.3:
        out += (f". Most games we track swing about {M:.1f} times, so picking your "
                f"moment matters more here than usual.")
    elif M and r <= M / 1.3:
        out += (f". Most games we track swing about {M:.1f} times, so "
                f"{html.escape(name)} is steadier through the day than most.")
    else:
        out += f", {verdict}."
    return out + (" " + tail if tail else "")


def weekend_text(h):
    """"A typical Saturday or Sunday has about 1.8 times as many players as a
    weekday. That makes it more of a weekend game than most we track." - or "".

    Compared with the median of every game, because "1.8 times" alone does not
    tell a reader whether that is a lot: almost every game is busier at the
    weekend (median 1.50x, measured 8 Dec 2026). The bands are +-12% around that
    median, which puts roughly the top and bottom quarter of games outside it.
    An estimate from typical moments, so it says "typical" and "about". The days
    are UTC days, as everywhere a page states a day without a clock.
    """
    L = (h or {}).get("weekend")
    if L is None:
        return ""
    if L <= 0.95:
        return ("Weekdays are a little busier than weekends here, which is rare "
                "among the games we track.")
    if L < 1.05:
        return ("Weekends are about as busy as weekdays. Most games we track get "
                "busier at the weekend, so this one is unusual.")
    out = (f"A typical Saturday or Sunday has about {L:.1f} times as many players "
           f"as a weekday")
    M = site_habit("weekend")
    if not M:
        return out + "."
    if L >= M * 1.12:
        return out + ". That makes it more of a weekend game than most we track."
    if L <= M / 1.12:
        return out + ". That is a smaller weekend jump than most games we track get."
    return out + ", about normal for the games we track."


def steady_text(h):
    """How far a typical moment moves from one weekday to the next, against the
    median game - or "". Weekdays only, see day_habits(). Bands: under 0.8x the
    median is steadier than most, over 1.25x is a bigger swing."""
    S = (h or {}).get("steady")
    if S is None:
        return ""
    pct = f"{S * 100:.0f}%" if S >= 0.01 else "less than 1%"
    out = f"From one weekday to the next, a typical moment usually moves by about {pct}"
    M = site_habit("steady")
    if not M:
        return out + "."
    if S <= M * 0.8:
        return out + ". That is steadier than most games we track."
    if S >= M * 1.25:
        return out + ". That is a bigger swing than most games we track."
    return out + ", about the same as most games we track."


def time_of_day_text(h):
    """"It fills up most around 2 AM UTC, about 9 hours later in the day than most
    games we track." - or "" when it peaks near everybody else.

    Most games we track peak within an hour or two of each other, and that
    curve is flat across the late afternoon, so an hour or two of difference is
    noise. Only a gap of 4+ hours is named, and only when the game really is
    quieter at the usual busy hour (85% of its own peak or less), so a game
    with a flat day is never told it keeps different hours.
    """
    prof = (h or {}).get("hourly")
    sp = site_habit("hourly")
    if not prof or sp is None:
        return ""
    gp = max(range(24), key=lambda x: prof[x])
    diff = (gp - sp + 12) % 24 - 12
    if abs(diff) < 4 or prof[sp] > 0.85 * prof[gp]:
        return ""
    return (f"Across a typical day it fills up most around {hour12(gp)} UTC, about "
            f"{abs(diff)} hours {'earlier' if diff < 0 else 'later'} than most games "
            f"we track.")


def short_answer(name, f):
    """The two sentences at the top of a game page, written by the builder.

    The browser rewrites them in the visitor's own timezone a moment later. Writing
    them here first means the page is never blank, never jumps about as it loads, and
    says something real to a search engine that does not run scripts.
    """
    if not f:
        return ('<span class="mut">We have not seen enough of '
                f'{html.escape(name)}&rsquo;s week yet to name its busiest and '
                'quietest hours. Check back in a day or two.</span>', "")
    bd, bh, bv = f["busy"]
    qd, qh, qv = f["quiet"]
    return (f'Busiest: <b>{DAYS[bd]} around {hour12(bh)}</b> '
            f'<span class="mut">UTC</span> &ndash; about {bv:,} players.',
            f'Quietest: <b>{DAYS[qd]} around {hour12(qh)}</b> '
            f'<span class="mut">UTC</span> &ndash; about {qv:,} players.')


def peak_note(a):
    """", when a typical moment was about 96,000" - or "" when that adds nothing.

    Only written where the all-time peak towers over today's typical count (3x or
    more, which is 45% of games), because that is the pairing a reader cannot make
    sense of on its own. Below that the two numbers already sit together sensibly
    and the extra clause would be noise.
    """
    if not a.get("peak_day") or not a["avg7"] or a["peak"] < a["avg7"] * 3:
        return ""
    return f', when a typical moment was about {a["peak_day"]:,}'


def stale_note(a):
    """" - older than usual; we have had no newer count since".

    It names no cause on purpose. A reading can go stale because Roblox stopped
    answering for that one game, or because our own collector stalled, and from
    inside the build those look identical - blaming Roblox would be a guess, and
    on a general outage it would be a guess that is wrong on every page at once.
    The sentence states only what we know: nothing newer has arrived.

    The collector really runs about every 62 minutes (its cron asks for 30, but a
    run takes some 21 and scheduled jobs are throttled on a free plan), so at build
    time the newest reading is normally well under two hours old. Measured 23 Nov
    2026 across 148 games: the median game was level with the newest reading in the
    database and exactly ONE sat more than six hours behind, at 42 hours - a game
    Roblox had quietly stopped answering for.

    Six hours is therefore a wide margin rather than a hair trigger. It is measured
    from the moment of the BUILD, which can be six hours before the page is read, so
    a page may understate how old a reading is by one build. It can never overstate
    it, because the gap only ever grows.
    """
    if time.time() - a["latest"][0] < 6 * 3600:
        return ""
    return " &ndash; older than usual; we have had no newer count since"


def versus_normal(a):
    """How the last count we took compares with a typical moment at that hour.

    Both halves already exist on the page - the reading in the row above and the
    week grid further down - and nothing anywhere puts them together, so a number
    like 434,125 arrives with no way to tell whether that is a lot for a Thursday
    lunchtime or not. It is the question a player count is actually asked.

    The two are different kinds of thing and the wording keeps them apart: the
    count is one reading we really took, the comparison is against an average. So
    it says "when we took it", never "right now" - the page is built up to six
    hours before anybody reads it, and claiming the present tense for a stale
    reading would be the one dishonest thing in the room.

    Measured across 148 games: a quarter sit 15% or more from typical at any given
    moment and 6% sit 30% or more away, so this is not noise, and the rest get an
    "about as busy as usual" which is itself an answer. Below 15% nothing is
    claimed, because a 7% gap on an average built from a handful of readings is
    not a fact about the game.

    Nothing is said at all when the reading is already flagged as old, since the
    row then carries a warning and a comparison would argue with it.
    """
    ts, p_ = a["latest"]
    if time.time() - ts >= 6 * 3600:
        return ""
    d = datetime.fromtimestamp(ts, timezone.utc)
    usual = a["week"][d.weekday()][d.hour]
    if not usual:
        return ""
    pct = (p_ - usual) / usual * 100
    when_ = f"a typical {DAYS[d.weekday()]} at {hour12(d.hour)}"
    if abs(pct) < 15:
        return f", about as busy as {when_}"
    return (f", about {abs(pct):.0f}% {'busier' if pct > 0 else 'quieter'} "
            f"than {when_}")


def rank_text(c, cat=True):
    """"#12 of 180 ranked games" - or "" for a game without a rank.

    Always "games we track", never a place on Roblox: the site holds only games
    Roblox labels Minimal or Mild, and several of the biggest are neither. The rank
    is by players at a typical moment over the last week (avg7), and only games
    with 7+ days of readings take part - see where `rank` is set in main(). The
    category half is added only where 5+ ranked games share the category, because
    "#2 of 3" is a list too short to be a ranking.
    """
    # "ranked", not "we track" (8 Dec 2026): only games with a full week of
    # readings are ranked, so the second number is smaller than the count of
    # games on the homepage - "#1 of the 285 games we track" beside "316 games
    # tracked" read as a mistake.
    if not c.get("rank"):
        return ""
    n, m = c["rank"]
    out = f"#{n} of {m} ranked games"
    if cat and c.get("cat_rank"):
        cn, cm = c["cat_rank"]
        out += f", and #{cn} of {cm} ranked {c['genre']} games"
    return out


def span_text(t0, t1):
    """'Mon 2 Nov to Sun 8 Nov', for a week we recorded."""
    return f"{when(t0)} to {when(t1)}"


def change30(c, a):
    """The 30-day change, or None wherever it must not be shown.

    analyze() leaves it None until each 30-day window has CHANGE30_DAYS days with
    readings; on top of that only a game that passes index_ok() shows it. With
    either missing, the pages print NOTHING - no row, no sentence, no "not enough
    data yet" - because on 2 Dec 2026 that would have been every page on the site.
    """
    t = a.get("change30")
    return t if t is not None and index_ok(c) else None


def change30_sentence(name, t):
    """One plain sentence for the FAQ, or "" when there is no 30-day change."""
    if t is None:
        return ""
    if abs(t) < 5:
        return (f" Over the last 30 days it has held steady, about the same as the "
                f"30 days before.")
    return (f" Over the last 30 days a typical moment in {name} has been about "
            f"{abs(t):.0f}% {'busier' if t > 0 else 'quieter'} than in the 30 days "
            f"before.")


def facts_html(c, a, f, meta=None):
    """The key numbers as a list, so they are in the page itself and not only in a chart."""
    rows = [("Latest player count", f'{a["latest"][1]:,}',
             f'at {stamp(a["latest"][0])}{stale_note(a)}{versus_normal(a)}'),
            ("Players at a typical moment", f'{a["avg7"]:,}', "average over the last 7 days"),
            ("Highest player count ever seen", f'{a["peak"]:,}',
             f'the most we have recorded, on {when(a["peak_at"])}{peak_note(a)}')]
    if c.get("rank"):
        n, m = c["rank"]
        note = f'of {m} ranked games, by players at a typical moment'
        if c.get("cat_rank"):
            cn, cm = c["cat_rank"]
            note += f'; #{cn} of {cm} ranked {html.escape(c["genre"])} games'
        rows.append(("Rank", f"#{n}", note))
    # Records: typical figures (a day's average, a week's average), set beside the
    # highest single reading above, which is the observation. Only once there are
    # RECORD_DAYS whole days, or the "record" is just the week we started watching.
    rec = a.get("records")
    if rec:
        d, v = rec["day"]
        rows.append(("Busiest day we have recorded", f"{v:,}",
                     f"typical players on {when(d)}, the most since we started "
                     f"counting on {when(a['first'])}"))
        if rec["week"]:
            w0, w1, wv = rec["week"]
            rows.append(("Busiest week we have recorded", f"{wv:,}",
                         f"typical players from {span_text(w0, w1)}"))
    if a["high7"] and a["low7"]:
        rows += [("Highest this week", f'{a["high7"][1]:,}', f'at {stamp(a["high7"][0])}'),
                 ("Lowest this week", f'{a["low7"][1]:,}', f'at {stamp(a["low7"][0])}')]
    meta = meta or {}
    if meta.get("visits"):
        rows.append(("Total visits", short(meta["visits"]), f'{meta["visits"]:,}, as Roblox reports it'))
    if meta.get("likes"):
        votes = meta["likes"] + (meta.get("dislikes") or 0)
        rows.append(("Likes", short(meta["likes"]),
                     f'{meta["likes"] / votes:.0%} of {short(votes)} votes are likes'
                     if votes else "as Roblox reports it"))
    if meta.get("created"):
        rows.append(("Came out", when(meta["created"]), f'first released {ago(meta["created"])}'))
    rows += [("Compared to last week", trend_html(a["trend"]), "last 7 days against the 7 before")]
    # Habits, each against the median game - see day_habits(). Only rows whose
    # figure exists, so a game under three weeks old shows neither.
    hb = a.get("habits") or {}
    if hb.get("weekend") is not None:
        M = site_habit("weekend")
        rows.append(("Weekend boost", f'{hb["weekend"]:.1f}x',
                     "a typical Saturday or Sunday against a typical weekday (UTC days)"
                     + (f'; most games we track are about {M:.1f}x' if M else "")))
    if hb.get("steady") is not None:
        M = site_habit("steady")
        rows.append(("Day-to-day change", f'about {hb["steady"] * 100:.0f}%',
                     "how much a typical weekday moves from the one before"
                     + (f'; most games we track move about {M * 100:.0f}%' if M else "")))
    if change30(c, a) is not None:
        rows.append(("Compared to last month", trend_html(change30(c, a)),
                     "last 30 days against the 30 before"))
    if f:
        bd, bh, _ = f["busy"]
        qd, qh, _ = f["quiet"]
        rows.append(("Busiest hour", f"{DAYS[bd]}, {hour12(bh)} UTC", "in a typical week"))
        rows.append(("Quietest hour", f"{DAYS[qd]}, {hour12(qh)} UTC", "in a typical week"))
    # A game we only started watching this morning has "0 days" of history, which
    # reads like a mistake, so say when we started instead of for how long.
    span = (f'over {a["days"]:.0f} days, since {when(a["first"])}' if a["days"] >= 1
            else f'since {when(a["first"])}')
    rows.append(("Player counts collected", f'{c["samples"]:,}', span))
    # Only when the picture has holes in it. 95% of games have been seen in all 168
    # hours of the week (measured 23 Nov 2026), so printing "168 of 168" on every
    # page would be noise on 140 of them and would train people to skip the row -
    # the same reason the dashboard's "Needs doing" list refuses advice that is
    # always true. The eight that fall short are new games still filling in, and on
    # those it is the honest caveat beside a half-empty heatmap.
    if a["hours"] < 168:
        rows.append(("How much of the week we have seen", f'{a["hours"]} of 168 hours',
                     "an hour we have no reading for shows a dash, not a zero"))
    # On a phone this card is a whole screen tall, so only the first three rows show
    # there and the rest open behind "More stats" (see .facts.fold). Everything stays
    # in the HTML, so search engines read every row.
    return ('<dl class="facts" id="facts">'
            + "".join(f'<div{" class=x" if i >= 3 else ""}><dt>{k}<span>{note}</span></dt>'
                      f'<dd>{v}</dd></div>'
                      for i, (k, v, note) in enumerate(rows))
            + "</dl>"
            + ('<button class="morestats" type="button" aria-controls="facts" '
               'aria-expanded="false">More stats</button>' if len(rows) > 3 else "")
            # A badge exists only for a game in the sitemap - see write_badges().
            + (f'<p class="embedlink small"><a href="/embed?game={c["slug"]}">'
               f'Embed this player count</a></p>' if index_ok(c) and DEV else ""))


def hours_table_html(name, week):
    """Every hour of the week as a real table, folded away inside a <details>.

    The coloured grid above it is drawn by the browser and means nothing to a search
    engine. This is the same information as text, so the numbers are in the page. It
    is collapsed because 168 numbers would bury everything else, and collapsed text
    is still read by search engines and by screen readers.
    """
    level = band_of(week)
    head = "".join(f"<th>{hour12(h)}</th>" for h in range(24))
    body = ""
    for d in range(7):
        cells = "".join(
            f'<td title="{WORDS[level(v)]}">{"&ndash;" if v is None else format(v, ",")}</td>'
            for v in week[d])
        body += f"<tr><th>{DAYS[d]}</th>{cells}</tr>"
    # The note used to carry two more sentences on every page - how the grid is
    # scaled, and what a dash means - which made it one of the most repeated
    # passages on the site (316 of 316 game pages, 8 Dec 2026). The scaling is a
    # method note, not a fact about this game; the dash is explained only where a
    # dash is actually printed.
    gaps = sum(1 for row in week for v in row if v is None)
    dash = (f' A dash means we have no reading for that hour yet ({gaps} of 168).'
            if gaps else "")
    return (f'<details><summary>All 168 hours as numbers</summary>'
            f'<p class="mut small">Players in {html.escape(name)} at a typical moment, '
            f'hour by hour, in UTC, at the size the game is now.{dash}</p>'
            f'<div class="wrap"><table class="hourtbl">'
            f'<thead><tr><th>Day (UTC)</th>{head}</tr></thead><tbody>{body}</tbody>'
            f'</table></div></details>')


def history_lines(pts):
    """Two lines over the same days: the typical count and the highest seen.

    Drawn here rather than in the browser because it needs no timezone - a day is a
    day - so a search engine and anybody with JavaScript off see the same picture.

    Both lines share one scale, which is the point of putting them together: the gap
    between them is how much a game's quiet moments differ from its peak, and two
    charts each scaled to themselves would hide exactly that.
    """
    avgs = [avg for _, avg, _ in pts]
    his = [hi for _, _, hi in pts]
    lo, top, ticks = nice_scale(avgs + his)
    # Kept level with the CSS height of .hist in GRAPH_CSS (preserveAspectRatio none).
    w, h = 600, 180
    x = lambda i: round(i / (len(pts) - 1) * w, 1)
    y = lambda v: round(GRAPH_PAD_TOP + (top - v) / (top - lo)
                        * (h - GRAPH_PAD_TOP - GRAPH_PAD_BOT), 1)
    hiline = " ".join(f"{x(i)},{y(v)}" for i, v in enumerate(his))
    avline = " ".join(f"{x(i)},{y(v)}" for i, v in enumerate(avgs))
    svg = (f'<svg class="hist" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" '
            f'aria-label="Typical and highest player counts for each of the last '
            f'{len(pts)} days">'
            f'<defs>{wash("gwhi", "alt", .16)}{wash("gwav", "acc", .3)}</defs>'
            # The highest line is drawn first and sits above, so the wash under it
            # reads as the whole range rather than as a second solid shape.
            f'<polygon points="0,{y(lo)} {hiline} {w},{y(lo)}" fill="url(#gwhi)"/>'
            f'<polygon points="0,{y(lo)} {avline} {w},{y(lo)}" fill="url(#gwav)"/>'
            f'<polyline points="{hiline}" fill="none" stroke="var(--alt)" stroke-width="2.5" '
            f'vector-effect="non-scaling-stroke" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
            f'<polyline points="{avline}" fill="none" stroke="var(--acc)" stroke-width="2.5" '
            f'vector-effect="non-scaling-stroke" '
            f'stroke-linejoin="round" stroke-linecap="round"/></svg>')
    behind, front = graph_frame(h, [d for d, _, _ in pts], ticks, y,
                                [(avgs[-1], "acc"), (his[-1], "alt")])
    texts = [f'<b>{when(d)}</b> &middot; typical <b>{av:,}</b> &middot; highest seen '
             f'<b>{hi:,}</b>' for d, av, hi in pts]
    return scrub(svg, h, [d for d, _, _ in pts], [[y(av), y(hi)] for _, av, hi in pts],
                 texts, ["acc", "alt"], pre=behind, post=front, cls="gax"), lo


def history_html(name, a, days=21):
    """The last few weeks day by day: the heart of "player count history".

    Two numbers that must not be muddled, which is why they are two lines and two
    columns and never one. The typical count is an average of the samples we took
    that day, so it is an estimate. The highest is a single number we really saw, so
    it is an observation.

    The graph is the thing to look at; the table is still written out underneath,
    inside a <details>, because every number a page claims should be readable as text
    and a search engine cannot read an SVG.
    """
    pts = a["peaks"][-days:]
    if len(pts) < 3:
        return ""
    rows = "".join(f'<tr><td>{when(day)}</td><td>{avg:,}</td><td>{hi:,}</td></tr>'
                   for day, avg, hi in reversed(pts))
    chart, lo = history_lines(pts)
    return (f'<div class="card"><h2>{html.escape(name)} player count graph</h2>'
            + chart +
            # Short, but the two still cannot be mixed up: one is an average we
            # worked out, the other a number we really saw. That distinction is the
            # point of drawing two lines at all.
            f'<p class="hleg"><span class="k acc"></span>Typical &mdash; the day&rsquo;s '
            f'average. <span class="k alt"></span>Highest &mdash; the biggest count we '
            f'actually saw.{scale_note(lo)}</p>'
            f'<details><summary>Every day as a table</summary>'
            f'<div class="wrap"><table class="tbl"><thead><tr><th>Day</th>'
            f'<th>Typical players</th><th>Highest seen</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div></details></div>')


def record_sentence(a):
    """The busiest day and week as one or two sentences for the FAQ, or ""."""
    rec = a.get("records")
    if not rec:
        return ""
    d, v = rec["day"]
    out = (f" Its busiest whole day was {when(d)}, with about {v:,} players at a "
           f"typical moment.")
    if rec["week"]:
        w0, w1, wv = rec["week"]
        out += (f" Its busiest week was {span_text(w0, w1)}, at about {wv:,} at a "
                f"typical moment.")
    return out


def faq_html(c, a, f, meta, pattern):
    """The questions people type into Google, answered with our own numbers.

    Returns (html, [(question, plain answer)]) so the same answers can go into the
    page's structured data without being written out twice.
    """
    name = c["name"]
    lt, lp = a["latest"]
    # The ORDER is the point (2 Dec 2026). This page's first five questions used to
    # be right now, highest, lowest, how many play and the best time - the game
    # page's own headline numbers, restated - and Google left some questions pages
    # "crawled, not indexed" beside the game page they repeated. So the page now
    # opens with what the game page lacks or only touches: is it dead, visits,
    # likes, when it came out, when it updates and where it ranks. The headline
    # numbers still follow, answered in full, so nothing was taken away. Every
    # answer still answers only the question above it.
    qa = []
    # verdict()[3], never [2]: this question has already been answered "Yes" by the
    # live count in front of it, and [2] opens by answering "Is X dead?" instead.
    qa.append((f"Do people still play {name}?",
               (f"Yes. {lp:,} people were playing {name} at our last check, at {stamp(lt)}. "
                if a["avg7"] else "")
               + re.sub(r"</?b>", "", verdict(a)[3])
               + change30_sentence(name, change30(c, a))))
    if meta and meta.get("visits"):
        qa.append((f"How many visits does {name} have?",
                   f"Roblox reports {meta['visits']:,} total visits for {name} so far"
                   + (f", and it was first released {ago(meta['created'])}."
                      if meta.get("created") else ".")))
    if meta and meta.get("likes"):
        votes = meta["likes"] + (meta.get("dislikes") or 0)
        qa.append((f"How many likes does {name} have?",
                   f"Roblox reports {meta['likes']:,} likes for {name}"
                   + (f", which is {meta['likes'] / votes:.0%} of the {votes:,} people who "
                      f"voted on it." if votes else ".")))
    if meta and meta.get("created"):
        qa.append((f"When did {name} come out?",
                   f"{name} was first released on Roblox on {when(meta['created'])}, "
                   f"{ago(meta['created'])}."))
    if pattern:
        every = f", roughly every {pattern['every']} days" if pattern.get("every") else ""
        hour = f" at about {hour12(pattern['hour'])} UTC" if pattern.get("hour") is not None else ""
        qa.append((f"When does {name} update?",
                   f"Updates and events usually land on a {DAYS[pattern['wd']]}{hour}{every}. "
                   f"That comes from the last {pattern['n']} updates the creators announced "
                   f"on Roblox plus the days we saw the player count jump."))
    if c.get("rank"):
        qa.append((f"How popular is {name}?",
                   f"{name} is {rank_text(c)}, ranked by how many people play at a "
                   f"typical moment over the last 7 days. That is about {a['avg7']:,} "
                   f"players. Only games on this site that we have watched for a full "
                   f"week are ranked, not every game on Roblox."))
    qa.append((f"How many people play {name}?",
           f"About {a['avg7']:,} people are in {name} at a typical moment, averaged over "
           f"the last 7 days. The most we have ever recorded at once is {a['peak']:,}."
           + (f" {steady_text(a.get('habits'))}" if steady_text(a.get("habits")) else "")
           + " These are our own readings of Roblox's public player count, taken roughly "
           "three times an hour."))
    if f:
        bd, bh, bv = f["busy"]
        qd, qh, qv = f["quiet"]
        qa.append((f"What is the best time to play {name}?",
                   f"For quiet servers, aim for {DAYS[qd]} around {hour12(qh)} UTC, when "
                   f"there are usually about {qv:,} players. For full servers and trading, "
                   f"{DAYS[bd]} around {hour12(bh)} UTC is the busiest hour we see, at "
                   f"roughly {bv:,} players. Those hours are UTC. The graph on the game "
                   f"page shows them on your own clock."))
        extra = (f" {DAYS[f['busy_day']]} is its busiest day overall."
                 if f["busy_day"] is not None else "")
        wk = weekend_text(a.get("habits"))
        extra += f" {wk}" if wk else ""
        qa.append((f"When is {name} busiest?",
                   f"{DAYS[bd]} around {hour12(bh)} UTC is its busiest hour in a typical "
                   f"week, with about {bv:,} players.{extra}"))
    qa.append((f"What is the highest player count {name} has had?",
               f"The most people we have seen in {name} at once is {a['peak']:,}, on "
               f"{when(a['peak_at'])}."
               + (f" This week the highest was {a['high7'][1]:,}, at {stamp(a['high7'][0])}."
                  if a["high7"] else "")
               + record_sentence(a)
               + f" We have been counting since {when(a['first'])}, so a record from before "
               f"then would not show here."))
    if a["low7"]:
        qa.append((f"What is the lowest player count {name} has?",
                   f"The fewest people we saw in {name} over the last 7 days was "
                   f"{a['low7'][1]:,}, at {stamp(a['low7'][0])}. That is everybody in the "
                   f"game at that moment, across every server."))
    qa.append((f"How many people are playing {name} right now?",
               f"At our most recent check, at {stamp(lt)}, {lp:,} people were playing {name}. "
               f"We read Roblox's public player count about three times an hour and refresh this "
               f"page four times a day, so that number can be a few hours old. At a typical "
               f"moment over the last week there were about {a['avg7']:,}."))
    # Each answer ends with a link to the part of the game page that shows it - the
    # graphs and the key numbers live there, and Google may send a search to either
    # page. Only the HTML gets the links; qa stays plain text for the structured data.
    # The history card only exists with 3+ days of readings (history_html), so its
    # links fall back to the key numbers rather than pointing at an id that is absent.
    g = f'/game/{c["slug"]}'
    hist = f"{g}#history" if len(a["peaks"]) >= 3 else f"{g}#stats"
    links = {
        f"How many people are playing {name} right now?":
            (f"{g}#stats", "See the latest count and this week&rsquo;s highs and lows"),
        f"What is the highest player count {name} has had?":
            (hist, "See the highest count for each day on a graph"),
        f"What is the lowest player count {name} has?":
            (f"{g}#stats", "See this week&rsquo;s lowest and highest"),
        f"How many people play {name}?":
            (hist, "See the player count day by day"),
        f"How popular is {name}?": ("/popular", "See every game we track, most played first"),
        f"What is the best time to play {name}?": (f"{g}#byhour", "See every hour on a graph"),
        f"When is {name} busiest?": (f"{g}#byhour", "See every hour on a graph"),
        f"Do people still play {name}?": (f"{g}#dead", "See the 45-day trend"),
        f"When does {name} update?":
            (f'/updates/{c["slug"]}', "See every update in order and when the next is due"),
        f"How many visits does {name} have?": (f"{g}#stats", "See all its numbers"),
        f"How many likes does {name} have?": (f"{g}#stats", "See all its numbers"),
    }
    def more(q):
        if q not in links:
            return ""
        href, text = links[q]
        return f'<p class="small"><a href="{href}">{text} &rarr;</a></p>'
    body = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(ans)}</p>{more(q)}"
                   for q, ans in qa)
    return (f'<div class="card faq"><h2>{html.escape(name)}: common questions</h2>{body}'
            f'<p class="mut small">Answers come from our own player counts, which are '
            f'estimates built from samples, not official Roblox figures.</p></div>'), qa


def event_schema(c, events, now):
    """The creators' upcoming events, in the form Google reads.

    Roblox events happen inside the game rather than anywhere on a map, so they are
    VirtualLocation pointing at the game on Roblox, and the attendance mode says
    online. Nothing here is invented: the name, the start and the end are the
    creators' own, and an event with no end is left out altogether rather than being
    given a guess.

    Only BOUNDED events are marked up: ones with an end, lasting at most seven
    days. Roblox's "events" are mostly the creators' changelog - the median one
    runs six and a half days and plenty run for weeks or have no end at all - and
    a month-long "event" is an update, not something Google should offer as an
    Event to attend. Those stay on the page, just not in the structured data.
    """
    out = []
    for e in sorted(events or [], key=lambda e: e["start"]):
        if e["start"] <= now or len(out) >= 10:
            continue
        if not e.get("end") or not 0 < e["end"] - e["start"] <= 7 * 86400:
            continue
        ev = {
            "@type": "Event",
            "name": e["title"][:110],
            "startDate": iso_moment(e["start"]),
            "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
            "eventStatus": "https://schema.org/EventScheduled",
            "location": {"@type": "VirtualLocation",
                         "url": f'https://www.roblox.com/games/{c["place"]}'},
            "organizer": {"@type": "Organization", "name": c["name"]},
            "url": abs_url(f'/game/{c["slug"]}'),
        }
        ev["endDate"] = iso_moment(e["end"])
        desc = clean_desc(e.get("description") or "")[:300]
        if desc:
            ev["description"] = desc
        if c["icon"]:
            ev["image"] = c["icon"]
        out.append(ev)
    return out


def faq_schema(qa):
    """The questions and answers, in the form Google reads.

    It belongs wherever the questions themselves are written out, which is now a page
    of its own: a FAQPage block on a page that does not show the questions would be
    telling Google about content that is not there.
    """
    return [{"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa]}] if qa else []


def game_schema(c, a, meta, qa):
    """Structured data for one game page: what the game is, and what our data covers.

    Only facts already written on the page go in here. There is deliberately no rating
    and no review: we do not collect either, and inventing them would be lying to
    Google as well as to visitors.
    """
    url = abs_url(f'/game/{c["slug"]}')
    game = {"@type": "VideoGame", "name": c["name"], "url": url, "gamePlatform": "Roblox",
            "playMode": "MultiPlayer", "applicationCategory": "Game"}
    if ALIASES.get(c["slug"]):
        game["alternateName"] = ALIASES[c["slug"]]
    if c["icon"]:
        game["image"] = c["icon"]
    if c["genre"] and c["genre"] != "All":
        game["genre"] = c["genre"]
    if meta:
        if meta.get("creator"):
            game["author"] = {"@type": "Organization", "name": meta["creator"]}
        if meta.get("description"):
            game["description"] = clean_desc(meta["description"])[:400]
        if meta.get("created"):
            game["datePublished"] = iso_day(meta["created"])
        if meta.get("visits"):
            game["interactionStatistic"] = {
                "@type": "InteractionCounter",
                "interactionType": "https://schema.org/PlayAction",
                "userInteractionCount": meta["visits"]}
    # Our own measurements, described as a dataset. This is the part of the site that
    # is genuinely ours: a record of how many people were in the game, hour by hour.
    data = {"@type": "Dataset",
            "name": f'{c["name"]} player count history',
            "description": (f'Concurrent player counts for the Roblox game {c["name"]}, '
                            f'sampled from the public Roblox player count every few '
                            f'minutes. {c["samples"]:,} readings so far.'),
            "url": url,
            "temporalCoverage": f'{iso_day(a["first"])}/{iso_day(a["last"])}',
            "dateModified": iso_day(a["last"]),
            "measurementTechnique": "Repeated sampling of the public Roblox player count",
            "variableMeasured": "Concurrent players",
            "isAccessibleForFree": True,
            # Google asks every Dataset for a license and warns when one is missing
            # (Search Console, 14 Nov 2026, non-critical). It is our own Terms page
            # rather than an open licence such as CC BY, because Terms says personal
            # use and asks people not to copy the site wholesale - publishing a
            # licence that contradicts our own terms would be worse than the warning.
            # If the numbers are ever meant to be reusable, change BOTH Datasets and
            # the "Using the site" section of terms_page() together.
            "license": abs_url("/terms"),
            "creator": {"@type": "Organization", "name": SITE}}
    out = [game, data]
    if qa:
        out.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa]})
    return out


def clean_desc(text):
    """Tidies a game's Roblox description: drops link-only lines and huge gaps."""
    keep = []
    for line in text.splitlines():
        line = line.strip()
        if re.fullmatch(r"(https?://\S+|www\.\S+|discord(\.gg)?[:/]?\s*\S*)", line, re.I):
            continue
        keep.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()
    return out


def about_game_html(name, meta):
    """The game's own description, as a drawer directly under the heading.

    It is the first thing a visitor wonders ("what IS this game?") but also the
    longest and least re-readable thing on the page, and the creators write it for
    players who have already chosen the game. Under the heading it answers that
    question for someone who has not, and closed by default it costs a reader who
    already knows nothing at all. Being behind a click is also why the 600-character
    truncation went: the whole description can simply go inside."""
    if not meta:
        return ""
    desc = clean_desc(meta.get("description") or "")
    bits = []
    if meta.get("creator"):
        bits.append(f"Made by {html.escape(meta['creator'])}")
    if meta.get("created"):
        bits.append(f"first released {ago(meta['created'])}")
    if meta.get("visits"):
        bits.append(f"{short(meta['visits'])} total visits")
    if meta.get("max_players"):
        bits.append(f"up to {meta['max_players']} players per server")
    if not desc and not bits:
        return ""
    # Joined with commas, not full stops. ".".join(...).capitalize() used to turn
    # "Made by LSPLASH. 8B total visits" into "Made by lsplash. 8b total visits",
    # because capitalize() lower-cases everything after the first letter: it was
    # rewriting the creator's own name and our own numbers.
    if bits:
        bits[0] = bits[0][0].upper() + bits[0][1:]
    line = f'<p class="mut small">{", ".join(bits)}.</p>' if bits else ""
    body = f'<p class="desc">{html.escape(desc)}</p>' if desc else ""
    # The h2 stays, inside the summary, so the page keeps its heading for search
    # engines and for anyone moving through the page heading by heading. <summary>
    # is allowed to hold heading content.
    return (f'<details class="gdesc"><summary><h2>What is {html.escape(name)}?</h2></summary>'
            f'<div class="gdesc-in">{body}{line}'
            f'<p class="mut small">Description written by the game\'s own creators and shown on Roblox.</p></div></details>')


def says_something(t):
    """Is there any actual word in this, or is it a row of punctuation?

    Roblox creators use the subtitle as a hype line, and a good number of them
    are '????' or '!!!!!!!!' or a string of emoji. Measured 16 Nov 2026: 95 of
    the 985 subtitles on the site had no letter or digit anywhere in them, and
    they read as broken encoding rather than as something a person wrote.

    `isalnum()` per character rather than a Latin range on purpose, so a
    subtitle written in Japanese or Cyrillic still counts as saying something.
    """
    return any(ch.isalnum() for ch in str(t))


# Roblox's own name for each kind of update, in words this audience can read.
# The classification is theirs, not ours, and that is the whole point: a tag saying
# what WE thought an update was would be a guess, and the rule on this site is that
# nothing is claimed that the data does not say. Measured 22 Nov 2026 across 388
# public events - all 14 of these appeared, every event carried one, and only 4%
# carried a second, which is why only the first is shown.
#
# The list is not closed, and that has already been proved rather than guessed at:
# building the whole site turned up "earlyAccess", which is not in this table, and
# event_kind() un-camelled it to "Early access" with nothing to fix. Add a name here
# only when the fallback reads badly.
EVENT_KIND = {
    "newContent": "New content",
    "contentUpdate": "Content update",
    "newFeature": "New feature",
    "newMap": "New map",
    "newLocation": "New place",
    "locationUpdate": "Place update",
    "newSeason": "New season",
    "itemDrop": "New items",
    "festival": "Festival",
    "challenge": "Challenge",
    "quest": "Quest",
    "activity": "Activity",
    "expansion": "Expansion",
    "systemUpdate": "Behind the scenes",
}


def event_kind(cat):
    """A Roblox event category -> the words that go on the tag.

    One Roblox adds later is un-camelled rather than dropped ("newBiome" becomes
    "New biome"): their labels are all plain English words stuck together, so this
    reads properly, and a tag that silently vanished would be far harder to notice
    than one that reads a little stiffly.
    """
    if not cat:
        return ""
    if cat in EVENT_KIND:
        return EVENT_KIND[cat]
    words = re.sub(r"(?<!^)(?=[A-Z])", " ", cat).strip().lower()
    return words[:1].upper() + words[1:]


def event_notice(e):
    """"announced 3 days before" - how much warning the creators gave.

    Roblox records when the event was created as well as when it runs, and the gap
    is the one genuinely new fact in that pair. Only whole days, and only when it
    looks sane: an event created after it started says nothing worth printing, and
    a gap of years is a date we should not be repeating.
    """
    made = e.get("created")
    if not made:
        return ""
    days = int((e["start"] - made) // 86400)
    if not 1 <= days <= 120:
        return ""
    # Held together with .nb so a phone breaks the line BEFORE the phrase rather
    # than through the middle of it ("announced / 11 days before"). It is about
    # 150px at this size, well inside the narrowest card the site has, so it
    # cannot be the thing that makes a page scroll sideways.
    # The separator travels INSIDE the span, so a line that wraps ends on the date
    # and the next one opens with the dot, rather than leaving a dangling "&middot;"
    # at the end of the first line.
    return (f' <span class="nb">&middot; announced {days} '
            f"day{'s' if days != 1 else ''} before</span>")


def event_item(e, now, cls=""):
    """One event in a list: what kind it is, when it ran, and what the creators said."""
    live = e["start"] <= now <= (e["end"] or e["start"] + 86400)
    soon = e["start"] > now
    klass = cls or ("live" if live else "soon" if soon else "")
    if live:
        label = f"Happening now &middot; ends {when(e['end'] or e['start'])}"
    elif soon:
        label = f"Starts {when(e['start'])}"
    else:
        label = f"{when(e['start'])} &middot; {ago(e['start'], now)}"
    # 900, not 420. Measured across 388 real events: the median description is 177
    # characters and the longest is 975, so this keeps nearly all of them whole
    # while still refusing to let one run away with the page.
    desc = clean_desc(e.get("description") or "")
    if len(desc) > 900:
        desc = desc[:900].rsplit(" ", 1)[0] + "…"
    # .esub makes this its own line. Without it the subtitle and the date ran
    # together with nothing between them - "BOSS FIGHT + WORLD 5Fri 30 Oct".
    sub = (f'<span class="d esub">{html.escape(e["subtitle"])}</span>'
           if says_something(e.get("subtitle") or "") else "")
    kind = event_kind(e.get("category"))
    tag = f'<span class="ptag">{html.escape(kind)}</span>' if kind else ""
    body = f"<p>{html.escape(desc)}</p>" if says_something(desc) else ""
    return (f'<li class="{klass}"><b>{html.escape(e["title"])}</b>{sub}'
            f'{tag}<span class="d">{label}{event_notice(e)}</span>{body}</li>')
