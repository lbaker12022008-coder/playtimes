# Part of build_site.py: /records, the highest player counts we have recorded.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.
#
# Everything on this page is an OBSERVATION - a single reading we really took -
# except the "typical moment" figures it is compared against, which are labelled
# as our averages. Two rules hold throughout, and the wording carries both:
#
#   * It is "the highest we have recorded among the games we track", never
#     Roblox's record. We only watch games Roblox labels Minimal or Mild, so
#     several of the biggest games on Roblox are not here at all, and we only
#     started counting in late October 2026.
#   * A jump is matched against the creators' announced events as CORRELATION
#     only, the same wording updates_html() uses. Where nothing was announced the
#     page says it cannot say why, rather than guessing a cause.

RECORDS_URL = "/records"
RECORDS_TOP = 25         # games in the headline table
RECORDS_JUMPS = 15       # one-day jumps listed
RECORDS_TOWER = 15       # games whose record towers furthest over a normal moment


def rec_moment(ts):
    """A reading's moment, to the minute: 'Sat 22 Nov, 5:12 PM UTC'."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f'{when(ts)}, {d.hour % 12 or 12}:{d.minute:02d} {"AM" if d.hour < 12 else "PM"} UTC'


def rec_since(ts):
    """'30 Oct 2026' - always with the year, because it is where the record starts."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f"{d.day} {d:%b %Y}"


def rec_game(c):
    return f'<a href="/game/{c["slug"]}">{html.escape(c["name"])}</a>'


def rec_month_highs(db, cards):
    """{(year, month): (card, ts, players)} - the single highest reading of any
    tracked game in each calendar month (UTC)."""
    by_uid = {c["uid"]: c for c in cards}
    out = {}
    # SQLite returns the other columns from the row that holds the MAX(), which is
    # what makes this one query rather than a scan of every reading in Python.
    for uid, ym, p, ts in db.execute(
            "SELECT universe_id, strftime('%Y-%m', ts, 'unixepoch') AS ym, "
            "MAX(playing), ts FROM samples GROUP BY universe_id, ym"):
        c = by_uid.get(uid)
        if not c or not p:
            continue
        key = tuple(map(int, ym.split("-")))
        if key not in out or p > out[key][2]:
            out[key] = (c, ts, p)
    return out


def rec_jumps(cards):
    """The biggest one-day jumps across every game: [(ratio, day, card, that day's
    typical, the week before's typical, announced event title or None)]."""
    rows = []
    for c in cards:
        a = c["a"]
        if not a["spikes"] or not index_ok(c):
            continue
        daily = dict(a["daily"])
        events = roblox_api.fetch_events(c["uid"]) or []
        for day, ratio in a["spikes"]:
            v = daily.get(day)
            if not v:
                continue
            near = [e for e in events if abs(e["start"] - day) <= 36 * 3600]
            rows.append((ratio, day, c, v, round(v / ratio),
                         near[0]["title"] if near else None))
    rows.sort(key=lambda r: (-r[0], -r[1]))
    return rows[:RECORDS_JUMPS]


