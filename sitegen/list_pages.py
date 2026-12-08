# Part of build_site.py: The site-wide pages: lists, plan, busiest hours, categories' rhythm.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

def updates_schema(name, past, slug):
    """A game's announced updates, newest first, as a schema.org ItemList.

    The page IS an ordered, dated list, and until now it said so only to a human.
    This does not buy a rich result - Google draws no stars for a generic list -
    and it should not be sold as one. What it does is let Google read the page as
    the ordered thing it is, on the pages Search Console says carry 53% of this
    site's impressions and every one of its best-converting searches.

    Each entry is a CreativeWork rather than a bare ListItem name, because a
    ListItem has nowhere to put a date and the date is half of what an update is.

    Capped at 60. The whole list is in the HTML either way; this is a summary for a
    parser, and a 150-entry block of JSON on every page would cost every reader
    bytes to tell Google what the first sixty already tell it.

    Nothing is invented: the names and dates are the creators' own, the same ones
    printed on the page, and a game with no announced updates gets no block at all
    rather than an empty list.
    """
    if not past:
        return None
    return {"@type": "ItemList",
            "name": f"{name} updates in order",
            "url": abs_url(f"/updates/{slug}"),
            "numberOfItems": len(past),
            "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1,
                 "item": {"@type": "CreativeWork",
                          "name": e["title"],
                          "datePublished": iso_moment(e["start"])}}
                for i, e in enumerate(past[:60])]}


def passes_schema(name, passes, slug):
    """A game's passes as a plain ItemList of names, cheapest first as on the page.

    Deliberately NOT Product/Offer: the prices are in Robux, which is not a
    currency Google accepts, and a Product invites a rating we do not have and
    must never invent. A list of names is all that can be said accurately.
    """
    if not passes:
        return None
    ps = sorted(passes, key=lambda p: p["price"])
    return {"@type": "ItemList",
            "name": f"{name} game passes",
            "url": abs_url(f"/passes/{slug}"),
            "numberOfItems": len(ps),
            "itemListOrder": "https://schema.org/ItemListOrderAscending",
            "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                 "name": p["name"][:110]}
                                for i, p in enumerate(ps[:60])]}


def events_hub_schema(events, cards, now, limit=20):
    """The site-wide calendar's upcoming events as an ItemList of Event.

    Each Event is built by event_schema(), the same one a game's own events page
    uses, so the two cannot describe one event two ways. Only events still to
    start: event_schema() skips the rest, as it does on the game's page.
    """
    by_slug = {c["slug"]: c for c in cards}
    items = []
    for e in sorted(events, key=lambda e: e["start"]):
        c = by_slug.get(e["slug"])
        if not c or e["start"] <= now:
            continue
        items += event_schema(c, [e], now)
        if len(items) >= limit:
            break
    if not items:
        return None
    return {"@type": "ItemList", "name": "Next Roblox events",
            "url": abs_url("/events"), "numberOfItems": len(items),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": ev}
                                for i, ev in enumerate(items)]}


def item_list(cards, name):
    """The games on a list page, written out for search engines in the order shown.

    An honest description of a ranked list: Google can see what the page ranks and
    in what order, which is the whole point of a "most played games" page.
    """
    return {"@type": "ItemList", "name": name, "numberOfItems": len(cards),
            "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c["name"],
                 "url": abs_url(f'/game/{c["slug"]}')}
                for i, c in enumerate(cards[:50])]}


def plan_help():
    """What a quiet window is and where the number comes from.

    The page asks people to trust a countdown. Saying how it was worked out, and
    what it cannot know, is the same promise the rest of the site makes.
    """
    return ('<div class="card"><h2>How we work out a good time</h2>'
            '<p>We take a player count for every game we follow about three times '
            'an hour, and we keep them. That gives us a picture of each game hour '
            'by hour across the week.</p>'
            '<p>A <b>quiet</b> stretch is one where that game is near the bottom of '
            'its own range, and a <b>busy</b> one is near the top. It is each game '
            'against itself, not against other games: a quiet hour in a huge game '
            'can still hold more people than a busy hour in a small one.</p>'
            '<p>The countdown is on your own clock. Your browser works that out; we '
            'never ask where you are and we do not store it.</p>'
            '<p>It is a guess from what usually happens, not a timetable. A new '
            'update, a video or a school holiday can fill a game at an hour it is '
            'normally empty.</p></div>')


