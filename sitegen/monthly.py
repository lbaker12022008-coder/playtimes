# The monthly "most popular Roblox games" pages: /most-popular and one page per
# calendar month (UTC) at /most-popular-roblox-games/<YYYY-MM>.
#
# Run into build_site.py's namespace like every other part (see PARTS), so it uses
# page(), write(), grid(), item_list() and friends with no import.
#
# THE ADDRESSES ARE PERMANENT. A month's address is how Google and anybody who
# linked to it find it again, so it must never move. The hub is /most-popular and
# the months live in a folder with a DIFFERENT name on purpose: a file called
# most-popular.html next to a folder called most-popular/ is the shape CLAUDE.md
# warns about for /game-updates, where Cloudflare could read the bare address as
# the folder.
#
# HOW A MONTH IS RANKED (and what the page says about it, in plain words):
#   - A game's figure for one day is the mean of the hours we read it in that day,
#     each hour the mean of its own readings, so a burst of readings inside one hour
#     counts once - the same idea as analyze()'s day figure.
#   - Only WHOLE days count: read in at least DAY_HOURS_MIN (18) of the 24 hours. A
#     day the collector caught three hours of is mostly the small hours, and would
#     read as a quiet day rather than a short one.
#   - The month's figure is the plain mean of those days, each day counting once.
#   - COVERAGE: a game is ranked only with whole days on at least MONTH_COVER (75%)
#     of the month's finished days. Measured on November 2026, the first month the
#     site watched from start to end: 139 games had 28 or 29 whole days, the next
#     best had 17 and every other game 13 or fewer - nothing at all between 17 and
#     28. 75% of 30 days is 23, which sits in the middle of that gap. A game added
#     mid-month is not ranked because it was averaged over a different slice of the
#     month: November's second half was 13% quieter than its first for the median
#     launch game, and discover.py adds games BECAUSE they are surging, so a late
#     game's slice is also its best one. Ranked against the others, Anime Crusaders
#     X came 11th on 13 days. Those games get their own unranked list instead.
#   - "Highest seen" is a single reading we really took that month, any hour of any
#     day - an observation, never blurred with the typical figure.
#   - "Against last month" only when the game was ranked in both months.
MONTH_URL = "/most-popular"
MONTH_DIR = "most-popular-roblox-games"
MONTH_COVER = 0.75
# A month page with fewer ranked games than this is noindexed and left out of the
# sitemap. A "most popular games" page with six games on it is the first week of a
# month, not an answer, and a finished month that never reached it is not built.
MONTH_MIN_RANKED = 20


def month_start(y, m):
    return int(datetime(y, m, 1, tzinfo=timezone.utc).timestamp())


def month_next(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)


def month_prev(y, m):
    return (y - 1, 12) if m == 1 else (y, m - 1)


def month_name(y, m):
    return datetime(y, m, 1, tzinfo=timezone.utc).strftime("%B") + f" {y}"


def month_url(y, m):
    return f"/{MONTH_DIR}/{y}-{m:02d}"


def day_words(d):
    """A UTC day number -> '30 November'."""
    t = datetime.fromtimestamp(d * 86400, timezone.utc)
    return f"{t.day} {t:%B}"


def day_runs(days):
    """[day numbers] -> '1-29 November' style runs, joined in words."""
    days = sorted(days)
    runs, start, prev = [], None, None
    for d in days:
        if start is None:
            start = prev = d
        elif d == prev + 1:
            prev = d
        else:
            runs.append((start, prev))
            start = prev = d
    if start is not None:
        runs.append((start, prev))
    out = []
    for a, b in runs:
        if a == b:
            out.append(day_words(a))
        else:
            da = datetime.fromtimestamp(a * 86400, timezone.utc)
            db_ = datetime.fromtimestamp(b * 86400, timezone.utc)
            # A run that crosses a month end names both months ("30 November to
            # 1 December"), not "30 to 1 December".
            first = (str(da.day) if (da.year, da.month) == (db_.year, db_.month)
                     else day_words(a))
            out.append(f"{first} to {day_words(b)}")
    if len(out) <= 1:
        return "".join(out)
    return ", ".join(out[:-1]) + " and " + out[-1]


