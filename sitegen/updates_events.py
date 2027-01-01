# Part of build_site.py: Events, updates pages, the update rhythm, similar games, the weekly updates
# page and game passes.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ----------------------------------------------------------------- notifications
# The site used to hand out calendar files - a day-picker that built a .ics, plus one
# file per upcoming event. Both are gone: the only reminders now are app and browser
# notifications (see worker/push.js), which is what the owner asked for.
#
# The .ics files themselves are deleted by prune() on the next build, because it
# still covers the ics/ folder and nothing writes into it any more.
#
# The format is iCalendar (RFC 5545), and it is picky in three ways that lose the
# whole file rather than one line: every line ends CRLF, text escapes \ ; , and
# newlines, and no line may exceed 75 OCTETS. Nearly a quarter of Roblox's event
# titles carry an emoji, which is four octets on its own, so the folding below
# counts bytes rather than characters and never splits a character in half.
def ics_text(value):
    return (str(value).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n"))



def ics_stamp(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y%m%dT%H%M%SZ")






def calendar_html(name, events, now):
    """Upcoming and currently running events for one game."""
    if events is None:
        return ""
    soon = [e for e in events if (e["end"] or e["start"] + 86400) >= now]
    soon.sort(key=lambda e: e["start"])
    if not soon:
        # The bell belongs here too: "tell me when they announce one" is exactly what
        # somebody reading an empty calendar wants.
        return (f'<div class="card"><h2>Event calendar</h2>'
                f'<span data-bell="events"></span><p class="none">{html.escape(name)} has no '
                f'events planned on Roblox right now. When the creators announce one it will show up here.</p></div>')
    items = "".join(event_item(e, now) for e in soon[:8])
    # The soonest one that has not started yet gets a live countdown. It is the
    # question anybody opening this card is actually asking, and it was previously
    # answerable only by reading a date and doing the arithmetic yourself.
    ahead = [e for e in soon if e["start"] > now]
    nxt = (f'<p class="nextline">Next event in <span class="cd" data-at="{int(ahead[0]["start"])}" '
           f'data-done="moments"></span></p>') if ahead else ""
    return (f'<div class="card"><h2>Event calendar</h2>'
            f'<span data-bell="events"></span>{nxt}'
            f'<p class="mut small">Events the creators have put on the Roblox calendar. Expect these hours to be busy.</p>'
            f'<ul class="evt">{items}</ul></div>')


def event_habits(name, events, now):
    """What this game's creators usually do about events.

    An events page with one event on it was about 108 words - measured across all
    83 of them on 23 Nov 2026, median 128 - which is a page that answers one
    question and then stops. "How often does this game have events", "how much
    warning do you get" and "how long do they last" are the questions people
    actually bring to a calendar, and every one of them is answerable from the
    dates Roblox already gives us.

    Nothing here is on the updates page, so the two do not repeat each other: that
    one lists what happened, this one describes the habit.

    Cautious in the same way update_pattern is. Five gaps before it will name a
    rhythm, four measurements before it will name a length or a notice period, and
    a kind only when the creators really do lean one way. A game that does not
    clear a bar simply has that sentence left out, and a game that clears none
    gets no card at all rather than a card of hedges. Measured across the site:
    64 of the 113 games with an events page can show a rhythm and 67 a notice.
    """
    past = sorted((e for e in (events or []) if (e["end"] or e["start"] + 86400) < now),
                  key=lambda e: e["start"])
    if len(past) < 4:
        return ""
    bits = []

    starts = [e["start"] for e in past]
    # A gap of more than three months is a game that stopped and started again
    # rather than a rhythm, so it is left out of the median instead of dragging it.
    gaps = sorted((b - a) / 86400 for a, b in zip(starts, starts[1:])
                  if 0 < b - a < 90 * 86400)
    if len(gaps) >= 5:
        g = gaps[len(gaps) // 2]
        every = ("about every week" if 6 <= g <= 8 else
                 "about twice a week" if 3 <= g < 6 else
                 "most days" if g < 3 else
                 "about every two weeks" if 12 <= g <= 16 else
                 f"about every {round(g)} days")
        bits.append(f'The creators put on a new event <b>{every}</b>.')

    dur = sorted((e["end"] - e["start"]) / 3600 for e in past
                 if e.get("end") and 0 < e["end"] - e["start"] <= 60 * 86400)
    if len(dur) >= 4:
        h = dur[len(dur) // 2]
        how = ("about an hour" if h < 1.5 else
               f"about {round(h)} hours" if h < 36 else
               "about a week" if 6 * 24 <= h <= 8 * 24 else
               f"about {round(h / 24)} days")
        bits.append(f'Each one usually runs for <b>{how}</b>.')

    notice = sorted((e["start"] - e["created"]) / 86400 for e in past
                    if e.get("created")
                    and 1 <= (e["start"] - e["created"]) / 86400 <= 120)
    if len(notice) >= 4:
        d = notice[len(notice) // 2]
        when_ = ("about a week before" if 6 <= d <= 8 else
                 "a day or two before" if d < 3 else
                 "about two weeks before" if 12 <= d <= 16 else
                 f"about {round(d)} days before")
        bits.append(f'They normally announce one <b>{when_}</b> it starts.')

    kinds = [event_kind(e.get("category")) for e in past if e.get("category")]
    if len(kinds) >= 4:
        top = max(set(kinds), key=kinds.count)
        share = kinds.count(top) / len(kinds)
        if share >= 0.4:
            word = "Almost all" if share >= 0.8 else "Most" if share >= 0.6 else "Many"
            bits.append(f'{word} of them are the kind Roblox calls '
                        f'<b>{html.escape(top.lower())}</b>.')

    if not bits:
        return ""
    seen = (f'<p class="mut small">We have seen {len(past)} finished '
            f'{"event" if len(past) == 1 else "events"} for {html.escape(name)}, '
            f'the first on {when(past[0]["start"])}. These are what they add up to. '
            f'They are what usually happens, not a promise: the creators can change '
            f'their minds at any time.</p>')
    return (f'<div class="card"><h2>How often does {html.escape(name)} have events?</h2>'
            f'{seen}<ul class="habits">'
            + "".join(f"<li>{b}</li>" for b in bits) + '</ul></div>')


def checked_line(now, what="updates"):
    """When we last asked Roblox, said on the page rather than only in the markup.

    The pages that bring people here are the updates ones: nine of the top ten
    searches reaching this site are about game updates, and /updates/dandy-s-world
    alone had 3,356 impressions in its first 29 days. Somebody typing "dandy's
    world updates" wants the newest thing, and the first question they have on
    arriving is whether this page knows about today.

    It had no answer. The sitemap carried a lastmod and the head carried
    article:modified_time, so the machines could tell; the reader could not, and
    Google says it reads the date shown on the page.

    The wording is "last looked", not "last updated", and that distinction is the
    whole point. This page really is rebuilt four times a day and really does ask
    Roblox each time - that is true and worth saying. Claiming the CONTENT changed
    when nothing has would be the fake freshness Google demotes sites for, and it
    would be a lie to the reader as well.
    """
    return (f'<p class="mut small">We last looked for new {what} on '
            f'<b>{when(now)}</b>. We check four times a day.</p>')


def next_update_line():
    """An empty line PATTERN_JS fills with a countdown, when it can predict one.

    Left empty rather than written out by the builder, because the moment has to be
    shown on the reader's own clock and only the browser knows which that is.
    """
    return '<p class="nextline" id="nextupd"></p>'


def updates_bell():
    """The slot for the Updates bell, filled by PUSH_JS on the updates page."""
    return '<span data-bell="updates"></span>'


def next_update(pattern, now):
    """When the next update is most likely, as a UTC timestamp, or None.

    The same rule the page's countdown uses: the next time the usual weekday (and
    hour, when there is one) comes round. Without an hour it aims at midday, and the
    words that use it then name only the day."""
    if not pattern:
        return None
    d = datetime.fromtimestamp(now, timezone.utc)
    hour = pattern.get("hour") if pattern.get("hour") is not None else 12
    t = d.replace(hour=hour, minute=0, second=0, microsecond=0)
    t += timedelta(days=(pattern["wd"] - d.weekday()) % 7)
    if t.timestamp() <= now:
        t += timedelta(days=7)
    return t.timestamp()


def updates_html(name, events, meta, spikes, now, pattern=None, impact=None, top=True):
    """A game's changelog: finished events (creators use them as one) plus spikes.

    Anything still running or still to come belongs on the calendar instead, so the
    two sections never show the same event twice.

    Worded for what people search (Search Console, Nov 2026): "updates in order",
    "changelog", "update log", "patch notes", "when is the next update". So the
    next update is answered in plain text at the top, and every past update is
    listed numbered from the first, rather than only the latest handful.
    """
    past = [e for e in (events or []) if (e["end"] or e["start"] + 86400) < now]
    past.sort(key=lambda e: -e["start"])
    parts = []
    # top=False is the updates page itself, which answers "when is the next one"
    # in its own card above this one (next_update_card), so it is not said twice.
    nxt = next_update(pattern, now) if top else None
    if nxt:
        at = (f'{when(nxt)} around {hour12(pattern["hour"])} UTC'
              if pattern.get("hour") is not None else when(nxt))
        parts.append(f'<h3>When is the next {html.escape(name)} update?</h3>'
                     f'<p>Most likely <b>{at}</b>. Its updates usually land on a '
                     f'{DAYS[pattern["wd"]]}'
                     + (f', roughly every {pattern["every"]} days' if pattern.get("every") else '')
                     + f', going by the last {pattern["n"]} updates and busy days. That is a '
                     f'pattern, not an announcement: the creators can always change it.</p>')
    if top and meta and meta.get("updated"):
        parts.append(f'<p>The creators last changed something in the game <b>{ago(meta["updated"], now)}</b> '
                     f'({when(meta["updated"])}).</p>')
    if past:
        # ONE list, not two. Until the list below carried the creators' own words
        # this section was preceded by "Latest <game> updates", the newest six laid
        # out in full - which is now the same six entries, with the same title,
        # kind, date and description, printed twice on one page a few hundred
        # pixels apart. The list below says everything it said and 141 more, so it
        # is the one that stays, with its newest three already open so the page
        # still starts with something to read rather than a wall of shut rows.
        #
        # Numbered from the first one we know of, so "update 1" stays update 1 as
        # new ones arrive. Newest at the top, because that is what most people want.
        # Each one opens to what the creators actually wrote.
        #
        # It used to be a bare table of number, title and date, which told somebody
        # searching "patch notes" nothing about what had changed. The text was
        # there all along - 87% of the site's 2,913 past updates carry a real
        # description, median 143 characters - but only the newest six were ever
        # shown. Putting it behind a <details> per entry keeps the list as
        # scannable as the table was while getting all of that writing onto the
        # page, where Google reads it as well: the same trick the 168-hour table
        # uses. Measured cost: nothing at all on half the pages (they have six
        # updates or fewer) and 32KB on the heaviest, Adopt Me and Car Crushers 2.
        #
        # An entry with nothing to say is a plain row rather than a <details> that
        # opens on emptiness, so the little triangle always means there is more.
        #
        # The Kind pill is Roblox's own label. Without one a long game's list is
        # unreadable - Adopt Me's 147 are 97 Festivals and 44 New content, the
        # same weekly party announced over and over - and a reader after real new
        # content had to read every title. We print their word and never decide
        # for ourselves what an update was.
        items = []
        opened = 0
        for i, e in enumerate(past):
            kind = event_kind(e.get("category"))
            tag = f'<span class="ptag">{html.escape(kind)}</span>' if kind else ""
            # The date AND how long ago it was, which is what the six-item list
            # above used to give and the table never did: a reader scanning for
            # "is this game still being worked on" should not have to do date
            # arithmetic against today.
            head = (f'<span class="cnum">{len(past) - i}</span>'
                    f'<span class="ctitle">{html.escape(e["title"])}</span>{tag}'
                    f'<span class="cdate">{when(e["start"])} &middot; '
                    f'{ago(e["start"], now)}{event_notice(e)}</span>')
            desc = clean_desc(e.get("description") or "")
            if len(desc) > 900:
                desc = desc[:900].rsplit(" ", 1)[0] + "\u2026"
            body = impact_line((impact or {}).get(e["start"]))
            if says_something(e.get("subtitle") or ""):
                body += f'<p class="csub">{html.escape(e["subtitle"])}</p>'
            if says_something(desc):
                body += f"<p>{html.escape(desc)}</p>"
            op = " open" if i < 3 else ""
            if op and body:
                opened += 1
            items.append(f'<li><details{op}><summary>{head}</summary>{body}</details></li>'
                         if body else f'<li><div class="cflat">{head}</div></li>')
        kinds = len({event_kind(e.get("category")) for e in past if e.get("category")})
        mix = (f' Roblox sorts them into {kinds} kinds, shown beside each one.'
               if kinds > 1 else '')
        told = sum(1 for e in past if says_something(clean_desc(e.get("description") or ""))
                   or says_something(e.get("subtitle") or ""))
        opens = (f' The newest are open already; press the triangle on any of the '
                 f'other {told - opened} to read what the creators said.'
                 if told > opened > 0 else
                 (' Press the triangle to read what the creators said.' if told == 1 else
                  f' Open any of the {told} with a triangle to read what the creators said.')
                 if told else '')
        parts.append(impact_summary(name, impact))
        parts.append(f'<h3>Every {html.escape(name)} update in order</h3>'
                     f'<p class="mut small">'
                     + ('The one update the creators have put on Roblox that we know of.'
                        if len(past) == 1 else
                        f'The {len(past)} updates and events the creators have put on Roblox '
                        f'that we know of, newest first.')
                     + f' Number 1 is the first we know of, from '
                     f'{when(past[-1]["start"])}.{mix}{opens}</p>'
                     f'<ol class="chg">{"".join(items)}</ol>')
    elif events is not None:
        parts.append('<p class="none">The creators have not posted any updates to the Roblox event '
                     'calendar, so we only know the date above.</p>')
    if spikes:
        rows = []
        for day, ratio in sorted(spikes, key=lambda s: -s[0])[:6]:
            near = [e for e in (events or []) if abs(e["start"] - day) <= 36 * 3600]
            # Two different kinds of claim, and they must not be dressed the same.
            # Where an announced event falls within a day and a half, "lines up
            # with" is correlation stated as correlation, which is all we can
            # honestly offer. Where there is nothing, we used to write "probably an
            # update or a popular video" - a cause with no evidence of any kind
            # behind it, since nothing here reads update logs or video views.
            # Measured 23 Nov 2026: 48 of the 98 flagged days match an event and
            # **50 did not**, so more than half of this table was an invention. It
            # says what it could be without claiming which, because "we do not
            # know" is a real answer and a made-up one is not.
            why = (f'lines up with &ldquo;{html.escape(near[0]["title"])}&rdquo;' if near
                   else "the creators announced nothing that day, so we cannot say "
                        "why &ndash; an update, a video or something else")
            rows.append(f'<tr><td>{when(day)}</td><td>{ratio:.1f}&times; busier &ndash; {why}</td></tr>')
        parts.append(f'<h3>Days the player count jumped</h3><p class="mut small">We flag any day that was '
                     f'at least {SPIKE:g} times busier than the week before it.</p><div class="wrap">'
                     f'<table class="tbl"><tr><th>Day</th><th>What we can tell you</th></tr>'
                     f'{"".join(rows)}</table></div>')
    if not parts:
        return ""
    # The rhythm line is filled in by the page itself, in the visitor's timezone.
    return (f'<div class="card"><h2>{html.escape(name)} changelog</h2>'
            + ('<p id="pattern" class="mut small"></p>' if top else '')
            + f'{"".join(parts)}</div>')


def update_pattern(events, spikes, now):
    """When this game's updates usually land, or None if there is not enough history.

    Creators put their updates on Roblox's own event calendar, so the start times of
    past events show each game's rhythm: plenty of them ship every week on the same
    afternoon. Days we spotted a jump in players count too, but only towards the
    weekday, because a jump is measured over a whole day and has no useful hour.

    Returns the weekday and hour in UTC. The page turns them into the visitor's own
    timezone, the same as every other time on the site.
    """
    past = sorted(e["start"] for e in (events or []) if e["start"] < now)
    at = lambda t: datetime.fromtimestamp(t, timezone.utc)
    weekdays = [at(t).weekday() for t in past] + [at(d).weekday() for d, _ in spikes]
    if len(weekdays) < 8:                 # too little history to call it a habit
        return None
    wd = max(set(weekdays), key=weekdays.count)
    if weekdays.count(wd) / len(weekdays) < 0.3:    # no day stands out, so claim nothing
        return None

    # Only name an hour if one really repeats, instead of whichever happened most by luck.
    hours = [at(t).hour for t in past if at(t).weekday() == wd]
    hour = max(set(hours), key=hours.count) if hours else None
    if hour is not None and hours.count(hour) < max(3, 0.3 * len(hours)):
        hour = None

    # Only claim "every N days" from several gaps that are short enough to be a schedule.
    gaps = [g for g in (round((b - a) / 86400) for a, b in zip(past, past[1:])) if g > 0]
    every = None
    if len(gaps) >= 4:
        med = statistics.median(gaps)
        if med <= 31:
            every = int(med)
    return {"wd": wd, "hour": hour, "every": every, "n": len(weekdays)}


# ------------------------------------------------- what updates did to players
# "Did the update bring players back?" is the question a changelog cannot answer
# on its own, and our readings can - up to a point. For each past update we
# compare the first 24 hours after it started with the SAME 24 hours one week
# earlier, which takes the time of day and the day of the week out of it.
#
# Three things keep this honest:
#   - Hour by hour, not reading by reading. The collector's rate is uneven (6
#     readings one day, 104 another), so each hour's readings are averaged first
#     and only hours we saw in BOTH windows are compared. Fewer than
#     IMPACT_MIN_HOURS shared hours and the update is skipped.
#   - The game's own drift is allowed for in the summary. A game growing 30% a
#     week would make every update look like a 1.3x jump, so `adj` divides out
#     the week-on-week change of the seven days before the update. The per-update
#     line shows the plain observed number and mentions the drift when it is big.
#   - It is correlation. Updates overlap, the week before may have had an update
#     of its own (said so when it did), and a video or a holiday moves players
#     too. Nothing here says an update CAUSED anything.
import bisect

IMPACT_MIN_HOURS = 12      # shared hours needed in the two 24-hour windows
IMPACT_MIN_TREND_H = 72    # shared hours needed in the two weeks for the drift
IMPACT_SUMMARY_MIN = 5     # measurable updates before a summary is written


def update_impact(rows, events, now):
    """{event start: {"ratio", "adj", "trend", "prev"}} for updates we can measure.

    `rows` is the game's (ts, playing) readings in time order. `ratio` is what we
    saw: players in the first 24 hours against the same hours a week before.
    `trend` is the game's week-on-week change going into the update (None when we
    cannot tell), and `adj` is ratio / trend, or the ratio itself without one.
    `prev` is true when another update started in the comparison day.
    """
    if not rows or not events:
        return {}
    ts = [r[0] for r in rows]

    def hourly(t0, hours):
        out = {}
        for t, p in rows[bisect.bisect_left(ts, t0):bisect.bisect_left(ts, t0 + hours * 3600)]:
            out.setdefault(int((t - t0) // 3600), []).append(p)
        return {h: sum(v) / len(v) for h, v in out.items()}

    starts = [e["start"] for e in events]
    res = {}
    for e in events:
        s = e["start"]
        if s + 86400 > now or (e["end"] or s + 86400) >= now:
            continue                      # still running, or its first day not over
        after, before = hourly(s, 24), hourly(s - 7 * 86400, 24)
        common = [h for h in after if h in before and before[h] > 0]
        if len(common) < IMPACT_MIN_HOURS:
            continue
        ratio = ((sum(after[h] for h in common) / len(common))
                 / (sum(before[h] for h in common) / len(common)))
        wk1, wk0 = hourly(s - 7 * 86400, 168), hourly(s - 14 * 86400, 168)
        both = [h for h in wk1 if h in wk0 and wk0[h] > 0]
        trend = None
        if len(both) >= IMPACT_MIN_TREND_H:
            trend = sum(wk1[h] for h in both) / sum(wk0[h] for h in both)
        prev = any(s - 7 * 86400 <= o < s - 6 * 86400 for o in starts if o != s)
        res[s] = {"ratio": ratio, "trend": trend, "prev": prev,
                  "adj": ratio / trend if trend else ratio}
    return res


def ratio_words(r, what="players"):
    """1.3 -> '30% more players than'; 2.5 -> '2.5 times as many players as'."""
    if r >= 1.5:
        return f"{r:.1f} times as many {what} as"
    if r > 1.1:
        return f"{round((r - 1) * 100)}% more {what} than"
    if r >= 0.9:
        return f"about as many {what} as"
    return f"{round((1 - r) * 100)}% fewer {what} than"


def impact_line(m):
    """The observation under one update in the list, or "" when we cannot measure it."""
    if not m:
        return ""
    out = (f'In its first 24 hours we saw <b>{ratio_words(m["ratio"])}</b> in the same '
           f'hours a week before.')
    t = m["trend"]
    if t and t >= 1.15:
        out += f' The game was already growing, by about {round((t - 1) * 100)}% a week.'
    elif t and t <= 0.85:
        out += f' The game was already shrinking, by about {round((1 - t) * 100)}% a week.'
    if m["prev"]:
        out += ' A week before, another update had just started too.'
    return f'<p class="small mut">{out}</p>'


def impact_summary(name, impact):
    """A short section summing up impact_line, only from IMPACT_SUMMARY_MIN updates."""
    vals = sorted(m["adj"] for m in (impact or {}).values())
    if len(vals) < IMPACT_SUMMARY_MIN:
        return ""
    up = sum(1 for v in vals if v > 1.1)
    down = sum(1 for v in vals if v < 0.9)
    mid = vals[len(vals) // 2]
    n = html.escape(name)
    return (f'<h3>What updates did to the {n} player count</h3>'
            f'<p>We have player counts for the first day of <b>{len(vals)}</b> of these '
            f'updates. We compared each first day with the same day a week before. '
            f'After <b>{up}</b> of them the game was busier. After <b>{down}</b> it was '
            f'quieter. After the other {len(vals) - up - down} it was about the same.</p>'
            f'<p class="mut small">This allows for whether the game was already growing '
            f'or shrinking. The middle result was {ratio_words(mid)} the week before. '
            f'It shows what happened around each update, not that the update caused it. '
            f'A holiday, a video or another game can move players too. The line under '
            f'each update below says what we saw for that one.</p>')


def utc_at(ts):
    """'Fri 11 Dec at 7:00 PM UTC'. The browser rewrites it in local time (data-lt)."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    return (f'<span data-lt="{int(ts)}">{when(ts)} at {d.hour % 12 or 12}:{d.minute:02d} '
            f'{"AM" if d.hour < 12 else "PM"} UTC</span>')


def next_update_card(name, s, events, pattern, meta, now, events_page=False):
    """The answer to "when is the next <game> update?", at the top of the page.

    Search Console, Nov 2026: about a thousand impressions a month for "when is the
    next dandys world update", "fisch update time" and the like, at position 6-8,
    and not one click - the page answered it a long way down, inside the
    changelog card. So it is the first card now, in plain HTML, in this order:
    what the creators have ANNOUNCED (a fact), the latest update (a fact), then the
    usual rhythm (our guess, and it says so). Times are written in UTC and the
    browser rewrites them on the reader's clock.
    """
    n = html.escape(name)
    evs = events or []
    started = sorted((e for e in evs if e["start"] <= now), key=lambda e: -e["start"])
    ahead = sorted((e for e in evs if e["start"] > now), key=lambda e: e["start"])
    out = []
    if ahead:
        e = ahead[0]
        kind = event_kind(e.get("category"))
        out.append(f'<p>The next one is already on the Roblox calendar. '
                   f'<b>{html.escape(e["title"])}</b>'
                   + (f' ({html.escape(kind.lower())})' if kind else '')
                   + f' starts on <b>{utc_at(e["start"])}</b>.</p>'
                   f'<p class="nextline">It starts in <span class="cd" '
                   f'data-at="{int(e["start"])}" data-done="moments"></span></p>')
        if len(ahead) > 1 and events_page:
            out.append(f'<p class="small"><a href="/events/{s}">See all {len(ahead)} '
                       f'announced {n} events</a></p>')
    if started:
        e = started[0]
        running = (e["end"] or e["start"] + 86400) >= now
        out.append(f'<p>The latest update was <b>{html.escape(e["title"])}</b>. It started on '
                   f'<b>{when(e["start"])}</b>, {ago(e["start"], now)}'
                   + (', and it is still running.' if running else '.') + '</p>')
    if meta and meta.get("updated"):
        out.append(f'<p class="mut small">Roblox says the creators last changed something '
                   f'in the game {ago(meta["updated"], now)} ({when(meta["updated"])}).</p>')
    if pattern:
        day = DAYS[pattern["wd"]]
        hr = (f' around <b>{hour12(pattern["hour"])} UTC</b>'
              if pattern.get("hour") is not None else '')
        every = f', about every {pattern["every"]} days' if pattern.get("every") else ''
        # PATTERN_JS rewrites #pattern on the reader's own clock.
        out.append(f'<p id="pattern">Updates usually come out on a <b>{day}</b>{hr}{every}.</p>')
        if not ahead:
            nxt = next_update(pattern, now)
            out.append(f'<p>So we expect the next one around <b>{when(nxt)}</b>. That is our '
                       f'guess from past updates. The creators have not promised it.</p>'
                       + next_update_line())
        else:
            out.append('<p class="mut small">That is a habit, not a promise. The date the '
                       'creators announced is the better answer.</p>')
    elif not ahead:
        st = sorted(e["start"] for e in evs if e["start"] <= now)
        gaps = sorted(b - a for a, b in zip(st, st[1:]) if 0 < b - a < 90 * 86400)
        if not st:
            out.append(f'<p>We cannot say. The creators of {n} have not put any updates on '
                       f'Roblox&rsquo;s calendar yet.</p>')
        elif len(gaps) >= 3:
            g = gaps[len(gaps) // 2]
            days = max(1, round(g / 86400))
            due = st[-1] + g
            gap_txt = ("about a week" if 6 <= days <= 8 else
                       f"about {days} day{'s' if days > 1 else ''}")
            out.append(f'<p>We cannot predict the exact day. The creators do not stick to one '
                       f'day of the week. Their updates usually come {gap_txt} apart.</p>')
            if due > now:
                out.append(f'<p>At that pace the next one would be around <b>{when(due)}</b>. '
                           f'That is only a guess.</p>')
            else:
                out.append(f'<p>It has been {round((now - st[-1]) / 86400)} days since the '
                           f'last one. That is longer than usual.</p>')
        else:
            out.append('<p>We cannot predict the next one yet. We have not seen enough '
                       'updates to spot a habit.</p>')
    return (f'<div class="card"><h2>When is the next {n} update?</h2>'
            f'{updates_bell()}{"".join(out)}</div>')


# Rewrites every [data-lt] moment on the reader's own clock. Written without a
# single backslash, which a Python string would eat (see the note in CLAUDE.md).
LOCAL_TIME_JS = """Array.prototype.forEach.call(document.querySelectorAll('[data-lt]'),function(el){
try{var d=new Date(+el.dataset.lt*1000);
el.textContent=d.toLocaleDateString(undefined,{weekday:'short',day:'numeric',month:'short'})+
' at '+d.toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit'})+' your time'}catch(x){}});"""


def past_events_link(name, s, events, now):
    """On an events page: where the past ones went (the updates page lists them)."""
    past = sorted((e for e in (events or []) if (e["end"] or e["start"] + 86400) < now),
                  key=lambda e: -e["start"])
    if not past:
        return ""
    n = html.escape(name)
    e = past[0]
    return (f'<div class="card"><h2>Past {n} events</h2>'
            f'<p>The most recent one was <b>{html.escape(e["title"])}</b>. It ended on '
            f'{when(e["end"] or e["start"])}.</p>'
            f'<p>{"The one past event we know of is" if len(past) == 1 else f"The {len(past)} past events we know of are"} listed '
            f'in order, with what the creators said about each, on the '
            f'<a href="/updates/{s}">{n} updates page</a>.</p></div>')


def similar(card, cards, n=6):
    """The games most like this one: same category first, then closest in size.

    "Similar" means somewhere else you might go instead, so category matters most and
    size second: a game with a million players and one with a thousand feel nothing
    alike even when they are both tycoons. Size is compared on a log scale, so 1K
    against 2K counts as the same sort of gap as 100K against 200K.
    """
    others = [c for c in cards if c["slug"] != card["slug"]]
    mine = max(card["avg"], 1)

    def rank(c):
        same_genre = not (card["genre"] and c["genre"] == card["genre"])
        return (same_genre, abs(math.log(max(c["avg"], 1)) - math.log(mine)))

    return sorted(others, key=rank)[:n]


def similar_html(card, cards):
    picks = similar(card, cards)
    vs = vs_links_html(card, cards)       # "Compare with <B>", sitegen/versus.py
    if len(picks) < 2:
        return vs                         # one lonely suggestion is not worth a heading
    same = sum(1 for c in picks if card["genre"] and c["genre"] == card["genre"])
    note = (f'Other {html.escape(card["genre"].lower())} games with about as many players.'
            if same >= len(picks) - 1 else
            "Games with about as many players, so they feel similar to play.")
    # Deliberately not inside a card: a padded box would make these tiles smaller
    # than the same tiles everywhere else on the site.
    return (row_head("Similar games") +
            f'<p class="mut small" style="margin-top:-4px">{note}</p>{grid(picks)}' + vs)


def similar_updates_html(card, cards, latest, now):
    """Other games' changelogs, at the foot of a game's updates page.

    Search Console, Nov 2026: the /updates/ pages are what actually brings people
    to this site - /updates/dandy-s-world alone had 3,356 impressions in 29 days,
    more than six times the homepage - and until now the body of one linked to
    nothing but the game it was already about. Somebody who arrived from "dandy's
    world updates in order" had to go back to Google to read another game's.

    Same category first and closest in size second, which is the ranking the game
    pages' "Similar games" row already uses, so this is somewhere else you might
    go rather than a list of whatever happens to be newest. Only a game we have an
    update to show for is offered, so no tile leads to an empty page, and each one
    says when that game last changed - which is the question somebody on this page
    is asking.
    """
    picks = [c for c in similar(card, cards, n=len(cards)) if latest.get(c["slug"])][:6]
    if len(picks) < 2:
        return ""                         # one lonely suggestion is not worth a heading
    same = sum(1 for c in picks if card["genre"] and c["genre"] == card["genre"])
    note = (f'Other {html.escape(card["genre"].lower())} games of about the same size, '
            f'and when their creators last announced something.'
            if same >= len(picks) - 1 else
            'Games with about as many players, and when their creators last '
            'announced something.')
    return (row_head("Updates for similar games") +
            f'<p class="mut small" style="margin-top:-4px">{note}</p>'
            + grid(picks,
                   href=lambda c: f'/updates/{c["slug"]}',
                   meta=lambda c: f'<span>{ago(latest[c["slug"]], now)}</span>'))


# This week's updates are the first section of the one updates hub (3 Dec 2026,
# owner's call: "instead of having a roblox updates and a week updates make it say
# game updates and then the first section or row is this week"). /roblox-updates
# was its own page until then and now 301s here from worker/index.js.
WEEK_URL = "/game-updates#this-week"


def latest_updates_html(cards, latest, now, n=6):
    """The games whose creators announced something most recently, on the homepage.

    Measured from Search Console on 2 Dec 2026, before this was built: of the top
    100 searches reaching the site, updates were 77% of the clicks and player
    counts 14%, and "best time to play" - the phrase the homepage's title was built
    around - did not appear at all. The homepage never mentioned updates, and the
    all-games hub at WEEK_URL had no impressions whatever, because nothing
    prominent linked to it. This row is the homepage serving the question most
    people arrive with, and passing its weight to the pages that answer it.

    Only a game whose updates page is in the index is offered. latest already holds
    only games with at least one finished update, so no tile leads to an empty
    page; index_ok() then keeps out a game too new to have been worth listing,
    since linking the homepage at a page we ask Google to ignore spends the
    strongest link on the site on nothing.

    It sits OUTSIDE the grid the search box and the busy/quiet chooser filter -
    those are pointed at one grid by id - so it holds still while somebody
    narrows the list below it, which is right: "what changed lately" does not
    depend on what you typed.
    """
    picks = sorted((c for c in cards if latest.get(c["slug"]) and index_ok(c)),
                   key=lambda c: -latest[c["slug"]])[:n]
    if len(picks) < 2:
        return ""                         # one lonely tile is not worth a heading
    return (row_head("Latest game updates",
                     f'<a class="small" href="{WEEK_URL}">Every update this week &rarr;</a>')
            + grid(picks, "latestupd",
                   href=lambda c: f'/updates/{c["slug"]}',
                   meta=lambda c: f'<span>{ago(latest[c["slug"]], now)}</span>'))


def week_updates_page(items, expected, cards, now):
    """The "This week" section of /game-updates: every update announced across the
    site in the last 7 days. It was a page of its own at /roblox-updates until
    3 Dec 2026; it now returns only the section, and all_updates_page() puts it
    first on the one hub.

    Search Console, Nov 2026: nine of the top ten searches reaching this site are
    about game updates, and each game's /updates/ page answers for one game. This
    answers "what got updated on Roblox this week" across all of them at once, and
    links every row to that game's own changelog, so it is also the one page that
    reaches all of those.

    items     past events that STARTED in the last 7 days, each carrying game/slug.
              Started, not finished: an update that went out three days ago and is
              still running is very much this week's news.
    expected  (when, name, slug) for games whose usual rhythm puts the next update
              inside the next three days. A pattern, and the page says so.

    Days are grouped in UTC, like every other date the builder writes, and the
    heading says so. Nothing here is invented: titles, kinds and descriptions are
    the creators' own, and the "expected" list is update_pattern's, labelled as a
    guess.
    """
    items = sorted(items, key=lambda e: -e["start"])
    games = len({e["slug"] for e in items})
    today = int(now // 86400)
    rows, day_open = [], None
    for e in items:
        d = int(e["start"] // 86400)
        if d != day_open:
            if day_open is not None:
                rows.append("</ul>")
            label = ("Today" if d == today else "Yesterday" if d == today - 1
                     else datetime.fromtimestamp(e["start"], timezone.utc).strftime("%A ")
                     + when(e["start"]).split(" ", 1)[1])
            rows.append(f'<h3 class="wkday">{label}</h3><ul class="evt wk">')
            day_open = d
        desc = clean_desc(e.get("description") or "")
        if len(desc) > 280:
            desc = desc[:280].rsplit(" ", 1)[0] + "…"
        kind = event_kind(e.get("category"))
        rows.append(
            f'<li><b><a href="/updates/{e["slug"]}">{html.escape(e["game"])}</a>: '
            f'{html.escape(e["title"])}</b>'
            + (f'<span class="ptag">{html.escape(kind)}</span>' if kind else "")
            + f'<span class="d">{ago(e["start"], now)}'
            + (' &middot; still running' if (e["end"] or e["start"]) > now else '')
            + '</span>'
            + (f'<p>{html.escape(desc)}</p>' if says_something(desc) else "")
            + '</li>')
    if day_open is not None:
        rows.append("</ul>")
    soon = ""
    if expected:
        li = "".join(
            f'<li><b><a href="/updates/{sl}">{html.escape(nm)}</a></b>'
            f'<span class="d">most likely {when(t)}'
            + (f' around {hour12(int(datetime.fromtimestamp(t, timezone.utc).hour))} UTC'
               if has_hour else '') + '</span></li>'
            for t, nm, sl, has_hour in sorted(expected)[:20])
        soon = ('<h3>Roblox updates expected in the next few days</h3>'
                '<p class="mut small">Worked out from when each game\'s creators usually '
                'post an update. It is a pattern, not an announcement, so the creators can '
                'always change it.</p>'
                f'<ul class="evt wk">{li}</ul>')
    if items:
        lede = (f'{len(items)} update{"s" if len(items) != 1 else ""} from {games} '
                f'Roblox game{"s" if games != 1 else ""} in the last 7 days, newest first. '
                f'Days are in UTC.')
    else:
        lede = 'None of the games we track has announced an update in the last 7 days.'
    body = ('<section id="this-week"><h2>This week</h2>'
            f'<p class="mut small">{lede}</p>'
            # Folded: the updates calendar above it is how people read the week now
            # (feat_calendar.py), and the list is still in the HTML for Google.
            + (f'<details class="wkfold"><summary>This week as a list ({len(items)})'
               f'</summary>{"".join(rows)}</details>' if rows else "")
            + soon + '</section>')
    return body, len(items)


def biggest_updated_html(items, cards, now, n=8):
    """The most played games among this week's updates, as tiles, at the top of
    /game-updates (1 Jan 2027). The page otherwise opens on a calendar drawn by
    script and a list folded away, so somebody arriving - often from an AI
    assistant - had no game to click until they worked the calendar. Each tile
    goes to that game's update log, and only logs Google is asked to index are
    offered, the rule latest_updates_html follows."""
    last = {}
    for e in items:
        last[e["slug"]] = max(last.get(e["slug"], 0), e["start"])
    picks = sorted((c for c in cards if c["slug"] in last
                    and (c.get("index_side") or {}).get("updates")),
                   key=lambda c: -(c.get("avg") or 0))[:n]
    if len(picks) < 3:
        return ""
    return (row_head("Big games that updated this week",
                     '<a class="small" href="#this-week">Every update this week &rarr;</a>')
            + grid(picks, "bigupd", href=lambda c: f'/updates/{c["slug"]}',
                   meta=lambda c: f'<span>updated {ago(last[c["slug"]], now)}</span>'))


def biggest_events_html(live, cards, now, n=8):
    """The most played games with an event running right now, as tiles, at the top
    of /events (1 Jan 2027), for the same reason as biggest_updated_html: the
    page opened on a calendar with nothing to click. Each tile goes to that game's
    events page, which always exists for a game with an event."""
    title = {}
    for e in live:
        if (e.get("end") or e["start"]) > now:
            title.setdefault(e["slug"], e["title"])
    picks = sorted((c for c in cards if c["slug"] in title),
                   key=lambda c: -(c.get("avg") or 0))[:n]
    if len(picks) < 3:
        return ""
    cut = lambda t: html.escape(t if len(t) <= 38 else t[:37].rsplit(" ", 1)[0] + "…")
    return (row_head("Happening now in the biggest games")
            + grid(picks, "bigevt", href=lambda c: f'/events/{c["slug"]}',
                   meta=lambda c: f'<span>{cut(title[c["slug"]])}</span>'))


ALL_UPDATES_URL = "/game-updates"


def all_updates_page(rows, now, week_html="", week_n=0, cal="", top=""):
    """/game-updates: this week's updates first (week_html, from week_updates_page),
    then every game we have an update log for, most recently updated first.

    The week section only shows the last 7 days, so a game that updates once a month
    dropped out of it for three weeks at a time - and on 2 Dec 2026 that left 83 of
    the 236 updates pages Google was asked to index reachable only from their own
    game's tabs and from other updates pages. Those are the pages Search Console
    says bring people here. This page lists every one of them, always, so each is
    one step from a hub whatever its creators did this week.

    rows  dicts of slug, name, start (when the latest finished update began),
          title (the creators' own words for it) and n (how many finished updates
          they have announced). Only games whose updates page is indexed are
          passed in, so nothing here leads to a page we keep out of Google.

    The address is /game-updates rather than /updates because updates/ is already
    a folder of pages, and a file and a folder with the same name is the kind of
    thing a static host can answer either way.
    """
    rows = sorted(rows, key=lambda r: (-r["start"], r["name"].lower()))
    groups = [("Updated in the last 7 days", lambda d: d <= 7),
              ("Updated in the last 30 days", lambda d: 7 < d <= 30),
              ("Last updated more than 30 days ago", lambda d: d > 30)]
    parts = []
    for head, keep in groups:
        mine = [r for r in rows if keep((now - r["start"]) / 86400)]
        if not mine:
            continue
        trs = "".join(
            f'<tr><td><a href="/updates/{r["slug"]}">{html.escape(r["name"])}</a></td>'
            f'<td>{html.escape(r["title"][:90])}</td>'
            f'<td>{when(r["start"])}<br><span class="mut small">{ago(r["start"], now)}'
            f'</span></td><td>{r["n"]:,}</td></tr>'
            for r in mine)
        parts.append(f'<h3 style="margin-top:22px">{head}</h3>'
                     f'<div class="wrap"><table class="tbl"><thead><tr><th>Game</th>'
                     f'<th>Latest update</th><th>Started</th><th>Updates</th>'
                     f'</tr></thead><tbody>{trs}</tbody></table></div>')
    n = len(rows)
    lede = (f'{week_n} update{"s" if week_n != 1 else ""} on Roblox this week, then the '
            f'update log of all {n} game{"s" if n != 1 else ""} we track whose creators '
            f'post their updates on Roblox. Pick a game to see all of its updates in order.'
            if n else 'None of the games we track has announced an update yet. Check back soon.')
    body = (f'<div class="hero"><h1>Roblox game updates</h1>'
            f'<p class="lede">{lede}</p>'
            f'<p class="mut small">Refreshed four times a day from the updates the game '
            f'creators post on Roblox. Dates are in UTC.</p></div>'
            + top
            # The month calendar of updates (sitegen/feat_calendar.py), when built.
            + cal
            + week_html
            + ('<section id="every-game"><h2 style="margin-top:30px">Every game&rsquo;s '
               'update log</h2>'
               '<p class="mut small">&ldquo;Latest update&rdquo; is what the game&rsquo;s '
               'creators called it on Roblox. &ldquo;Updates&rdquo; is how many they have '
               'announced that have finished.</p>' + "".join(parts) + '</section>'
               if parts else "")
            + '<p><a href="/events">Events happening now and coming up</a> &middot; '
              '<a href="/this-week">This week in numbers</a> &middot; '
              '<a href="/">All Roblox player counts</a></p>')
    schema = {"@type": "ItemList", "name": "Roblox game update logs, most recent first",
              "numberOfItems": n,
              "itemListElement": [
                  {"@type": "ListItem", "position": i + 1,
                   "name": f'{r["name"]} updates',
                   "url": abs_url(f'/updates/{r["slug"]}')}
                  for i, r in enumerate(rows[:50])]}
    return body, n, schema


def pass_tags(p, cheapest, newest):
    """The honest labels we can put on a game pass.

    Roblox publishes no sales figures, ratings or reviews for game passes, so there is
    no way to know which one people actually rate. Rather than invent a "recommended"
    badge, these say only what the data really supports: the price, whether Roblox has
    it discounted, and whether it is new.
    """
    tags = []
    if p.get("discounted"):
        tags.append(("On sale now", "sale"))
    if p["price"] == cheapest:
        tags.append(("Cheapest", "cheap"))
    if newest and p.get("created") and p["created"] >= newest:
        tags.append(("Newest", "new"))
    return "".join(f'<span class="ptag {k}">{t}</span>' for t, k in tags)


def pass_card(p, icon, cheapest, newest):
    desc = clean_desc(p.get("description") or "")
    if len(desc) > 260:
        desc = desc[:260].rsplit(" ", 1)[0] + "…"
    pic = (f'<img src="{html.escape(icon)}" alt="" width="64" height="64" loading="lazy">'
           if icon else '<span class="ph" aria-hidden="true">R$</span>')
    return (f'<li class="pass">{pic}<div><b>{html.escape(p["name"])}</b>{pass_tags(p, cheapest, newest)}'
            + (f'<p>{html.escape(desc)}</p>' if desc else
               '<p class="mut">The creators did not say what this one contains.</p>')
            + f'<span class="price">{p["price"]:,} Robux '
              f'<span class="mut">&middot; about ${p["price"] * ROBUX_USD:,.2f}</span></span></div></li>')


def parents_html(passes, icons):
    """What the game sells: pictures, what each pass contains, and what it costs.
    Hidden entirely if Roblox did not answer."""
    if passes is None:
        return ""
    h = '<div class="card"><h2>What costs money</h2>'
    if not passes:
        h += "<p>This game sells <b>no game passes</b> right now.</p>"
    else:
        ps = sorted(passes, key=lambda p: p["price"])
        total = sum(p["price"] for p in ps)
        n = len(ps)
        cheapest = ps[0]["price"]
        made = [p["created"] for p in ps if p.get("created")]
        # "Newest" only means something when one pass is clearly more recent.
        newest = max(made) if len(made) > 1 and max(made) > sorted(made)[-2] else None
        h += (f"<p>This game sells <b>{n} game pass{'es' if n != 1 else ''}</b>, from "
              f"<b>{cheapest:,} to {ps[-1]['price']:,} Robux</b>. Buying every one would cost "
              f"<b>{total:,} Robux</b> (roughly ${total * ROBUX_USD:,.0f} USD).</p>"
              f'<ul class="passes">'
              + "".join(pass_card(p, icons.get(p.get("icon_id")), cheapest, newest) for p in ps[:6])
              + "</ul>")
        if n > 6:
            rows = "".join(f'<tr><td>{html.escape(p["name"])}</td><td>{p["price"]:,}</td></tr>'
                           for p in ps[6:])
            h += (f'<details><summary>The other {n - 6} game passes</summary><div class="wrap">'
                  f'<table class="tbl"><tr><th>Game pass</th><th>Robux</th></tr>{rows}'
                  f'</table></div></details>')
        h += ('<p class="mut small">Cheapest and newest come from Roblox\'s own numbers. We do not say '
              'which pass is best: Roblox does not publish how many people buy each one, so anyone '
              'ranking them is guessing.</p>')
    h += ('<p class="mut small">Games can also sell one-time items inside the game, which are not listed here. '
          'Roblox Parental Controls let you set a monthly spending limit and get alerts about purchases.</p></div>')
    return h