def plan_table(cards, n=24):
    """The quietest and busiest hour of each big game, as a plain table.

    /plan is a tool: a dropdown, two buttons and a countdown, all drawn by script
    once the visitor has chosen something. That leaves 79 words on the page for
    anybody who has not chosen yet - measured 23 Nov 2026, the thinnest indexed
    page on the site, and it is one of the eight sections in TABS and therefore in
    the sitemap. A search engine reading "Best Time to Play" found a heading, one
    sentence and the words "Loading the games".

    So the answer the tool gives one game at a time is also written out for the
    biggest games, in UTC, before any script runs. It is the same two facts their
    own pages carry, which is why each row links to its game rather than trying to
    be that page: this is a contents page for a question, not a copy of the
    answers.

    Not the same as /busiest-hours, which adds every game together into one
    Roblox-wide rhythm. This one is per game, which is what somebody who already
    knows what they want to play is asking.
    """
    rows = []
    for c in sorted(cards, key=lambda c: -c["avg"])[:n]:
        f = c.get("facts")
        if not f:
            continue
        bd, bh, bv = f["busy"]
        qd, qh, qv = f["quiet"]
        rows.append(f'<tr><td><a href="/game/{c["slug"]}">{html.escape(c["name"])}</a></td>'
                    f'<td>{DAYS[qd]} {hour12(qh)}</td><td>{qv:,}</td>'
                    f'<td>{DAYS[bd]} {hour12(bh)}</td><td>{bv:,}</td></tr>')
    if len(rows) < 5:
        return ""
    return (f'<div class="card"><h2>The quietest and busiest hour of each big game</h2>'
            f'<p class="mut small">The {len(rows)} games with the most players, and when '
            f'each one is at its emptiest and its fullest. All times are UTC, because this '
            f'part of the page is written before we know where you are &ndash; the tool '
            f'above puts them on your own clock. The player counts are what a typical '
            f'moment at that hour looks like, at the size the game is now.</p>'
            f'<div class="wrap"><table class="tbl">'
            f'<tr><th>Game</th><th>Quietest hour</th><th>Players then</th>'
            f'<th>Busiest hour</th><th>Players then</th></tr>'
            + "".join(rows) + '</table></div></div>')


def share_week(cards):
    """7x24 of how busy a set of games is, each counted against its own peak hour.

    A game with two million players must not simply drown out forty smaller ones:
    what is being measured is when games are busy RELATIVE TO THEMSELVES, which is
    what "when is this kind of game busiest" actually means. The number in each
    square is a percentage of a typical game's own busiest hour, so 100 would mean
    every game peaks at that same hour.

    Pulled out of busy_page so the category pages can ask the same question of a
    handful of games and get an answer worked out the same way. Two copies of this
    would be two answers that drift.
    """
    totals = [[0.0] * 24 for _ in range(7)]
    counts = [[0] * 24 for _ in range(7)]
    for c in cards:
        week = c["a"]["week"]
        peak = max((v for row in week for v in row if v is not None), default=0)
        if not peak:
            continue
        for d in range(7):
            for h in range(24):
                if week[d][h] is not None:
                    totals[d][h] += week[d][h] / peak
                    counts[d][h] += 1
    return [[round(totals[d][h] / counts[d][h] * 100) if counts[d][h] else None
             for h in range(24)] for d in range(7)]


def peak_of(share):
    """(day, hour) of the busiest square in a share grid, or None."""
    cells = [(d, h, v) for d in range(7) for h, v in enumerate(share[d]) if v is not None]
    if len(cells) < 24:
        return None
    d, h, _ = max(cells, key=lambda c: c[2])
    return d, h