def month_stats(db, cards, y, m, now):
    """Everything one month's page needs, worked out from the readings themselves.

    Counts only the month's FINISHED days: for the month we are in, today is still
    being collected and would read as a quiet day.
    """
    lo = month_start(y, m)
    hi = month_start(*month_next(y, m))
    today = now // 86400
    first_day, end_day = lo // 86400, hi // 86400        # end_day is exclusive
    last_day = min(end_day, today)                        # finished days only
    elapsed = max(0, last_day - first_day)
    current = today < end_day
    by_uid = {c["uid"]: c for c in cards}
    cells, high = {}, {}
    for uid, ts, p in db.execute(
            "SELECT universe_id, ts, playing FROM samples WHERE ts >= ? AND ts < ?",
            (lo, min(hi, now + 1))):
        if uid not in by_uid:
            continue
        # The highest reading is an observation, so it may come from any hour of any
        # day this month, today included.
        if p is not None and (uid not in high or p > high[uid][1]):
            high[uid] = (ts, p)
        d = ts // 86400
        if d >= last_day:
            continue
        c = cells.setdefault(uid, {}).setdefault(d, {}).setdefault(ts % 86400 // 3600, [0, 0])
        c[0] += p or 0
        c[1] += 1
    games, site_days = [], set()
    for uid, days in cells.items():
        figs = []
        for d, hrs in days.items():
            if len(hrs) >= DAY_HOURS_MIN:
                site_days.add(d)
                figs.append(sum(s / n for s, n in hrs.values()) / len(hrs))
        games.append({"c": by_uid[uid], "days": len(figs),
                      "typ": round(sum(figs) / len(figs)) if figs else None,
                      "high": high.get(uid)})
    for uid in high:
        if uid not in cells:
            games.append({"c": by_uid[uid], "days": 0, "typ": None, "high": high[uid]})
    need = max(1, math.ceil(MONTH_COVER * elapsed))
    ranked = sorted([g for g in games if g["typ"] and g["days"] >= need],
                    key=lambda g: (-g["typ"], g["c"]["name"].lower()))
    rest = [g for g in games if g not in ranked]
    # "New this month": first read inside this month. Everybody else below the line
    # was here all along and was simply missed too often - only counted, not listed.
    new = sorted([g for g in rest if g["c"]["a"]["first"] >= lo],
                 # In the order we started counting them, not by players: sorted by
                 # size it would read as a second ranking, which it is not.
                 key=lambda g: (g["c"]["a"]["first"], g["c"]["name"].lower()))
    missed = [g for g in rest if g["c"]["a"]["first"] < lo]
    # Days nobody was read through. Before the site started collecting is not a gap
    # in the record, it is before the record.
    started = min((c["a"]["first"] for c in cards), default=lo) // 86400
    gaps = [d for d in range(max(first_day, started), last_day) if d not in site_days]
    return {"y": y, "m": m, "name": month_name(y, m), "url": month_url(y, m),
            "current": current, "elapsed": elapsed, "need": need,
            "days_in": end_day - first_day, "first_day": first_day,
            "ranked": ranked, "new": new, "missed": missed, "gaps": gaps,
            "site_days": sorted(site_days),
            "index": len(ranked) >= MONTH_MIN_RANKED,
            "lastmod": iso_day(now) if current else iso_day((end_day - 1) * 86400)}


def months_to_build(db, cards, now):
    """Every month the site can honestly publish, oldest first, each with its
    stats. The month we are in is always built (noindexed while thin); a finished
    month only if it ever ranked MONTH_MIN_RANKED games - October 2026, with one or
    two days of readings, never did and so has no page."""
    if not cards:
        return []
    t = datetime.fromtimestamp(min(c["a"]["first"] for c in cards), timezone.utc)
    y, m = t.year, t.month
    nt = datetime.fromtimestamp(now, timezone.utc)
    out = []
    while (y, m) <= (nt.year, nt.month):
        s = month_stats(db, cards, y, m, now)
        if s["current"] or s["index"]:
            out.append(s)
        y, m = month_next(y, m)
    # Change against the month before, only for a game ranked in both: a figure
    # against a month it was not properly read in would be a guess.
    for i, s in enumerate(out):
        p = out[i - 1] if i and (out[i - 1]["y"], out[i - 1]["m"]) == month_prev(s["y"], s["m"]) else None
        before = {g["c"]["uid"]: g["typ"] for g in p["ranked"]} if p else {}
        for g in s["ranked"]:
            b = before.get(g["c"]["uid"])
            g["chg"] = round((g["typ"] - b) / b * 100, 1) if b else None
        s["prev"] = out[i - 1] if i else None
        s["next"] = out[i + 1] if i + 1 < len(out) else None
        s["prev_name"] = p["name"] if p else month_name(*month_prev(s["y"], s["m"]))
    return out


def month_change(v):
    if v is None:
        return '<span class="mut">-</span>'
    if abs(v) < 5:
        return f'<span class="mut">about the same ({v:+.0f}%)</span>'
    return f'<span class="{"up" if v > 0 else "down"}">{v:+.0f}%</span>'


def month_high(g):
    if not g["high"]:
        return "-"
    ts, p = g["high"]
    return f'{p:,} <span class="mut small">on {when(ts)}</span>'


def month_note(s):
    """What the site itself missed this month, said plainly."""
    bits = []
    if s["gaps"]:
        n = len(s["gaps"])
        bits.append(f'We have no full day of readings for {day_runs(s["gaps"])}. Our '
                    f'collector missed most of {"that day" if n == 1 else "those days"}, so '
                    f'{"it is" if n == 1 else "they are"} left out for every game.')
    if s["site_days"]:
        bits.append(f'The ranking uses {day_runs(s["site_days"])}.')
    if s["current"]:
        bits.append('Today is left out until it is over, because half a day would '
                    'look like a quiet day.')
    return f'<div class="note">{" ".join(bits)}</div>' if bits else ""


def month_method(s):
    pct = round(MONTH_COVER * 100)
    return ('<div class="card"><h2>How this list is made</h2>'
            '<p>We read the player count of every game we follow about three times an '
            'hour. For each day, we take the typical number of players in that game.</p>'
            f'<p>A day only counts if we read the game in at least {DAY_HOURS_MIN} of its '
            '24 hours. A day we saw a few hours of would look too quiet or too busy.</p>'
            '<p>A game&rsquo;s place on the list is the average of its days. Each day '
            'counts the same.</p>'
            f'<p>To be ranked, a game needs full days on at least {pct}% of the '
            f'month&rsquo;s days{" so far" if s["current"] else ""}. '
            f'That is {s["need"]} of {s["elapsed"]} '
            f'day{"s" if s["elapsed"] != 1 else ""} for {html.escape(s["name"])}. A game we '
            'only started counting part way through would be judged on a different part '
            'of the month, so it goes in its own list instead.</p>'
            '<p>&ldquo;Typical players&rdquo; is our average. &ldquo;Highest seen&rdquo; '
            'is the biggest single player count we really saw that month.</p>'
            '<p>We only follow games Roblox labels Minimal or Mild. So this is the most '
            'popular of the games we track, not of every game on Roblox.</p></div>')


def month_table(s):
    # The change column only exists when the month before has a page of its own:
    # November's would be a column of dashes against an October we barely saw.
    vs = s["prev"] is not None and (s["prev"]["y"], s["prev"]["m"]) == month_prev(s["y"], s["m"])
    rows = "".join(
        f'<tr><td>{i + 1}</td>'
        f'<td><a href="/game/{g["c"]["slug"]}">{html.escape(g["c"]["name"])}</a></td>'
        f'<td>{g["typ"]:,}</td><td>{month_high(g)}</td>'
        + (f'<td>{month_change(g.get("chg"))}</td>' if vs else '')
        + f'<td>{g["days"]}</td></tr>'
        for i, g in enumerate(s["ranked"]))
    note = (f'<p class="mut small">&ldquo;vs {html.escape(s["prev_name"].split()[0])}&rdquo; '
            f'compares each game&rsquo;s typical players with the month before. It is '
            f'only shown for games ranked in both months.</p>' if vs else '')
    return (f'<h2 style="margin-top:28px">The full ranking</h2>{note}'
            f'<div class="wrap"><table class="tbl"><thead><tr><th>#</th><th>Game</th>'
            f'<th>Typical players</th><th>Highest seen</th>'
            + (f'<th>vs {html.escape(s["prev_name"].split()[0])}</th>' if vs else '')
            + f'<th>Days counted</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>')


def month_new(s):
    if not s["new"]:
        return ""
    rows = "".join(
        f'<tr><td><a href="/game/{g["c"]["slug"]}">{html.escape(g["c"]["name"])}</a></td>'
        f'<td>{when(g["c"]["a"]["first"])}</td><td>{g["days"]}</td>'
        f'<td>{month_typ(g)}</td>'
        f'<td>{month_high(g)}</td></tr>'
        for g in s["new"])
    return (f'<h2 style="margin-top:28px">New this month (not ranked)</h2>'
            f'<p class="mut small">We started counting these {len(s["new"])} games during '
            f'{html.escape(s["name"])}, so we did not see enough of the month to rank them. '
            f'The typical figure is only for the days we did see.</p>'
            f'<div class="wrap"><table class="tbl"><thead><tr><th>Game</th>'
            f'<th>First counted</th><th>Days counted</th><th>Typical players</th>'
            f'<th>Highest seen</th></tr></thead><tbody>{rows}</tbody></table></div>')


def month_typ(g):
    if not g["typ"]:
        return '<span class="mut">not a full day yet</span>'
    return f'{g["typ"]:,}'


def first_rank_day(s):
    """The day the first ranking can appear, if every day from now on is read in
    full: enough finished days that the days the collector missed still leave a
    game above the coverage line. The page is then built on the day after."""
    e = max(1, s["elapsed"])
    while len(s["gaps"]) > e - math.ceil(MONTH_COVER * e):
        e += 1
    return s["first_day"] + e


def month_tilemeta(label):
    return lambda g: (f'<span title="Typical players in {label}">{PERSON} '
                      f'{short(g["typ"])}</span>')


def month_tiles(s, n):
    """The top n as tiles. grid() takes cards, so each card is copied with the
    month's figure attached rather than today's."""
    top = s["ranked"][:n]
    meta = month_tilemeta(s["name"])
    return ('<ul class="grid">'
            + "".join(tile(g["c"], i, None, meta(g)) for i, g in enumerate(top))
            + '</ul>')


def month_answer(s):
    """The answer in one short paragraph, before any tile or table (1 Jan 2027).

    The analytics showed people - many sent by AI assistants - landing on these
    pages first, and an assistant quotes a plain dated sentence far more readily
    than it reads a grid. Every number here is already on the page below; this only
    says it first. Climbers need 1,000+ typical players in BOTH months and a 10%
    move, the same floor the weekly recap uses, so a tiny game doubling from 40 to
    80 cannot lead the page. Then the update logs of the top games, because "what
    changed in the biggest games" is the next question and those are the pages
    Search Console says people want.
    """
    r = s["ranked"]
    if not r:
        return ""
    name = html.escape(s["name"])
    link = lambda g: f'<a href="/game/{g["c"]["slug"]}">{html.escape(g["c"]["name"])}</a>'
    top = r[0]
    bits = [f'The most popular Roblox game we tracked in {name}'
            f'{" so far" if s["current"] else ""} was <b>{link(top)}</b>, with about '
            f'{top["typ"]:,} players at a typical moment']
    if len(r) >= 3:
        bits[0] += f', ahead of {link(r[1])} ({r[1]["typ"]:,}) and {link(r[2])} ({r[2]["typ"]:,}).'
    else:
        bits[0] += '.'
    prev = s.get("prev")
    if prev and (prev["y"], prev["m"]) == month_prev(s["y"], s["m"]):
        before = {g["c"]["uid"]: g["typ"] for g in prev["ranked"]}
        up = sorted((g for g in r if g.get("chg") is not None and g["chg"] >= 10
                     and g["typ"] >= 1000 and before.get(g["c"]["uid"], 0) >= 1000),
                    key=lambda g: -g["chg"])[:3]
        if up:
            parts = [f'{link(g)} (up {g["chg"]:.0f}%)' for g in up]
            said = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
            bits.append(f'The biggest climbers since {html.escape(prev["name"].split()[0])} were {said}.')
        if prev["ranked"] and prev["ranked"][0]["c"]["uid"] != top["c"]["uid"]:
            bits.append(f'Last month&rsquo;s number one was {html.escape(prev["ranked"][0]["c"]["name"])}.')
    logs = [g for g in r[:8] if (g["c"].get("index_side") or {}).get("updates")][:5]
    more = ""
    if len(logs) >= 2:
        more = ('<p class="small">What changed in the top games: '
                + " &middot; ".join(f'<a href="/updates/{g["c"]["slug"]}">'
                                    f'{html.escape(g["c"]["name"])} updates</a>' for g in logs)
                + '</p>')
    return f'<div class="card answer"><p>{" ".join(bits)}</p>{more}</div>'


def month_body(s):
    name = html.escape(s["name"])
    n = len(s["ranked"])
    if s["current"]:
        h1 = f"Most popular Roblox games of {name} so far"
        lede = (f'The games we track with the most players at a typical moment in '
                f'{name} so far. This page is updated four times a day. When the month '
                f'ends it stops changing and stays here as a record.')
    else:
        h1 = f"Most popular Roblox games of {name}"
        lede = (f'The {n} games we track that had the most players at a typical moment '
                f'in {name}. The month is over, so this list will not change.')
    out = (f'<div class="hero"><h1>{h1}</h1><p class="lede">{lede}</p>'
           f'<div class="actions">{SHARE_BTN}</div></div>'
           + month_answer(s) + month_note(s))
    if s["ranked"]:
        out += (row_head("", f'<span class="mut small">{n} game{"s" if n != 1 else ""} ranked</span>')
                + month_tiles(s, 12) + month_table(s))
    else:
        out += ('<p class="none">It is too early in the month to rank anything. A game '
                'needs full days on most of the month&rsquo;s days first'
                + (f'. If collecting goes smoothly, the first ranking will appear on '
                   f'{day_words(first_rank_day(s))}.'
                   if first_rank_day(s) < s["first_day"] + s["days_in"] else '.')
                + '</p>')
    out += month_new(s)
    # Only worth saying once there is a ranking for them to be missing from. Early
    # in a month it is every game, and reads as a fault rather than a calendar.
    if s["missed"] and s["ranked"]:
        k = len(s["missed"])
        out += (f'<p class="mut small">{k} more game{"s were" if k != 1 else " was"} '
                f'counted before {name} but missed on too many days to rank.</p>')
    out += month_method(s)
    links = []
    if s["prev"]:
        links.append(f'<a href="{s["prev"]["url"]}">&larr; {html.escape(s["prev"]["name"])}</a>')
    links.append(f'<a href="{MONTH_URL}">Every month</a>')
    if s["next"]:
        links.append(f'<a href="{s["next"]["url"]}">{html.escape(s["next"]["name"])} &rarr;</a>')
    links.append('<a href="/popular">Most played right now</a>')
    return out + '<p>' + " &middot; ".join(links) + '</p>'


def write_month_pages(db, cards, now):
    """Writes the hub and every month. Returns the sitemap entries for the ones
    worth indexing, as (address, priority, lastmod)."""
    months = months_to_build(db, cards, now)
    entries = []
    for s in months:
        name = s["name"]
        write(f'{MONTH_DIR}/{s["y"]}-{s["m"]:02d}.html', page(
            seo_title(f"Most Popular Roblox Games of {name}"
                      + (" So Far" if s["current"] else ""),
                      f"Most Popular Roblox Games of {name}",
                      f"Top Roblox Games {name}"),
            month_body(s),
            (f"The most played Roblox games we track in {name} so far, ranked by "
             f"typical players. Updated four times a day." if s["current"] else
             f"The most played Roblox games we track in {name}, ranked by typical "
             f"players across the month, with the highest player count we saw."),
            wide=True, canon=s["url"],
            trail=[("All games", "/"), ("Most popular by month", MONTH_URL),
                   (name, s["url"])],
            schema=([item_list([g["c"] for g in s["ranked"]],
                               f"Most popular Roblox games of {name}")]
                    if s["ranked"] else None),
            noindex=not s["index"], modified=s["lastmod"]))
        if s["index"]:
            entries.append((s["url"], "0.8" if s["current"] else "0.6", s["lastmod"]))
    write("most-popular.html", page(
        seo_title("Most Popular Roblox Games by Month",
                  "Most Popular Roblox Games Each Month"),
        month_hub_body(months),
        "The most played Roblox games we track, month by month: this month so far and "
        "every finished month, ranked by typical players.",
        wide=True, canon=MONTH_URL,
        trail=[("All games", "/"), ("Most popular by month", MONTH_URL)],
        schema=[{"@type": "ItemList", "name": "Most popular Roblox games by month",
                 "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "name": s["name"],
                      "url": abs_url(s["url"])}
                     for i, s in enumerate(reversed(months))]}] if months else None,
        noindex=not any(s["index"] for s in months),
        modified=iso_day(now)))
    if any(s["index"] for s in months):
        entries.insert(0, (MONTH_URL, "0.8", iso_day(now)))
    return entries


