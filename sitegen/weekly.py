# "Roblox this week in numbers": /this-week (the week we are in, so far) and one
# page per ISO week (UTC, Monday to Sunday) at /roblox-week/<YYYY>-w<WW>.
#
# Run into build_site.py's namespace like every other part (see PARTS), so it uses
# page(), write(), tile(), item_list(), share_week() and the monthly helpers with no
# import. It is the last part, so everything it borrows is already defined.
#
# WHAT IT IS FOR, and what it must not repeat. /trending, /growing and /shrinking
# are a rolling 7 days that moves four times a day; /game-updates#this-week is the rolling
# last 7 days of updates. This is the other thing: a DATED snapshot of one calendar
# week that stops changing when the week ends, so a link posted in Discord on a
# Sunday still says the same thing a month later, and the finished weeks pile up
# into an archive ("roblox week 49 2026").
#
# THE ADDRESSES. The hub is /this-week and the weeks live in a folder with a
# different name (roblox-week/), for the reason monthly.py gives: a file called
# this-week.html next to a folder called this-week/ is the shape Cloudflare can
# read as the folder.
#
# THE NUMBERS reuse monthly.py's method exactly rather than inventing another:
#   - a game's figure for a day is the mean of the hours it was read in, each hour
#     the mean of its own readings, and only WHOLE days count (read in at least
#     DAY_HOURS_MIN of 24 hours), finished days only;
#   - a game is ranked with whole days on at least MONTH_COVER (75%) of the week's
#     finished days: 6 of 7 for a finished week;
#   - "highest seen" is one real reading, any hour, never blurred with the typical
#     figure.
#
# CLIMBERS AND FALLERS are the noisy part (the 2 Dec 2026 data audit: 48 games
# moved 25%+ in a clean week, and a ranked top ten of movers is mostly replaced the
# week after), so each one has to clear three guards before it may speak:
#   - MATCHED DAYS. Each game is compared over the weekdays it has a whole day for
#     in BOTH weeks, and needs at least as many of them as the coverage rule asks.
#     So a week still in progress (Monday and Tuesday so far) is compared with last
#     week's Monday and Tuesday, never with a whole week whose weekend was busier.
#   - A FLOOR on the absolute numbers: MOVE_FLOOR typical players in both weeks.
#     Without it the list is games going from 300 to 1,200 - "up 300%" of nothing.
#   - A MINIMUM SIZE of move, MOVE_MIN percent. Smaller than that is the ordinary
#     wobble of a week and is not a story.
#   The page says outright that we do not know why a game moved.
#
# PERMANENT. roblox-week/ is NOT in prune()'s list, on purpose. A finished week is
# a record and its address is what people shared, so once a week page exists it is
# rebuilt on every build from then on (week_should_build) even if a later change to
# the game list ever left it under the threshold - it then turns noindex rather than
# disappearing. Nothing can make a week page that has existed stop existing, so
# there is nothing for prune() to clear; and if it were in the list, a week that
# briefly failed the threshold would be deleted and its shared links would 404.
WEEK_HUB = "/this-week"
WEEK_DIR = "roblox-week"
# A week page with fewer ranked games than this is noindexed and left out of the
# sitemap, the same number monthly.py uses: a "most played this week" list of a
# dozen games is the first day of a week, not an answer.
WEEK_MIN_RANKED = 20
WEEK_TOP = 10
# Nothing is ranked on fewer counted days than this: a one-day "week" is a day.
WEEK_MIN_DAYS = 2
# And a finished week is only indexed with more than half of it counted.
WEEK_INDEX_DAYS = 4
MOVE_FLOOR = 1000     # typical players a game needs in BOTH weeks to be a climber/faller
MOVE_MIN = 10         # percent; a smaller move is ordinary weekly wobble
NEW_SHOW = 10        # new games shown before the rest fold away
MOVE_SHOW = 5         # how many climbers and fallers are listed at most


def week_of(ts):
    """A moment -> its ISO (year, week) in UTC."""
    y, w, _ = datetime.fromtimestamp(ts, timezone.utc).isocalendar()[:3]
    return y, w