def category_rhythm(name, cg, all_share):
    """When this kind of game is busy, and whether that differs from Roblox at large.

    A category page was a heading, a sentence and a grid of tiles - 99 to 235 words
    on 8 of the 12 of them, and near-identical to each other but for the game names.
    This is the one thing a category page can say that no game page can: these games
    share a rhythm, and it is not always the site's rhythm. Shopping games and
    shooters do not fill up at the same hour.

    The comparison against every game we track is the point. "Busiest Saturday at
    5 PM" on its own is nearly the same sentence on every category; "two hours
    earlier than Roblox as a whole" is what makes the page worth reading.

    Three games minimum. Two games averaged together is not the habit of a kind of
    game, it is two games, and the grid above already shows them.
    """
    if len(cg) < 3:
        return ""
    share = share_week(cg)
    cells = [(d, h, v) for d in range(7) for h, v in enumerate(share[d]) if v is not None]
    if len(cells) < 100:
        return ""
    bd, bh, _ = max(cells, key=lambda c: c[2])
    qd, qh, _ = min(cells, key=lambda c: c[2])
    by_day = {}
    for d, h, v in cells:
        by_day.setdefault(d, []).append(v)
    means = {d: sum(v) / len(v) for d, v in by_day.items() if len(v) >= 12}
    bits = [f'These games are busiest on <b>{DAYS[bd]} around {hour12(bh)} UTC</b> '
            f'and quietest on <b>{DAYS[qd]} around {hour12(qh)} UTC</b>.']
    if means:
        bits.append(f'<b>{DAYS[max(means, key=means.get)]}</b> is the busiest day of the '
                    f'week for them and <b>{DAYS[min(means, key=means.get)]}</b> the quietest.')
    whole = peak_of(all_share)
    if whole:
        wd, wh = whole
        gap = (bh - wh) % 24
        gap = gap - 24 if gap > 12 else gap
        if bd == wd and gap == 0:
            bits.append('That is the same hour Roblox as a whole is busiest.')
        elif bd == wd:
            when_ = (f'{abs(gap)} hour' + ('s' if abs(gap) != 1 else '')
                     + (' later' if gap > 0 else ' earlier'))
            bits.append(f'Roblox as a whole peaks on {DAYS[wd]} too, but these games '
                        f'fill up <b>{when_}</b>.')
        else:
            bits.append(f'Roblox as a whole is busiest on {DAYS[wd]} around '
                        f'{hour12(wh)} UTC, so these games keep their own hours.')
    tot = sum(c["avg"] for c in cg)
    bits.append(f'Added together the {len(cg)} of them hold about <b>{tot:,} players</b> '
                f'at a typical moment.')
    return (f'<div class="card"><h2>When are {html.escape(name.lower())} games busiest?</h2>'
            f'<p class="mut small">Worked out from the {len(cg)} games on this page, each '
            f'one counted against its own busiest hour so the biggest does not speak for '
            f'all of them.</p><ul class="habits">'
            + "".join(f"<li>{b}</li>" for b in bits) + '</ul></div>')