def month_hub_body(months):
    out = ('<div class="hero"><h1>Most popular Roblox games by month</h1>'
           '<p class="lede">Which games we track had the most players, month by month. '
           'This month&rsquo;s list is updated four times a day. Finished months stay '
           'as they were.</p></div>')
    shown = next((s for s in reversed(months) if s["ranked"]), None)
    if shown:
        label = shown["name"] + (" so far" if shown["current"] else "")
        cur = months[-1] if months else None
        if cur and cur is not shown and cur["current"]:
            out += (f'<p class="mut small">{html.escape(cur["name"])} is too new to rank '
                    f'yet, so here is {html.escape(shown["name"])}.</p>')
        out += month_answer(shown)
        out += (row_head(f"Top 10 of {html.escape(label)}")
                + month_tiles(shown, 10)
                + f'<p><a class="btn" href="{shown["url"]}">See all {len(shown["ranked"])} '
                  f'games for {html.escape(shown["name"])}</a></p>')
    rows = []
    for s in reversed(months):
        top = s["ranked"][0]["c"]["name"] if s["ranked"] else None
        rows.append(
            f'<tr><td><a href="{s["url"]}">{html.escape(s["name"])}</a></td>'
            f'<td>{"So far" if s["current"] else "Final"}</td>'
            f'<td>{len(s["ranked"])}</td>'
            f'<td>{html.escape(top) if top else "<span class=mut>too early</span>"}</td></tr>')
    out += ('<h2 style="margin-top:28px">Every month</h2>'
            '<div class="wrap"><table class="tbl"><thead><tr><th>Month</th><th>Status</th>'
            '<th>Games ranked</th><th>Number one</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div>'
            '<p class="mut small">A game is ranked once we have read it through most of '
            'the month. Each month&rsquo;s page explains exactly how.</p>'
            '<p><a href="/popular">Most played right now</a> &middot; '
            '<a href="/growing">Growing this week</a></p>')
    return out