def records_body(cards, months, jumps, since):
    top = sorted(cards, key=lambda c: (-c["a"]["peak"], c["name"].lower()))[:RECORDS_TOP]
    first = top[0]
    lead = (f'The highest we have recorded is <b>{first["a"]["peak"]:,} players</b> in '
            f'{rec_game(first)}, on {rec_moment(first["a"]["peak_at"])}'
            f'{peak_note(first["a"])}.')
    if len(top) >= 3:
        lead += (f' Next come {rec_game(top[1])} at {top[1]["a"]["peak"]:,} and '
                 f'{rec_game(top[2])} at {top[2]["a"]["peak"]:,}.')
    out = [
        '<div class="hero"><h1>The highest Roblox player counts we have recorded</h1>'
        f'<p class="lede">{lead}</p>'
        f'<p class="mut small">These are the highest single readings we have taken among '
        f'the {len(cards)} games we track, since {rec_since(since)}. They are not Roblox&rsquo;s '
        f'all-time records. We only track games Roblox labels Minimal or Mild, so some of '
        f'the biggest games on Roblox are not on this list at all.</p></div>',
        '<div class="bento">']

    rows = "".join(
        f'<tr><td>{i + 1}</td><td>{rec_game(c)}</td><td>{c["a"]["peak"]:,}</td>'
        f'<td>{rec_moment(c["a"]["peak_at"])}</td><td>{c["avg"]:,}</td></tr>'
        for i, c in enumerate(top))
    out.append(
        f'<div class="card"><h2>Top {len(top)}: the most players we have seen in one game</h2>'
        '<p class="mut small">One row per game: the single highest player count we have '
        'ever read for it, and when. &ldquo;Typical now&rdquo; is our average over the '
        'last 7 days, so you can see how far above a normal moment the record sits.</p>'
        '<div class="wrap"><table class="tbl"><thead><tr><th>#</th><th>Game</th>'
        '<th>Highest we recorded</th><th>When</th><th>Typical now</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div></div>')

    if months:
        items = []
        for (y, m), (c, ts, p) in sorted(months.items(), reverse=True):
            name = month_name(y, m)
            page_ = f"{MONTH_DIR}/{y}-{m:02d}.html"
            label = (f'<a href="{month_url(y, m)}">{name}</a>' if page_ in WRITTEN
                     else name)
            so_far = " so far" if (y, m) == max(months) else ""
            items.append(f'<li><b>{label}{so_far}:</b> {rec_game(c)}, '
                         f'{p:,} players on {rec_moment(ts)}.</li>')
        out.append(
            '<div class="sp6 card"><h2>Record of the month</h2>'
            '<p class="mut small">The single highest reading of any game we track, '
            'month by month.</p>'
            f'<ul class="habits">{"".join(items)}</ul></div>')

    # Each game's record set against a normal moment for it. A record that is many
    # times the game's typical count is either a huge one-off or a game that has
    # since shrunk - the page does not say which, because both happen.
    tower = sorted([c for c in cards if index_ok(c) and c["avg"] >= 500
                    and c["a"]["peak"] >= c["avg"] * 3],
                   key=lambda c: -c["a"]["peak"] / c["avg"])[:RECORDS_TOWER]
    if tower:
        items = "".join(
            f'<li>{rec_game(c)}: {c["a"]["peak"]:,} on {when(c["a"]["peak_at"])}'
            f'{peak_note(c["a"])}. It has about {c["avg"]:,} at a typical moment now, '
            f'so the record is <b>{c["a"]["peak"] / c["avg"]:.0f} times</b> that.</li>'
            for c in tower)
        out.append(
            '<div class="sp6 card"><h2>Records far above a normal day</h2>'
            '<p class="mut small">Games whose highest reading is at least 3 times their '
            'typical count now. That can be one huge event, or a game that has grown '
            'quieter since.</p>'
            f'<ul class="habits">{items}</ul></div>')

    if jumps:
        rows = []
        for ratio, day, c, v, before, title in jumps:
            why = (f'lines up with &ldquo;{html.escape(title)}&rdquo;' if title
                   else "the creators announced nothing that day, so we cannot say "
                        "why &ndash; an update, a video or something else")
            rows.append(f'<tr><td>{when(day)}</td><td>{rec_game(c)}</td>'
                        f'<td>{ratio:.1f}&times; busier: about {v:,} at a typical moment, against '
                        f'{before:,} the week before</td>'
                        f'<td>{why}</td></tr>')
        out.append(
            '<div class="card"><h2>The biggest one-day jumps</h2>'
            f'<p class="mut small">Days when a game was at least {SPIKE:g} times busier than '
            'in the week before, comparing a typical moment that day with a typical moment '
            'in the week before. Where the creators had announced an event within a day and '
            'a half, we say so. That is a match in the dates, not proof of the cause.</p>'
            '<div class="wrap"><table class="tbl"><thead><tr><th>Day</th><th>Game</th>'
            '<th>The jump</th><th>What we can tell you</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></div>')

    allrows = "".join(
        f'<tr><td>{rec_game(c)}</td><td>{c["a"]["peak"]:,}</td><td>{when(c["a"]["peak_at"])}</td>'
        f'<td>{c["avg"]:,}</td></tr>'
        for c in sorted(cards, key=lambda c: c["name"].lower()))
    out.append(
        '<div class="card"><h2>Every game&rsquo;s record</h2>'
        f'<details class="rec-all"><summary>Show all {len(cards)} games, A to Z</summary>'
        '<div class="wrap"><table class="tbl"><thead><tr><th>Game</th><th>Highest we '
        'recorded</th><th>Date</th><th>Typical now</th></tr></thead>'
        f'<tbody>{allrows}</tbody></table></div></details></div>')

    out.append(
        '<div class="card faq"><h2>Common questions</h2>'
        '<h3>Are these Roblox&rsquo;s all-time records?</h3>'
        f'<p>No. They are the highest counts we have recorded ourselves, since '
        f'{rec_since(since)}. Games set records before we started watching. We also leave out '
        f'every game Roblox does not label Minimal or Mild, and some very big games are '
        f'labelled higher than that.</p>'
        '<h3>Could the real peak have been higher?</h3>'
        '<p>Yes. We read each game&rsquo;s player count about three times an hour. A '
        'peak that came and went between two readings is not in our numbers, so the '
        'real highest moment may have been a little higher.</p>'
        '<h3>Why did a game jump on a certain day?</h3>'
        '<p>Often we cannot know. When the creators announced an event that day, we say '
        'the dates line up. That does not prove the event caused it. When they announced '
        'nothing, it could have been an update, a popular video, or something else.</p>'
        '</div></div>')
    out.append('<p><a href="/popular">Most played Roblox games right now</a> &middot; '
               f'<a href="{MONTH_URL}">Most popular by month</a> &middot; '
               '<a href="/busiest-hours">When is Roblox busiest?</a></p>')
    return "".join(out), top


def write_records_page(db, cards, now):
    """Writes /records. Returns its sitemap entries, as (address, priority, lastmod)."""
    if not cards:
        return []
    since = min(c["a"]["first"] for c in cards)
    months = rec_month_highs(db, cards)
    jumps = rec_jumps(cards)
    body, top = records_body(cards, months, jumps, since)
    first = top[0]
    # The page's facts move when a record is set or a jump is found, not every
    # build, so that is the date it reports - the same honesty lastmod has elsewhere.
    mod = iso_day(max([c["a"]["peak_at"] for c in cards] + [j[1] for j in jumps]))
    write("records.html", page(
        seo_title("Roblox Player Count Records: The Highest We Recorded",
                  "Highest Roblox Player Counts We Have Recorded",
                  "Roblox Player Count Records"),
        body,
        fit_desc(f"The highest Roblox player counts we have recorded among the games we "
                 f"track: {first['name']} reached {first['a']['peak']:,} players.",
                 [f"The top {len(top)} with dates, the biggest one-day jumps and each "
                  f"month's record.", "With dates."], ""),
        wide=True, canon=RECORDS_URL, image=first["banner"] or first["icon"] or "",
        trail=[("All games", "/"), ("Player count records", RECORDS_URL)],
        schema=[item_list(top, "Highest Roblox player counts we have recorded")],
        modified=mod))
    return [(RECORDS_URL, "0.8", mod)]