def busy_page(cards, now):
    """"When is Roblox busiest?" for every game we watch, added together.

    This page exists because it is the one question the whole database can answer and
    a single game page cannot. Each game is first turned into a share of its own peak,
    so a game with two million players does not simply drown out forty smaller ones:
    what we are measuring is when games are busy *relative to themselves*, which is
    what someone asking "when is Roblox busiest" actually wants to know.

    Everything is in UTC, written by the builder. The little script at the end puts it
    on the reader's own clock, using the same helpers as every other page.
    """
    share = share_week(cards)
    cells = [(d, h, v) for d in range(7) for h, v in enumerate(share[d]) if v is not None]
    if len(cells) < 24:
        return page(seo_title("When Is Roblox Busiest?"),
                    '<div class="hero"><h1>When is Roblox busiest?</h1>'
                    '<p class="lede">We need a full week of player counts across the games we '
                    'track before this page can say anything. Check back in a few days.</p></div>'
                    '<p><a href="/">&larr; All Roblox player counts</a></p>',
                    "The busiest and quietest hours across the Roblox games we track.",
                    wide=True, canon="/busiest-hours", noindex=True,
                    trail=[("All games", "/"), ("Busiest hours", "/busiest-hours")])

    busy = max(cells, key=lambda c: c[2])
    quiet = min(cells, key=lambda c: c[2])
    by_day, by_hour = {}, {}
    for d, h, v in cells:
        by_day.setdefault(d, []).append(v)
        by_hour.setdefault(h, []).append(v)
    day_mean = {d: sum(v) / len(v) for d, v in by_day.items() if len(v) >= 12}
    hour_mean = {h: sum(v) / len(v) for h, v in by_hour.items() if len(v) >= 4}
    busy_day = max(day_mean, key=day_mean.get) if day_mean else None
    quiet_day = min(day_mean, key=day_mean.get) if day_mean else None

    # The same five bands the rest of the site uses, so the colours mean the same thing.
    vals = sorted(v for _, _, v in cells)
    q = [vals[int(p * (len(vals) - 1))] for p in (.2, .4, .6, .8)]
    level = lambda v: 0 if v is None else 1 + sum(1 for t in q if v > t)

    grid_html = '<div class="hm" id="bzhm"><div></div>'
    for t in ("12 AM", "6 AM", "12 PM", "6 PM"):
        grid_html += f'<span style="grid-column:span 6">{t}</span>'
    for d in range(7):
        grid_html += f"<div>{DAYS[d][:3]}</div>"
        for h in range(24):
            v = share[d][h]
            bg = "transparent" if v is None else f"var(--l{level(v)})"
            grid_html += (f'<div class="c" title="{DAYS[d]} {hour12(h)} UTC: '
                          f'{"no data" if v is None else f"{v}% of peak"}" '
                          f'style="background:{bg}"></div>')
    grid_html += "</div>"

    hours_rows = "".join(
        f"<tr><td>{hour12(h)}</td><td>{round(hour_mean[h])}%</td>"
        f"<td>{WORDS[level(hour_mean[h])]}</td></tr>"
        for h in sorted(hour_mean))
    days_rows = "".join(
        f"<tr><td>{DAYS[d]}</td><td>{round(day_mean[d])}%</td>"
        f"<td>{WORDS[level(day_mean[d])]}</td></tr>"
        for d in sorted(day_mean, key=lambda d: -day_mean[d]))

    body = (
        f'<div class="hero"><h1>When is Roblox busiest?</h1>'
        f'<p class="lede">Across the {len(cards)} games we track, the busiest hour of the '
        f'week is <b>{DAYS[busy[0]]} around {hour12(busy[1])} UTC</b>. The quietest is '
        f'<b>{DAYS[quiet[0]]} around {hour12(quiet[1])} UTC</b>. '
        + (f'{DAYS[busy_day]} is the busiest day overall and {DAYS[quiet_day]} the '
           f'quietest. ' if busy_day is not None else "")
        + 'Each game is counted as a share of its own busiest hour, so the big games '
          'do not drown out the small ones.</p></div><div class="bento">'
        # The week, a day, an average day and the days of the week: each one drawn
        # and draggable the way a game page's are (BUSY_JS in feat_busy.py), on the
        # reader's clock. What is written here is UTC and stays if no script runs.
        f'<div class="card bzcard"><h2>The whole week, every game at once</h2>'
        f'<p class="mut small">Each square is how busy games are that hour, as a share '
        f'of each game&rsquo;s own busiest hour. Darker means busier. Point at a square, '
        f'or press it to see that day below.</p>'
        f'<div class="wrap">{grid_html}</div>'
        f'<p class="readout chartout" id="bzhmout">Pick a box to see how busy that hour is.</p>'
        f'<div class="legend">Quiet <i style="background:var(--l1)"></i>'
        f'<i style="background:var(--l2)"></i><i style="background:var(--l3)"></i>'
        f'<i style="background:var(--l4)"></i><i style="background:var(--l5)"></i> Busy</div>'
        f'<p class="mut small bzclk" data-clk>Times are in UTC.</p>'
        f'<p class="mut small" id="tzn"></p></div>'
        f'<div class="sp6 card bzcard" id="bzdaycard"><h2>One day at a time</h2>'
        f'<div class="days" id="bzdays">'
        + "".join(f'<button data-d="{d}" aria-pressed="false" aria-label="{DAYS[d]}">'
                  f'{DAYS[d][:3]}</button>' for d in range(7))
        + f'</div><p class="mut small bztxt" id="bztxt"></p>'
        f'<div class="bzg" id="bzday"></div>'
        f'<div class="axis"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span></div>'
        f'<p class="readout" id="bzread"></p>'
        f'<p class="mut small bzclk" data-clk>Times are in UTC.</p></div>'
        f'<div class="sp6 card bzcard"><h2>Roblox busiest hours, hour by hour</h2>'
        f'<p class="mut small bztxt" id="bzhtxt"></p>'
        f'<div class="bzg" id="bzhr"></div>'
        f'<div class="axis"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span></div>'
        f'<p class="readout" id="bzhread"></p>'
        f'<p class="mut small">Every day of the week averaged together. The line is a '
        f'share of each game&rsquo;s own busiest hour, and the axis runs from the quietest '
        f'hour to the busiest rather than from zero.</p>'
        f'<p class="mut small bzclk" data-clk>Times are in UTC.</p>'
        f'<details><summary>See the numbers</summary><div class="wrap">'
        f'<table class="tbl"><thead><tr><th>Hour (UTC)</th><th>Share of peak</th>'
        f'<th>How busy</th></tr></thead><tbody>{hours_rows}</tbody></table></div></details></div>'
        f'<div class="sp5 card bzcard"><h2>Busiest days of the week on Roblox</h2>'
        f'<p class="mut small">Each dot is a whole day averaged, as a share of each '
        f'game&rsquo;s own busiest hour. The axis runs from the quietest day to the '
        f'busiest rather than from zero. Press a day to open it above.</p>'
        + busy_week_html()
        + f'<p class="bzsum" id="bzdays2">'
        + (f'Busiest day: <b>{DAYS[busy_day]}</b>. Quietest: <b>{DAYS[quiet_day]}</b>.'
           if busy_day is not None else "")
        + f'</p><p class="mut small bzclk" data-clk>Days are in UTC.</p>'
        f'<details><summary>See the numbers</summary><div class="wrap">'
        f'<table class="tbl"><thead><tr><th>Day (UTC)</th><th>Share of peak</th>'
        f'<th>How busy</th></tr></thead><tbody>{days_rows}</tbody></table></div></details></div>'
        f'<div class="sp7 card faq"><h2>Common questions</h2>'
        f'<h3>What time is Roblox busiest?</h3>'
        f'<p>{DAYS[busy[0]]} around {hour12(busy[1])} UTC is the busiest hour we see across '
        f'the games we track. In local time that is late afternoon and evening across '
        f'Europe and the Americas, when most players are out of school.</p>'
        f'<h3>When is the best time to play Roblox games quietly?</h3>'
        f'<p>{DAYS[quiet[0]]} around {hour12(quiet[1])} UTC is the quietest hour overall. '
        f'Quiet hours mean shorter queues, less lag and a better chance at timed or '
        f'limited in-game events. Individual games differ, so check the game\'s own page '
        f'for its quietest hour.</p>'
        f'<h3>Is this the same for every game?</h3>'
        f'<p>No. Most games follow this pattern, because most players are awake and '
        f'asleep at much the same times. A game whose players are mostly in one part of '
        f'the world can be hours out of step. Every game we track has its own '
        f'hour-by-hour page.</p>'
        f'<p class="mut small">Worked out from '
        f'{sum(c["samples"] for c in cards):,} player counts we took ourselves. They are '
        f'averages, so treat them as a good guess rather than an official figure.'
        f'</p></div></div>'
        + row_head("Busiest games right now",
                   f'<span class="mut small">{len(cards)} games</span>')
        + grid(cards[:12])
        + '<p><a href="/popular">Most played Roblox games</a> &middot; '
          '<a href="/records">Player count records</a> &middot; '
          '<a href="/plan">Plan a session</a> &middot; '
          '<a href="/">All Roblox player counts</a></p>'
        # Puts the two headline hours on the reader's own clock. Everything above stays
        # exactly as written, so nothing depends on this running.
        + f'<script>{SHARED_JS}</script><script>'
          f'var BZ={jsdata([busy[0], busy[1], quiet[0], quiet[1]])};'
          '(function(){var o=tzOff();function loc(d,h){var t=h+o;'
          'while(t<0){t+=24;d=(d+6)%7}while(t>=24){t-=24;d=(d+1)%7}return DAY[d]+" around "+fmt(t)}'
          'var n=$("tzn");if(n)n.innerHTML="In your timezone that is busiest on <b>"+'
          'loc(BZ[0],BZ[1])+"</b> and quietest on <b>"+loc(BZ[2],BZ[3])+"</b>."})();</script>'
          + f'<script>var BZM={jsdata(share)};{BUSY_JS}</script>')

    return page(
        seo_title("When Is Roblox Busiest? Busiest Hours by Day"), body,
        clip(f"The busiest hour on Roblox is {DAYS[busy[0]]} around {hour12(busy[1])} UTC and "
             f"the quietest is {DAYS[quiet[0]]} around {hour12(quiet[1])} UTC, across "
             f"{len(cards)} games we track hour by hour."),
        wide=True, canon="/busiest-hours",
        trail=[("All games", "/"), ("Busiest hours", "/busiest-hours")],
        modified=iso_day(now),
        schema=[{"@type": "Dataset",
                 "name": "Roblox player activity by hour of the week",
                 "description": ("The share of each game's peak player count reached in "
                                 "every hour of the week, averaged across the Roblox games "
                                 f"{SITE} tracks."),
                 "url": abs_url("/busiest-hours"),
                 "measurementTechnique": "Repeated sampling of public Roblox player counts",
                 "variableMeasured": "Concurrent players as a share of each game's peak",
                 "isAccessibleForFree": True,
                 "license": abs_url("/terms"),   # see the note in game_schema()
                 "creator": {"@type": "Organization", "name": SITE}}])