def week_first_day(y, w):
    """ISO (year, week) -> its Monday, as a UTC day number."""
    from datetime import date
    return (date.fromisocalendar(y, w, 1) - date(1970, 1, 1)).days


def week_after(y, w):
    return week_of((week_first_day(y, w) + 7) * 86400)


def week_before(y, w):
    return week_of((week_first_day(y, w) - 7) * 86400)


def week_url(y, w):
    return f"/{WEEK_DIR}/{y}-w{w:02d}"


def week_file(y, w):
    return f"{WEEK_DIR}/{y}-w{w:02d}.html"


def week_dates(y, w):
    """'30 Nov to 6 Dec 2026'."""
    a = datetime.fromtimestamp(week_first_day(y, w) * 86400, timezone.utc)
    b = datetime.fromtimestamp((week_first_day(y, w) + 6) * 86400, timezone.utc)
    left = f"{a.day} {a:%b}" + (f" {a.year}" if a.year != b.year else "")
    return f"{left} to {b.day} {b:%b} {b.year}"


def week_title(y, w):
    return f"Week {w}, {y}"


def week_read(db, by_uid, y, w, now):
    """Every game's whole-day figures and highest reading for one week.

    Returns {"figs": {uid: {offset: figure}}, "hours": {uid: {offset: {hour: mean}}},
    "high": {uid: (ts, players)}, "elapsed", "first_day", "current"}, where offset
    is the day's place in the week, 0 for Monday. Only finished days are in figs and
    hours; the highest reading may come from any moment, today included.
    """
    first = week_first_day(y, w)
    today = now // 86400
    last = min(first + 7, today)                    # exclusive: finished days only
    cells, high = {}, {}
    for uid, ts, p in db.execute(
            "SELECT universe_id, ts, playing FROM samples WHERE ts >= ? AND ts < ?",
            (first * 86400, min((first + 7) * 86400, now + 1))):
        if uid not in by_uid:
            continue
        if p is not None and (uid not in high or p > high[uid][1]):
            high[uid] = (ts, p)
        d = ts // 86400
        if d >= last:
            continue
        c = cells.setdefault(uid, {}).setdefault(d - first, {}).setdefault(ts % 86400 // 3600, [0, 0])
        c[0] += p or 0
        c[1] += 1
    figs, hours = {}, {}
    for uid, days in cells.items():
        for off, hrs in days.items():
            if len(hrs) >= DAY_HOURS_MIN:
                means = {h: s / n for h, (s, n) in hrs.items()}
                hours.setdefault(uid, {})[off] = means
                figs.setdefault(uid, {})[off] = sum(means.values()) / len(means)
    return {"figs": figs, "hours": hours, "high": high, "first_day": first,
            "elapsed": max(0, last - first), "current": today < first + 7}


def week_stats(db, cards, y, w, now, prev_read=None):
    """Everything one week's page needs. prev_read is week_read() of the week
    before, for the climbers and fallers, or None."""
    by_uid = {c["uid"]: c for c in cards}
    r = week_read(db, by_uid, y, w, now)
    elapsed = r["elapsed"]
    # Days of this week that no game has a whole day for: the collector missed
    # them (30 Nov 2026 had six readings in all, 1 Dec ten hours). They are left
    # out for EVERY game and said on the page, the way monthly.py's month_note()
    # says it. Coverage is then counted against the days we have, not the days
    # there were: measured against all seven, a two-day outage meant no game
    # could ever reach 6 of 7 and the whole of week 49 would have had no list -
    # while every game would still have been judged on the very same days.
    started = min((c["a"]["first"] for c in cards), default=0) // 86400
    site_days = {o for f in r["figs"].values() for o in f}
    gaps = [o for o in range(elapsed)
            if o not in site_days and r["first_day"] + o >= started]
    counted = len([o for o in range(elapsed) if o in site_days])
    need = max(1, math.ceil(MONTH_COVER * counted))
    games = []
    for uid, f in r["figs"].items():
        games.append({"c": by_uid[uid], "days": len(f),
                      "typ": round(sum(f.values()) / len(f)), "high": r["high"].get(uid)})
    ranked = sorted([g for g in games if g["days"] >= need and counted >= WEEK_MIN_DAYS],
                    key=lambda g: (-g["typ"], g["c"]["name"].lower()))

    # Climbers and fallers: matched weekdays, a floor, a minimum move.
    moves = []
    if prev_read and elapsed:
        for g in ranked:
            uid = g["c"]["uid"]
            now_f, then_f = r["figs"].get(uid, {}), prev_read["figs"].get(uid, {})
            both = [o for o in now_f if o in then_f]
            if len(both) < need:
                continue
            a = sum(now_f[o] for o in both) / len(both)
            b = sum(then_f[o] for o in both) / len(both)
            if a < MOVE_FLOOR or b < MOVE_FLOOR:
                continue
            chg = (a - b) / b * 100
            if abs(chg) >= MOVE_MIN:
                moves.append({"c": g["c"], "now": round(a), "then": round(b),
                              "chg": round(chg), "days": len(both)})
    up = sorted([m for m in moves if m["chg"] > 0], key=lambda m: -m["chg"])[:MOVE_SHOW]
    down = sorted([m for m in moves if m["chg"] < 0], key=lambda m: m["chg"])[:MOVE_SHOW]

    # New on the site this week: first read inside it, and already with a page.
    lo, hi = r["first_day"] * 86400, (r["first_day"] + 7) * 86400
    typ_of = {g["c"]["uid"]: g for g in games}
    new = sorted([c for c in cards if lo <= c["a"]["first"] < hi],
                 key=lambda c: (c["a"]["first"], c["name"].lower()))
    new = [{"c": c, "typ": typ_of[c["uid"]]["typ"] if c["uid"] in typ_of else None,
            "high": r["high"].get(c["uid"])} for c in new]

    # The single biggest reading of the week, from any game.
    top_high = None
    for uid, (ts, p) in r["high"].items():
        if top_high is None or p > top_high[2]:
            top_high = (by_uid[uid], ts, p)

    # The week's own rhythm across the ranked games: each game's hours this week
    # as a share of its own busiest hour this week, averaged across games -
    # share_week() asked about this one week rather than about all time.
    grids = []
    for g in ranked:
        hrs = r["hours"].get(g["c"]["uid"], {})
        grid7 = [[None] * 24 for _ in range(7)]
        for off, means in hrs.items():
            for h, v in means.items():
                grid7[off][h] = v
        grids.append({"a": {"week": grid7}})
    rhythm = None
    if len(grids) >= WEEK_MIN_RANKED:
        sh = share_week(grids)
        cells = [(d, h, v) for d in range(7) for h, v in enumerate(sh[d]) if v is not None]
        if len(cells) >= 24:
            busy = max(cells, key=lambda c: c[2])
            quiet = min(cells, key=lambda c: c[2])
            rhythm = {"busy": busy, "quiet": quiet}

    return {"y": y, "w": w, "url": week_url(y, w), "title": week_title(y, w),
            "gaps": gaps, "counted": counted,
            "dates": week_dates(y, w), "current": r["current"], "elapsed": elapsed,
            "need": need, "first_day": r["first_day"], "ranked": ranked,
            "up": up, "down": down, "new": new, "top_high": top_high,
            "rhythm": rhythm, "read": r, "has_prev": prev_read is not None,
            "index": len(ranked) >= WEEK_MIN_RANKED and counted >= WEEK_INDEX_DAYS,
            "lastmod": iso_day(now) if r["current"]
            else iso_day((r["first_day"] + 6) * 86400)}


def week_updates(cards, s, now):
    """(updates that came out this week, games they came from). An update is a
    creator's Roblox event whose start fell inside the week and has happened -
    the same thing /game-updates#this-week lists."""
    lo, hi = s["first_day"] * 86400, min((s["first_day"] + 7) * 86400, now + 1)
    n, games = 0, set()
    for c in cards:
        for e in roblox_api.fetch_events(c["uid"]) or []:
            if lo <= e["start"] < hi:
                n += 1
                games.add(c["uid"])
    return n, len(games)


def week_should_build(s):
    """The week we are in always (noindexed while thin); a finished week if it
    ever ranked enough games, or if its page already exists - see PERMANENT."""
    return (s["current"] or s["index"]
            or os.path.exists(os.path.join(OUT, week_file(s["y"], s["w"]))))


def weeks_to_build(db, cards, now):
    if not cards:
        return []
    y, w = week_of(min(c["a"]["first"] for c in cards))
    cur = week_of(now)
    out, prev_read = [], None
    while (y, w) <= cur:
        s = week_stats(db, cards, y, w, now, prev_read)
        prev_read = s["read"]
        if week_should_build(s):
            out.append(s)
        y, w = week_after(y, w)
    for i, s in enumerate(out):
        s["prev"] = out[i - 1] if i else None
        s["next"] = out[i + 1] if i + 1 < len(out) else None
        s["updates"] = week_updates(cards, s, now)
    return out


# ---- the page

def wk_name(c):
    return f'<a href="/game/{c["slug"]}">{html.escape(c["name"])}</a>'


def wk_hour(d, h):
    return f"{DAYS[d]} at {hour12(h)}"


def week_lines(s):
    """The plain-text summary people paste into Discord: 3-5 short lines and the
    address. Plain text, so it reads the same wherever it is pasted."""
    so_far = " so far" if s["current"] else ""
    lines = [f"Roblox this week{so_far}: {s['title']} ({s['dates']})"]
    if s["ranked"]:
        top = s["ranked"][:3]
        lines.append("Most played: " + ", ".join(
            f"{i + 1}. {g['c']['name']} ({short(g['typ'])})" for i, g in enumerate(top)))
    if s["up"]:
        m = s["up"][0]
        lines.append(f"Biggest climber: {m['c']['name']}, up {m['chg']}% on last week")
    if s["top_high"]:
        c, ts, p = s["top_high"]
        lines.append(f"Biggest single count: {short(p)} players in {c['name']}")
    return lines


def week_share(s):
    """The share button and, for everybody, the text it shares. No widget, no
    third party, nothing counted: the browser's own share sheet where there is
    one, the clipboard where there is not, and the text in a <details> for a
    browser running no script at all."""
    body = "\n".join(html.escape(l) for l in week_lines(s))
    url = abs_url(s["url"])
    return ('<div class="card wkshare"><h2>Share this week</h2>'
            '<p>Post this week&rsquo;s numbers in Discord or send them to a friend.</p>'
            f'<p><button type="button" class="btn wkbtn" data-wkshare hidden>'
            f'Share this week</button> <span class="mut small" id="wkmsg" '
            f'aria-live="polite"></span></p>'
            '<details id="wkdet"><summary>See the text to copy</summary>'
            f'<pre class="wktext" id="wktext"><span id="wkbody">{body}</span>\n'
            f'<span id="wkurl">{html.escape(url)}</span></pre></details></div>')


WEEK_JS = """(function(){
var b=document.querySelector('[data-wkshare]');
var bodyEl=document.getElementById('wkbody');
var urlEl=document.getElementById('wkurl');
var pre=document.getElementById('wktext');
var msg=document.getElementById('wkmsg');
if(!b||!bodyEl||!urlEl){return;}
b.hidden=false;
function say(t){if(msg){msg.textContent=t;}}
function pick(){
  var d=document.getElementById('wkdet');
  if(d){d.open=true;}
  try{var r=document.createRange();r.selectNodeContents(pre);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);}catch(e){}
  say('Copy the text below.');
}
function copy(all){
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(all).then(function(){
      say('Copied. Paste it anywhere you like.');
    },pick);
  }else{pick();}
}
b.addEventListener('click',function(){
  var text=bodyEl.textContent,url=urlEl.textContent,all=text+String.fromCharCode(10)+url;
  if(navigator.share){
    navigator.share({title:document.title,text:text,url:url}).catch(function(e){
      if(!e||e.name!=='AbortError'){copy(all);}
    });
  }else{copy(all);}
});
})();"""


def week_top_html(s):
    top = s["ranked"][:WEEK_TOP]
    label = "so far this week" if s["current"] else "this week"
    meta = lambda g: (f'<span title="Typical players {label}">{PERSON} '
                      f'{short(g["typ"])}</span>')
    tiles = ('<ul class="grid">'
             + "".join(tile(g["c"], i, None, meta(g)) for i, g in enumerate(top))
             + '</ul>')
    rows = "".join(
        f'<tr><td>{i + 1}</td><td>{wk_name(g["c"])}</td><td>{g["typ"]:,}</td>'
        f'<td>{month_high(g)}</td></tr>' for i, g in enumerate(top))
    first = top[0]
    return (f'<h2 style="margin-top:24px">The {len(top)} most played games {label}</h2>'
            f'<p>{wk_name(first["c"])} had the most players. At a typical moment '
            f'{label} there were about {first["typ"]:,} people in it.</p>'
            + row_head("", f'<span class="mut small">{len(s["ranked"])} games ranked</span>')
            + tiles
            + '<div class="wrap"><table class="tbl"><thead><tr><th>#</th><th>Game</th>'
              '<th>Typical players</th><th>Highest seen</th></tr></thead>'
              f'<tbody>{rows}</tbody></table></div>')


def week_moves_html(s):
    if not (s["has_prev"] and s["ranked"]):
        return ""
    if not (s["up"] or s["down"]):
        return ('<div class="card"><h2>Climbers and fallers</h2>'
                f'<p>No big game moved by {MOVE_MIN}% or more against last week. '
                'That is a calm week.</p></div>')

    def rows(ms):
        return "".join(
            f'<tr><td>{wk_name(m["c"])}</td><td>{m["then"]:,}</td><td>{m["now"]:,}</td>'
            f'<td><span class="{"up" if m["chg"] > 0 else "down"}">{m["chg"]:+d}%</span>'
            f'</td></tr>' for m in ms)

    head = ('<div class="wrap"><table class="tbl"><thead><tr><th>Game</th>'
            '<th>Last week</th><th>This week</th><th>Change</th></tr></thead><tbody>')
    out = '<div class="card"><h2>Climbers and fallers</h2>'
    if s["up"]:
        m = s["up"][0]
        out += (f'<p>The biggest climber was {wk_name(m["c"])}. It went from about '
                f'{m["then"]:,} to about {m["now"]:,} players, up {m["chg"]}%.</p>')
    if s["down"]:
        m = s["down"][0]
        out += (f'<p>The biggest faller was {wk_name(m["c"])}. It went from about '
                f'{m["then"]:,} to about {m["now"]:,} players, down {-m["chg"]}%.</p>')
    if s["up"]:
        out += '<h3>Going up</h3>' + head + rows(s["up"]) + '</tbody></table></div>'
    if s["down"]:
        out += '<h3>Going down</h3>' + head + rows(s["down"]) + '</tbody></table></div>'
    same = ("We compare the same days of both weeks. So if this week has only got to "
            "Tuesday, it is compared with last Monday and Tuesday. " if s["current"] else
            "We compare the same days of both weeks. ")
    out += (f'<p class="mut small">{same}A game is only listed if it had at least '
            f'{MOVE_FLOOR:,} players at a typical moment in both weeks, and moved by '
            f'{MOVE_MIN}% or more. Small games jump around too much to mean anything.</p>'
            '<p class="mut small">We do not know why a game went up or down. Big moves '
            'often turn around the next week. For the last 7 days, day by day, see '
            '<a href="/growing">growing</a> and <a href="/shrinking">shrinking</a>.</p></div>')
    return out


def week_new_html(s):
    if not s["new"]:
        return ""
    head = ('<div class="wrap"><table class="tbl"><thead><tr><th>Game</th>'
            '<th>First counted</th><th>Typical players</th><th>Highest seen</th>'
            '</tr></thead><tbody>')

    def rows(gs):
        return "".join(
            f'<tr><td>{wk_name(g["c"])}</td><td>{when(g["c"]["a"]["first"])}</td>'
            f'<td>{month_typ(g)}</td><td>{month_high(g)}</td></tr>' for g in gs)

    n = len(s["new"])
    # discover.py adds up to ten games a day, so a week can bring seventy. The
    # first NEW_SHOW are shown and the rest fold away: on a phone seventy rows
    # was most of the page.
    first, more = s["new"][:NEW_SHOW], s["new"][NEW_SHOW:]
    out = ('<div class="card"><h2>New on PlayTime this week</h2>'
           f'<p>We started counting {n} new game{"s" if n != 1 else ""} this week. '
           'They are new to us, not always new to Roblox. A game we started counting '
           'partway through the week is not ranked, because we did not see enough of it.</p>'
           + head + rows(first) + '</tbody></table></div>')
    if more:
        out += (f'<details class="wkmore"><summary>Show {len(more)} more</summary>'
                + head + rows(more) + '</tbody></table></div></details>')
    return out + '</div>'


def week_facts_html(s):
    """The short facts: the biggest single reading, updates, the busiest and
    quietest hour. Each one only if we have it."""
    items = []
    if s["top_high"]:
        c, ts, p = s["top_high"]
        items.append(f'<li><b>Biggest single count:</b> {p:,} players in {wk_name(c)}, '
                     f'at {stamp(ts)}. This is one real count we took, not an average.</li>')
    n, g = s.get("updates", (0, 0))
    if n:
        link = ('<a href="/game-updates#this-week">See every update from the last 7 days</a>'
                if s["current"] else '<a href="/game-updates">See every game&rsquo;s '
                'update log</a>')
        items.append(f'<li><b>Updates:</b> {n} game update{"s" if n != 1 else ""} came '
                     f'out{" so far" if s["current"] else ""}, from {g} '
                     f'game{"s" if g != 1 else ""}. {link}.</li>')
    if s["rhythm"]:
        bd, bh, bv = s["rhythm"]["busy"]
        qd, qh, qv = s["rhythm"]["quiet"]
        items.append(f'<li><b>Busiest hour:</b> {wk_hour(bd, bh)} (UTC). Games were at '
                     f'{bv}% of their own busiest, on average.</li>')
        items.append(f'<li><b>Quietest hour:</b> {wk_hour(qd, qh)} (UTC). Games were at '
                     f'{qv}% of their own busiest, on average.</li>')
    if not items:
        return ""
    extra = ('<p class="mut small">The busiest and quietest hours are for the days of '
             'this week so far. UTC is the world&rsquo;s standard clock. '
             '<a href="/busiest-hours">When is Roblox busiest on your own clock?</a></p>'
             if s["current"] and s["rhythm"] else
             '<p class="mut small">UTC is the world&rsquo;s standard clock. '
             '<a href="/busiest-hours">When is Roblox busiest on your own clock?</a></p>'
             if s["rhythm"] else "")
    return ('<div class="card"><h2>This week in numbers</h2><ul>' + "".join(items)
            + '</ul>' + extra + '</div>')


def week_method(s):
    pct = round(MONTH_COVER * 100)
    return ('<div class="card"><h2>How we work this out</h2>'
            '<p>We read the player count of every game we follow about three times an '
            'hour. For each day, we work out the typical number of players.</p>'
            f'<p>A day only counts if we read the game in at least {DAY_HOURS_MIN} of its '
            '24 hours. Each day counts the same.</p>'
            f'<p>To be ranked, a game needs full days on at least {pct}% of the '
            f'days we counted{" so far" if s["current"] else ""}. That is {s["need"]} '
            f'of {s["counted"]} day{"s" if s["counted"] != 1 else ""} for this week. '
            f'We rank nothing until we have counted {WEEK_MIN_DAYS} full days.</p>'
            '<p>Weeks start on Monday and end on Sunday. We use UTC, the world&rsquo;s '
            'standard clock. Today is left out until it is over.</p>'
            '<p>We only follow games Roblox labels Minimal or Mild. So these are the '
            'most played of the games we track, not of every game on Roblox.</p></div>')


def week_nav(s, hub=False):
    links = []
    if s.get("prev"):
        links.append(f'<a href="{s["prev"]["url"]}">&larr; {s["prev"]["title"]}</a>')
    if not hub:
        links.append(f'<a href="{WEEK_HUB}">This week</a>')
    if s.get("next"):
        links.append(f'<a href="{s["next"]["url"]}">{s["next"]["title"]} &rarr;</a>')
    links.append(f'<a href="{MONTH_URL}">Most popular by month</a>')
    return '<p>' + " &middot; ".join(links) + '</p>'


def week_first_rank(s):
    """The day the first ranking can appear if every day from now on is read in
    full (monthly.py's first_rank_day, for a week), or None if not this week."""
    e = max(s["elapsed"], len(s["gaps"]) + WEEK_MIN_DAYS)
    return s["first_day"] + e if e < 7 else None


def wk_days(days):
    """[day numbers] -> 'Monday 30 November and Tuesday 1 December'. Written out
    day by day: a week holds at most seven, and monthly.py's day_runs() reads a
    run across a month end as '30 to 1 December'."""
    words = [f"{DAYS[(d + 3) % 7]} {day_words(d)}" for d in sorted(days)]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def week_gap_note(s):
    if not s["gaps"]:
        return ""
    days = [s["first_day"] + o for o in s["gaps"]]
    n = len(days)
    return (f'<div class="note">We have no full day of counting for {wk_days(days)}. '
            f'Our counter missed most of {"that day" if n == 1 else "those days"}, so '
            f'{"it is" if n == 1 else "they are"} left out for every game.</div>')


def week_body(s, hub=False, instead=""):
    name = f'{s["title"]} ({s["dates"]})'
    if s["current"]:
        h1 = "Roblox this week, so far" if hub else f"Roblox this week: {s['title']}"
        lede = (f'{name}. The most played Roblox games we track this week, the biggest '
                'climbers, and the biggest number we saw. We update this page four '
                'times a day. When the week ends, it stops changing and stays as a '
                'record.')
    else:
        h1 = f"Roblox this week: {s['title']}"
        lede = (f'{name}. The most played Roblox games we track that week, the biggest '
                'climbers, and the biggest number we saw. The week is over, so this '
                'page will not change.')
    out = (f'<div class="hero"><h1>{h1}</h1><p class="lede">{lede}</p>'
           f'<div class="actions">{SHARE_BTN}</div></div>')
    out += week_gap_note(s)
    if s["ranked"]:
        out += week_top_html(s)
    else:
        day = week_first_rank(s)
        out += ('<p class="none">It is too early in the week to rank anything. A game '
                'needs full days of counting on most of the week&rsquo;s days first'
                + (f'. If counting goes smoothly, the first ranking will appear on '
                   f'{DAYS[day - s["first_day"]]} {day_words(day)}.' if day else '.')
                + '</p>' + instead)
    out += week_share(s) + week_facts_html(s) + week_moves_html(s) + week_new_html(s)
    out += week_method(s)
    return out


def week_last_top(weeks, cur):
    """On /this-week, when this week is too new to rank: last week's top ten."""
    last = next((s for s in reversed(weeks) if not s["current"] and s["ranked"]), None)
    if not last or cur["ranked"]:
        return ""
    return (row_head(f'Last week&rsquo;s top 10 ({last["title"]})')
                + '<ul class="grid">'
                + "".join(tile(g["c"], i, None,
                               f'<span>{PERSON} {short(g["typ"])}</span>')
                          for i, g in enumerate(last["ranked"][:WEEK_TOP]))
                + f'</ul><p><a class="btn" href="{last["url"]}">See all of '
                  f'{last["title"]}</a></p>')


def week_archive(weeks):
    rows = "".join(
        f'<tr><td><a href="{s["url"]}">{s["title"]}</a></td><td>{s["dates"]}</td>'
        f'<td>{"So far" if s["current"] else "Final"}</td>'
        f'<td>{wk_name(s["ranked"][0]["c"]) if s["ranked"] else "<span class=mut>too early</span>"}'
        f'</td></tr>' for s in reversed(weeks))
    return ('<h2 style="margin-top:28px">Every week</h2>'
            '<p>Each week keeps its own page, so you can look back at any of them.</p>'
            '<div class="wrap"><table class="tbl"><thead><tr><th>Week</th><th>Dates</th>'
            '<th>Status</th><th>Most played</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def week_desc(s):
    lead = (f"The most played Roblox games we track in week {s['w']} of {s['y']} "
            f"({s['dates']})" + (" so far." if s["current"] else "."))
    extras = []
    if s["ranked"]:
        extras.append(f"Number one: {s['ranked'][0]['c']['name']}.")
    extras.append("Plus the biggest climbers and the highest player count we saw.")
    return fit_desc(lead, extras, "")


WEEK_FINAL = b"Comment\x00playtime-week-final"


def week_images(weeks):
    """{week address: absolute picture address} for the share previews.

    The week we are in is redrawn on every build, since its ranking moves. A
    finished week is drawn once more after it ends and then left alone, which
    keeps the build from redrawing a growing archive four times a day. That last
    picture carries WEEK_FINAL inside it: the file merely existing is not enough,
    because on Monday the one there is still last night's "this week, so far".
    """
    out = {}
    for i, s in enumerate(weeks):
        path = f"img/week/{s['y']}-w{s['w']:02d}.png"
        if not s["current"] and os.path.exists(f"{OUT}/{path}"):
            with open(f"{OUT}/{path}", "rb") as f:
                final = WEEK_FINAL in f.read()
            if final:
                WRITTEN.add(path)
                out[s["url"]] = abs_url("/" + path)
                continue
        prev = next((p for p in reversed(weeks[:i]) if not p["current"] and p["ranked"]),
                    None)
        try:
            png = week_share_image(s, prev)
        except Exception as e:                # a picture must never stop the build
            print("  ! could not draw the share picture for", s["url"], e)
            png = None
        if png:
            if not s["current"]:              # a text note, just before PNG's 12-byte end
                note = b"tEXt" + WEEK_FINAL
                png = (png[:-12] + struct.pack(">I", len(WEEK_FINAL)) + note
                       + struct.pack(">I", zlib.crc32(note) & 0xFFFFFFFF) + png[-12:])
            write_bytes(path, png)
            out[s["url"]] = abs_url("/" + path)
    return out


def write_week_pages(db, cards, now):
    """Writes /this-week and every week page. Returns the sitemap entries for the
    ones worth indexing, as (address, priority, lastmod)."""
    weeks = weeks_to_build(db, cards, now)
    entries = []
    tail = f"<script>{WEEK_JS}</script>"
    images = week_images(weeks)
    for s in weeks:
        schema = ([item_list([g["c"] for g in s["ranked"][:WEEK_TOP]],
                             f"Most played Roblox games, {s['title']}")]
                  if s["ranked"] else None)
        # The week we are in is noindexed at its dated address: /this-week carries
        # the same content and is the one to index while it is moving. On Monday it
        # becomes a finished week and is indexed in its own right.
        idx = s["index"] and not s["current"]
        write(week_file(s["y"], s["w"]), page(
            seo_title(f"Roblox This Week: Most Played Games, Week {s['w']} {s['y']}",
                      f"Most Played Roblox Games, Week {s['w']} {s['y']}",
                      f"Roblox Week {s['w']} {s['y']}"),
            week_body(s) + week_nav(s),
            week_desc(s), wide=True, canon=s["url"],
            trail=[("All games", "/"), ("Roblox this week", WEEK_HUB),
                   (s["title"], s["url"])],
            schema=schema, noindex=not idx, modified=s["lastmod"], tail=tail,
            image=images.get(s["url"], "")))
        if idx:
            entries.append((s["url"], "0.6", s["lastmod"]))
    if not weeks:
        return entries
    cur = weeks[-1]
    write("this-week.html", page(
        seo_title("Roblox This Week: Most Played Games & Biggest Climbers",
                  "Roblox This Week: Most Played Games",
                  "Roblox This Week"),
        week_body(cur, hub=True, instead=week_last_top(weeks, cur))
        + week_archive(weeks) + week_nav(cur, hub=True),
        fit_desc("The most played Roblox games we track this week so far, the biggest "
                 "climbers and fallers, and the highest player count we saw.",
                 ["Every past week is kept as its own page.",
                  "Updated four times a day."], ""),
        wide=True, canon=WEEK_HUB,
        trail=[("All games", "/"), ("Roblox this week", WEEK_HUB)],
        schema=([item_list([g["c"] for g in cur["ranked"][:WEEK_TOP]],
                           "Most played Roblox games this week")]
                if cur["ranked"] else None),
        noindex=not any(s["index"] for s in weeks), modified=iso_day(now), tail=tail,
        image=images.get(cur["url"], "")))
    if any(s["index"] for s in weeks):
        entries.insert(0, (WEEK_HUB, "0.8", iso_day(now)))
    return entries