def chart_bias(cards, up, down, falling):
    """Why the shrinking list is long and the growing list is short.

    60% of the games we track read as "getting quieter" or "losing players fast",
    and left unexplained that invites the reader to conclude Roblox is dying. It
    is not what the numbers say. It is how we choose games: discover.py adds them
    off Roblox's own charts - Top Trending, Up-and-Coming, Top Playing Now - and a
    game gets onto those by having just spiked. Most fall back afterwards.

    Measured 23 Nov 2026, and the split by size is the proof. Of the games we
    track, those over 100,000 players had a median trend of +2% with only 14%
    falling, while those between 5,000 and 20,000 had a median of -12% with 69%
    falling. The big evergreens are steady; the small ones are the ones that
    spiked and are coming down.

    The card recomputes its own numbers every build, so it cannot go stale and
    cannot disagree with the list beside it. The claim about the biggest games is
    checked rather than asserted: if it ever stops being true the sentence is left
    out instead of printed wrong.
    """
    if not up or not down:
        return ""
    # A comparison, not a threshold. The claim being made is "the big ones hold up
    # better than the small ones", so both halves are counted the same way and
    # printed side by side; a bare "7 of the 10 biggest" would have been a number
    # with nothing to judge it against, and the first version of this withheld a
    # true statement because 6 of 10 missed an arbitrary bar of 7.
    held = lambda c: c["trend"] is None or c["trend"] > -5
    big = sorted(cards, key=lambda c: -c["avg"])[:10]
    steady = [c for c in big if held(c)]
    overall = round(10 * sum(1 for c in cards if held(c)) / len(cards))
    why = ("Why are there so many?" if falling else "Why are there so few?")
    lead = (f'There are {len(down)} games on this list and only {len(up)} that are '
            f'growing.' if falling else
            f'There are only {len(up)} games on this list, against {len(down)} that '
            f'are shrinking.')
    bit = ""
    if len(steady) > overall:
        bit = (f' The biggest games hold up better: {len(steady)} of the 10 largest '
               f'games we track are keeping their players or growing, against about '
               f'{overall} in every 10 across the whole site.')
    return (f'<div class="card"><h2>{why}</h2>'
            f'<p>{lead} That is about the games we watch, not about Roblox.</p>'
            f'<p>We add a game when it turns up on Roblox&rsquo;s own charts, and a '
            f'game usually gets there by suddenly becoming popular. Most of them '
            f'drop back again afterwards, so our list catches a lot of games on the '
            f'way down.{bit}</p></div>')


def list_page(key, title, h1, lede, cards, desc, extra="", listname="", ask=False):
    """One of the "across the top" pages: a heading and a grid of games."""
    body = (f'<div class="hero"><h1>{h1}</h1><p class="lede">{lede}</p></div>{extra}'
            + (row_head("", f'<span class="mut small">{len(cards)} '
                            f'game{"s" if len(cards) != 1 else ""}</span>')
               + grid(cards) if cards else
               '<p class="none">Nothing here yet. We need about two weeks of player counts for each game '
               'before this page fills in.</p>')
            + table_of(cards, ask=ask)
            + '<p><a href="/">&larr; All Roblox player counts</a></p>')
    write(f"{key}.html", page(
        title, body, desc, wide=True, nav=key, canon=f"/{key}",
        trail=[("All games", "/"), (h1, f"/{key}")],
        schema=[item_list(cards, listname or h1)] if cards else None,
        # A list page with nothing on it yet says so honestly, but there is no reason
        # for Google to hold on to an empty page.
        noindex=not cards))


def wk_cell(c):
    """The weekend boost for one game in a table: "1.6x", or a dash before it has
    HABIT_DAYS whole days. See day_habits()."""
    L = ((c.get("a") or {}).get("habits") or {}).get("weekend")
    return f"{L:.1f}x" if L is not None else '<span class="mut">&ndash;</span>'


def table_of(cards, limit=60, ask=False):
    """A plain table of the games on a list page.

    The tiles above it are links with a picture and a number inside them, which reads
    well but gives a search engine very little. The same games as a table put the
    player counts into the page as text, and give anyone comparing them one place to
    look instead of 50 tiles.

    `ask` adds a column linking each game's questions page, for /shrinking: a game
    losing players is exactly the one somebody wonders is dying, and its questions
    page is where "Do people still play it?" is answered from our own counts.
    """
    if len(cards) < 3:
        return ""
    rows = "".join(
        f'<tr><td>{i + 1}</td><td><a href="/game/{c["slug"]}">{html.escape(c["name"])}</a></td>'
        f'<td>{c["avg"]:,}</td><td>{c["a"]["peak"]:,}</td>'
        f'<td>{trend_short(c["trend"]) or "<span class=mut>steady</span>"}</td>'
        f'<td>{wk_cell(c)}</td>'
        + (f'<td><a href="/questions/{c["slug"]}">Is it dead?</a></td>'
           if ask and c.get("has_questions") else "<td></td>" if ask else "")
        + '</tr>'
        for i, c in enumerate(cards[:limit]))
    more = (f'<p class="mut small">Showing the first {limit} of {len(cards)} games.</p>'
            if len(cards) > limit else "")
    return (f'<h2 style="margin-top:28px">The player counts</h2>'
            f'<p class="mut small">&ldquo;Typical&rdquo; is the average number of players we '
            f'saw over the last 7 days. &ldquo;Highest seen&rdquo; is the largest single '
            f'player count we have ever recorded for that game. &ldquo;Weekends&rdquo; is a '
            f'typical Saturday or Sunday against a typical weekday; a dash means we have '
            f'not watched that game for three weeks yet.</p><div class="wrap">'
            f'<table class="tbl"><thead><tr><th>#</th><th>Game</th><th>Typical players</th>'
            f'<th>Highest seen</th><th>vs last week</th><th>Weekends</th>'
            + ('<th>Questions</th>' if ask else '')
            + f'</tr></thead><tbody>{rows}</tbody>'
            f'</table></div>{more}')


GENRES_URL = "/genres"
# A category page needs this many games, and this many words of its own, before
# it asks Google to list it. Below either it is a page of two tiles and a sentence:
# on 2 Dec 2026 /category/puzzle and /category/shopping were 2 games and about 70
# words each. They stay on the site and in the hub, as the thin events and passes
# pages do - "these are the only two" is still an answer - but leave the sitemap.
CAT_MIN_GAMES = 3
CAT_MIN_WORDS = 150


def page_words(body):
    """Roughly how many words a body of HTML shows, scripts and tags stripped."""
    b = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S)
    return len(html.unescape(re.sub(r"<[^>]+>", " ", b)).split())


def genres_page(cats_info, cards, now):
    """/genres: every category page, with how many games it holds and its biggest.

    Not /category, because that would share an address with the category/ folder
    (the same reason the updates hub is /game-updates). cats_info is
    [(genre, address, games in it, thin)].
    """
    rows, schema_items = [], []
    for g, u, cg, thin in sorted(cats_info, key=lambda r: (-len(r[2]), r[0].lower())):
        big = cg[0]
        tot = sum(c["avg"] for c in cg)
        rows.append(f'<tr><td><a href="{u}">{html.escape(g)}</a></td><td>{len(cg)}</td>'
                    f'<td><a href="/game/{big["slug"]}">{html.escape(big["name"])}</a> '
                    f'<span class="mut small">about {big["avg"]:,}</span></td>'
                    f'<td>{tot:,}</td></tr>')
        schema_items.append((g, u))
    n_games = sum(len(r[2]) for r in cats_info)
    biggest = max(cats_info, key=lambda r: len(r[2]))
    body = (
        '<div class="hero"><h1>Roblox games by genre</h1>'
        f'<p class="lede">Every genre we have a page for, with how many of the games we '
        f'track are in it and which one is the busiest. {html.escape(biggest[0])} is the '
        f'biggest, with {len(biggest[2])} games.</p></div>'
        '<div class="wrap"><table class="tbl"><thead><tr><th>Genre</th><th>Games</th>'
        '<th>Busiest game (typical players)</th><th>All its games added together</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        f'<p class="mut small">The genre is the one Roblox itself gives each game. '
        f'&ldquo;Typical&rdquo; is our average over the last 7 days. These {len(cats_info)} '
        f'genres hold {n_games} of the {len(cards)} games we track. A genre needs two or '
        f'more games before it gets a page.</p>'
        + '<p><a href="/">&larr; All Roblox player counts</a></p>')
    return page(
        seo_title("Roblox Games by Genre: Player Counts for Each Category",
                  "Roblox Games by Genre", "Roblox Game Genres"),
        body,
        fit_desc(f"Roblox games by genre: {len(cats_info)} categories, how many games we "
                 f"track in each and the busiest one.",
                 ["Each links to that genre's player counts and best times."],
                 "Updated four times a day."),
        wide=True, canon=GENRES_URL,
        trail=[("All games", "/"), ("Genres", GENRES_URL)],
        schema=[{"@type": "ItemList", "name": "Roblox games by genre",
                 "numberOfItems": len(schema_items),
                 "itemListOrder": "https://schema.org/ItemListOrderDescending",
                 "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                      "name": f"{g} Roblox games", "url": abs_url(u)}
                                     for i, (g, u) in enumerate(schema_items)]}],
        noindex=not cats_info, modified=iso_day(now))
