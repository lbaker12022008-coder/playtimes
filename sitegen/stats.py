# Part of build_site.py: The maths: analyze(), spikes, the dead-or-alive verdict, charts drawn at build time.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- the maths

# A day counts in the day-by-day figures only if we have readings in at least this
# many of its 24 hours.
#
# Those figures bucket samples by calendar day, so the newest bucket is always a day
# still in progress - and the hours it is missing are the LATE ones, which are the
# busy ones. Measured 23 Nov 2026 across every game with 500+ readings: a complete
# day holds readings in 20-24 of its hours (median 24), the newest day holds 14-19
# (median 14), and the first day we ever saw a game holds 1-24 (median 8). Every one
# of 57 games tested ended on a partial day reading LOWER than the day before -
# 2,232 against 2,602 on Work at a Pizza Place, 6,083 against 6,547 on Natural
# Disaster Survival - so every history chart on the site showed every game dipping
# today. An artefact, universal, and quietly undercutting the trends this site
# exists to report.
#
# 18 sits in the gap between those two groups: it keeps 100% of complete days and
# drops 99% of partial ones. It tests COVERAGE rather than how many samples arrived,
# because gaps in collection are normal - a third of the gaps between readings run
# over 25 minutes - while missing whole hours is not.
#
# It does NOT reach index_ok(), which reads the span of our samples and the 168-hour
# coverage, so no page can appear or disappear because of this.
DAY_HOURS_MIN = 18

# How quickly an old reading stops counting towards the week grid, in days. A
# reading a fortnight old pulls half as hard as one from today, one a month old a
# quarter as hard. The shape of a game's week is not fixed - creators add a weekend
# event, a school holiday ends - so the recent shape should win, but slowly enough
# that a quiet hour is still drawn from several weeks of readings rather than one.
#
# Chosen by backtest, not by eye (23 Nov 2026): the last 7 days of all 140 games
# were held back, the grid built from what came before, and each hour's prediction
# scored against what really happened. Dividing the trend out took the median error
# from 18.9% to 16.3% and the worst tenth from 120% to 88%; adding this on top took
# them to 15.9% and 87.2%. Every alternative tried was worse, including using only
# the last 14 days of readings.
HALF_LIFE = 14


def analyze(rows):
    """Turns a game's player counts into everything the pages need.

    rows is [(time, players)] oldest first. Returns a dictionary with:
      week    7x24 table of typical players (Monday first, UTC hours), scaled to
              the size the game is now - the rhythm of a week with the game's own
              rise or fall divided out of it
      daily   [(midnight, typical players)] one entry per WHOLE day, oldest
              first - a day still in progress is left out, see DAY_HOURS_MIN
      trend   % change, last 7 days against the 7 days before
      month   % change, last 14 days against the 14 days before
      change30 % change, last 30 days against the 30 days before, or None until
              each window holds CHANGE30_DAYS days with readings (see change30())
      avg7    typical players over the last 7 days
      peak    the most players we have ever seen
      spikes  days that were much busier than usual
      peaks   [(midnight, typical players, highest seen that day)] oldest first
      first   the time of our oldest player count for this game
      last    the time of our newest player count
      hours   how many of the week's 168 hours we have ever seen this game in
      latest  (time, players) of our newest player count
      low7    (time, players) the lowest single count in the last 7 days
      high7   (time, players) the highest single count in the last 7 days
      peak_at the time we saw `peak`
    """
    by_day = {}
    day_hrs = {}
    stamps = []
    now = rows[-1][0]
    # (day, hour) -> [sum, count]: one cell per clock hour we hold readings in. The
    # typical-moment figures below are built from these, not from raw readings - see
    # typical().
    cells = {}
    for ts, p in rows:
        d = datetime.fromtimestamp(ts, timezone.utc)
        day = ts // 86400
        # Kept so the week grid can be built below without converting every
        # reading's clock a second time.
        stamps.append((d.weekday(), d.hour, day, p))
        by_day.setdefault(day, []).append(p)
        day_hrs.setdefault(day, set()).add(d.hour)
        c = cells.setdefault((day, d.hour), [0, 0])
        c[0] += p
        c[1] += 1
    # Whole days only - see DAY_HOURS_MIN. A game we have never yet watched through
    # a full day keeps what it has rather than being left with an empty chart.
    whole = [d for d in sorted(by_day) if len(day_hrs[d]) >= DAY_HOURS_MIN]
    if not whole:
        whole = sorted(by_day)
    daily = [(d * 86400, round(sum(by_day[d]) / len(by_day[d]))) for d in whole]
    # The same days again, with the highest count we actually saw on each one. The
    # average is our estimate of a typical moment; the maximum is a real observation,
    # and the pages are careful to say which is which.
    peaks = [(d * 86400, round(sum(by_day[d]) / len(by_day[d])), max(by_day[d])) for d in whole]

    # The week grid: what a typical moment at each hour looks like, AT THE SIZE THE
    # GAME IS NOW.
    #
    # It used to be the plain average of every reading we had ever taken at that
    # hour, which quietly mixed two different things: the daily rhythm, which is
    # what this grid is for, and the game's own rise or fall, which is not. For a
    # game that has not moved the two are the same answer. For one that has, the
    # grid was a memory. Measured on 23 Nov 2026 across 148 games: 106 were within
    # 20% of the game as it is now, 19 were out by half or more, and The Hollow -
    # which fell from 96,000 players a day to 209 in the three weeks we watched -
    # had a grid 43 times its real size. Its page said "Busiest: Saturday around
    # 5 PM, about 134,407 players" of a game with about 200 in it. That is not a
    # busy hour, it is a game that died, and the whole point of this site is
    # telling somebody when to turn up.
    #
    # So each reading is divided by the game's level at the time, the hours are
    # averaged as ratios, and the ratios are scaled back up by what the game is
    # doing now. What survives is the shape of a week; what is divided out is the
    # trend.
    #
    # The level is a SEVEN-DAY centred mean, and the seven matters: a level taken
    # from each day on its own would divide out Saturday being busier than Tuesday,
    # which is a real part of the rhythm and one of the things people come here to
    # see. A week-wide window holds every weekday once, so it carries the trend and
    # nothing else.
    #
    # Only whole days set the level (see DAY_HOURS_MIN) - a day we only saw the
    # small hours of would read as a quiet day rather than a short one. Readings on
    # a part-day borrow the nearest whole day's level.
    #
    # Nothing observed is touched by any of this. "Highest seen", "lowest this
    # week" and the peak are single readings we really took and are still reported
    # exactly as they came in: the estimate and the observation stay apart, as they
    # must everywhere on this site.
    dmean = {d: sum(by_day[d]) / len(by_day[d]) for d in whole}
    known = sorted(dmean)
    level = {}
    for d in known:
        win = [dmean[x] for x in known if abs(x - d) <= 3]
        level[d] = sum(win) / len(win)
    # Every day we hold a reading for, including the part-days at each end.
    lv = {}
    for d in by_day:
        if d in level:
            lv[d] = level[d]
        elif known:
            lv[d] = level[min(known, key=lambda x: abs(x - d))]
    # A reading counts for half as much as it would have done a fortnight earlier.
    # The shape of a week really does change - a game adds a weekend event, a school
    # holiday ends - and fourteen days was not picked by eye: see HALF_LIFE.
    rsum = [[0.0] * 24 for _ in range(7)]
    rcnt = [[0.0] * 24 for _ in range(7)]
    sums = [[0] * 24 for _ in range(7)]
    cnt = [[0] * 24 for _ in range(7)]
    newest = rows[-1][0] // 86400
    for wd, hr, day, p in stamps:
        sums[wd][hr] += p
        cnt[wd][hr] += 1
        L = lv.get(day)
        if L:
            w = 0.5 ** ((newest - day) / HALF_LIFE)
            rsum[wd][hr] += w * p / L
            rcnt[wd][hr] += w
    # The shape of each weekday: how busy each hour is against the game's level.
    shape = [[rsum[d][h] / rcnt[d][h] if rcnt[d][h] else None for h in range(24)]
             for d in range(7)]

    # avg7, trend and month: the typical moment over a run of UTC days, worked out
    # as the MEAN OF THE DAYS, each day counting once however often we read it.
    #
    # It used to be the plain mean of every reading in the window, which let the
    # collector's timetable vote. That timetable is anything but even: from 29 Nov
    # 20:09 to 1 Dec 15:47 UTC it ran 3 times instead of about 42, and from 2 Dec it
    # ran about twice as often as before, so on the biggest game 2 Dec held 104
    # readings and 30 Nov 6 - one day outvoting another seventeen to one. "Last week
    # against the week before" was partly measuring when the collector ran.
    #
    # A day's figure is the mean of its 24 hours: each hour we read is the mean of
    # its own readings (so a burst inside one hour counts once), and each hour we
    # did NOT read is filled in from `shape` at the level the hours we did read put
    # the day at. A whole day is simply its hour-balanced mean. A part-day - today,
    # or a day the collector stalled through - would otherwise read as quiet or busy
    # depending on WHICH hours we caught, since today is always missing its late,
    # busy ones.
    #
    # Chosen by simulation, not by eye (2 Dec 2026). The well-collected fortnight to
    # 28 Nov was degraded the way the collector really misbehaves - a different
    # rate every day, a 30-48 hour stall, today cut short - 2,085 times across 139
    # games, and each method scored against the figure from every reading. Median
    # error in the trend, and how often it got the direction wrong:
    #     plain mean of readings (the old way)        4.4 points   10.2%
    #     days weighted by the hours we saw           3.7          9.2%
    #     days, part-days DROPPED (DAY_HOURS_MIN)    10.7         21.0%
    #     days, each its hour-balanced mean          2.8          7.0%
    #     days, gaps filled from the shape (this)    2.5          5.3%
    # Dropping part-days is the worst of all: after a stall plus today, the newest
    # week is left with three or four days. Weighting a day by the hours seen keeps
    # some of the old fault, because a day read rarely is also a day with hours
    # missing. So every day with a reading counts, and counts as one.
    #
    # Days rather than a rolling 168 hours, so the windows line up with `daily`. The
    # newest window is today's part-day plus the six days before it.
    today = now // 86400

    def day_figure(day):
        hm = {h: cells[(day, h)][0] / cells[(day, h)][1]
              for h in range(24) if (day, h) in cells}
        r = shape[datetime.fromtimestamp(day * 86400, timezone.utc).weekday()]
        seen = [h for h in hm if r[h]]
        if not seen:
            return sum(hm.values()) / len(hm)
        k = sum(hm[h] for h in seen) / sum(r[h] for h in seen)
        vals = [hm[h] if h in hm else r[h] * k for h in range(24) if h in hm or r[h]]
        return sum(vals) / len(vals)

    def typical(lo, hi, least=1):
        days = [d for d in range(lo, hi + 1) if d in day_hrs]
        if sum(len(day_hrs[d]) for d in days) < least:
            return None
        return sum(day_figure(d) for d in days) / len(days)

    avg7 = round(typical(today - 6, today) or 0)
    if len(level) >= 3 and avg7:
        week = [[round(shape[d][h] * avg7) if shape[d][h] is not None else None
                 for h in range(24)] for d in range(7)]
    else:
        # Too new to know what its level even is. The plain average is all there is,
        # and a game this new has no page yet anyway (see index_ok).
        week = [[round(sums[d][h] / cnt[d][h]) if cnt[d][h] else None
                 for h in range(24)] for d in range(7)]

    def change(span):
        """% difference between the last `span` days and the `span` days before them,
        each the typical moment of its days (see typical() above)."""
        # Each side needs at least a day's worth of hours read. A game discover.py
        # added eight days ago has a "week before" of one afternoon, and the old
        # maths duly reported Raise a Baby up 121% on the strength of it. That is a
        # week against a few hours, not a week against a week, so there is no trend
        # yet - which is what a game that new already shows everywhere else.
        a = typical(today - span + 1, today, 24)
        b = typical(today - 2 * span + 1, today - span, 24)
        return round((a - b) / b * 100, 1) if a and b else None

    def change30():
        """The last 30 days against the 30 before, each the typical moment of its
        days exactly as `trend` is - or None until BOTH windows hold CHANGE30_DAYS
        days with readings in them.

        A new field rather than a change to `month`, which is really 14 days
        against 14 and feeds verdict(). Measured 2 Dec 2026: no game qualifies
        yet (the oldest had 32.9 days), the launch games start to around
        31 Dec 2026, and until then the pages print nothing about it at all.
        """
        a_days = sum(1 for d in range(today - 29, today + 1) if d in day_hrs)
        b_days = sum(1 for d in range(today - 59, today - 29) if d in day_hrs)
        if a_days < CHANGE30_DAYS or b_days < CHANGE30_DAYS:
            return None
        a = typical(today - 29, today, 24)
        b = typical(today - 59, today - 30, 24)
        return round((a - b) / b * 100, 1) if a and b else None

    peak_at = max(rows, key=lambda r: r[1])[0]
    habits = day_habits({d: day_figure(d) for d in whole}, week)
    if habits:
        # Kept by the week grid's identity so week_facts(), which is handed only
        # the grid, can find them - and so the pages can compare one game with
        # the median of every game, which only exists once pass one is done.
        SITE_HABITS[id(week)] = habits
    rec = records(by_day, day_hrs)
    # A "best week" below the week we are in now is not a record, it is a run of
    # whole days that happens to leave the present out. It happens when the newest
    # days are busy but not whole - the collector stalled through 30 Nov and 1 Dec
    # 2026 while Adopt Me ran an event, so its best whole week was 294,422 beside
    # a typical moment of 412,714 this week. 15 of 139 games on 2 Dec. The row is
    # left out rather than printed under a number that beats it.
    if rec and rec["week"] and avg7 > rec["week"][2]:
        rec["week"] = None
    return {"week": week, "daily": daily, "peaks": peaks,
            "trend": change(7), "month": change(14), "change30": change30(),
            "avg7": avg7,
            "peak": max(p for _, p in rows),
            "spikes": find_spikes(daily),
            "first": rows[0][0], "last": rows[-1][0],
            "hours": sum(1 for row in week for v in row if v is not None),
            # Searchers ask for "player count right now", "lowest" and "highest" in
            # those words, so the pages answer with real single readings - each with
            # the moment we took it, since an observation without a time is a guess.
            # A zero is left out of the lowest: it is far likelier a failed reading
            # than a game with nobody in it.
            "latest": rows[-1],
            "low7": min(((ts, p) for ts, p in rows if now - ts <= 7 * 86400 and p > 0),
                        key=lambda r: r[1], default=None),
            "high7": max(((ts, p) for ts, p in rows if now - ts <= 7 * 86400),
                         key=lambda r: r[1], default=None),
            "peak_at": peak_at,
            # The busiest whole day and best 7 whole days, or None until the game
            # has RECORD_DAYS whole days behind it. See records().
            "records": rec,
            # Weekend lift, day-to-day steadiness and the busy time of day, or
            # None before HABIT_DAYS whole days. See day_habits().
            "habits": habits,
            # What a typical moment looked like on the day we saw that peak.
            #
            # The key numbers put the all-time peak directly under today's typical
            # count, and on a game that has since shrunk the pair reads as nonsense:
            # The Hollow says 507,606 against 286, which is 1,775x. Measured across
            # all 140 games on 23 Nov 2026, that gap is almost never the peak being
            # strange - within a single day no game's peak reached even 10x that
            # day's own average, and only 12% reached 3x - it is the game having
            # been a different size then. The Hollow was typically running 96,173
            # the day it peaked. So the honest context is the level at the time,
            # not a multiple of a level from weeks later.
            #
            # None when the peak fell on a day we did not watch all the way through
            # (see DAY_HOURS_MIN), because there is then no whole-day figure to
            # quote and a partial one would be the very artefact we just removed.
            "peak_day": next((v for t, v in daily if t // 86400 == peak_at // 86400), None),
            "days": round((rows[-1][0] - rows[0][0]) / 86400, 1)}


# How many whole days (see DAY_HOURS_MIN) a game needs before its busiest day and
# best week are printed as records. Measured 2 Dec 2026: the biggest whole day fell
# in a game's first week of tracking for 84 of 139 launch games and 116 of 132
# games discover.py added - discover adds a game at its surge, so before about a
# month a "record" is only ever the week it trended. Four weeks is where the
# record starts to say something about the game rather than about our arrival.
RECORD_DAYS = 28

# How many days with readings EACH 30-day window needs before the 30-day change is
# printed. From the data audit of 2 Dec 2026: 25 of 30 tolerates an outage like the
# one on 30 Nov - 1 Dec 2026 without letting a half-empty month speak. Below it the
# pages say nothing at all, rather than "not enough data yet".
CHANGE30_DAYS = 25


# A game's own habits - how much busier its weekends are, how steady it is from
# one weekday to the next, and when in the day it fills up - are only described
# once it has this many whole days behind it. Three weeks gives about nine
# weekend days and fifteen weekdays to average; fewer, and one odd weekend
# decides the sentence.
#
# Why these exist at all (8 Dec 2026): an audit found the game pages were the
# same sentences with different numbers, which is what Google's core updates
# punish as scaled content. These are facts that genuinely differ between
# games, measured on 139 games with 21+ whole days: a typical weekend day runs
# 1.23x to 1.78x a weekday (10th to 90th percentile, median 1.50), and a typical
# weekday moves 4.7% to 12.7% from the one before (median 7.9%). Each page says
# where its game sits against the median of every game, which is the part a
# reader could not work out from the numbers on the page.
HABIT_DAYS = 21
HOURLY_DAYS = 10
# id(week grid) -> that game's habits, filled in by analyze() during pass one so
# pass two can compare each game with all of them. See site_habit().
SITE_HABITS = {}


def day_habits(figs, week):
    """Three habits of one game, or None while it has none to speak of.

    The weekend and steadiness figures need HABIT_DAYS whole days. The time of
    day needs only HOURLY_DAYS, because it comes from the week grid, which has
    already averaged several readings into every hour by then.

    figs is {day number: typical moment} for whole UTC days, each the
    hour-balanced day figure that avg7 and the trend are built from.

    weekend  a typical Saturday or Sunday against a typical weekday. Each day is
             taken against the 7-day window centred on it, so a game that grew or
             shrank over the weeks does not tilt the answer - the same reason the
             week grid divides the trend out. Only days with a full window count.
    steady   the median move from one weekday to the next (Mon to Tue ... Thu to
             Fri), as a fraction. Weekend steps are left out on purpose, or every
             weekend game would read as "swingy" for the very lift described above.
    hourly   the week grid's 24 hours averaged across the days, for the time of
             day the game fills up.
    swing    the week grid's busiest hour over its quietest, so swing_text() can
             say whether that gap is big for a game on this site.
    All three are estimates built from averages, and the pages word them so.
    """
    days = sorted(figs)[-56:]
    hourly = None
    if len(days) >= HOURLY_DAYS and all(
            sum(1 for d in range(7) if week[d][h] is not None) >= 5 for h in range(24)):
        hourly = [statistics.mean(week[d][h] for d in range(7) if week[d][h] is not None)
                  for h in range(24)]
    # Busiest hour of the week over the quietest, as swing_text() prints it.
    cells = [v for row in week for v in row if v is not None]
    swing = (max(cells) / min(cells) if len(cells) >= 12 and min(cells) >= 1 and
             len(days) >= HOURLY_DAYS else None)
    if len(days) < HABIT_DAYS:
        return ({"weekend": None, "steady": None, "hourly": hourly, "swing": swing}
                if hourly or swing else None)
    ratios = {}
    for d in days:
        win = [figs[x] for x in range(d - 3, d + 4) if x in figs]
        if len(win) == 7 and sum(win):
            ratios[d] = figs[d] / (sum(win) / 7)
    # 1 Jan 1970 was a Thursday, so (day + 3) % 7 is Monday 0 .. Sunday 6.
    we = [r for d, r in ratios.items() if (d + 3) % 7 >= 5]
    wd = [r for d, r in ratios.items() if (d + 3) % 7 < 5]
    weekend = (sum(we) / len(we)) / (sum(wd) / len(wd)) if len(we) >= 4 and len(wd) >= 8 else None
    moves = [abs(figs[d + 1] / figs[d] - 1) for d in days
             if d + 1 in figs and figs[d] > 0 and (d + 3) % 7 < 4]
    steady = statistics.median(moves) if len(moves) >= 10 else None
    return {"weekend": weekend, "steady": steady, "hourly": hourly, "swing": swing}


def site_habit(key):
    """The median of one habit across every game that has it, or None.

    For "hourly" it is the hour of day with the biggest share of the day across
    every game - each game as a share of its own busiest hour, so one huge game
    cannot drown out forty small ones, the rule share_week() follows too.
    """
    vals = [h[key] for h in SITE_HABITS.values() if h.get(key) is not None]
    if len(vals) < 20:
        return None
    if key != "hourly":
        return statistics.median(vals)
    share = [0.0] * 24
    for prof in vals:
        top = max(prof) or 1
        for h in range(24):
            share[h] += prof[h] / top
    return max(range(24), key=lambda h: share[h])


def records(by_day, day_hrs):
    """The busiest whole day and the best run of 7 whole days we have recorded.

    Returns None until the game has RECORD_DAYS whole days, else
    {"day": (midnight, typical), "week": (first midnight, last midnight, typical) or
    None, "whole": how many whole days}. Both figures are TYPICAL ones - the mean
    of a day's readings, the same number the day-by-day graph and its table print
    for that day, so the record and the graph cannot disagree. The highest single
    reading is the observation and already has its own row (`peak`).

    A week is seven CONSECUTIVE whole days. A day the collector stalled through
    (30 Nov 2026 held readings in 3 hours) breaks the run rather than being
    stepped over, so no "best week" is ever six days and a gap.
    """
    whole = [d for d in sorted(by_day) if len(day_hrs[d]) >= DAY_HOURS_MIN]
    if len(whole) < RECORD_DAYS:
        return None
    mean = {d: sum(by_day[d]) / len(by_day[d]) for d in whole}
    bd = max(whole, key=lambda d: mean[d])
    wk = None
    for d in whole:
        run = [d + i for i in range(7)]
        if all(x in mean for x in run):
            v = sum(mean[x] for x in run) / 7
            if wk is None or v > wk[2]:
                wk = (d * 86400, run[-1] * 86400, round(v))
    return {"day": (bd * 86400, round(mean[bd])), "week": wk, "whole": len(whole)}


def find_spikes(daily):
    """Days that were much busier than the week before them: [(day, how many times busier)].

    These are almost always an update, a seasonal event, or a popular video about the game.
    """
    out = []
    for i, (day, v) in enumerate(daily):
        before = [x for _, x in daily[max(0, i - 7):i]]
        if len(before) < 4:
            continue
        normal = statistics.median(before)
        if normal > 0 and v / normal >= SPIKE:
            out.append((day, round(v / normal, 2)))
    # If a spike lasted several days, keep only the biggest day of that run.
    best = []
    for day, ratio in out:
        if best and day - best[-1][0] <= 2 * 86400:
            if ratio > best[-1][1]:
                best[-1] = (day, ratio)
        else:
            best.append((day, ratio))
    return best


def verdict(a):
    """Answers "is this game dead?" in plain English.

    Returns (label, colour, sentence, trend). The sentence opens by answering the
    question the "Is X dead?" card asks - "No.", "Not dead, but it is sliding." -
    and `trend` is the rest of it without that answer, for anywhere the question
    being asked is a different one.

    That split exists because the questions page asks "Do people still play X?",
    answers it "Yes" with a live count, and then glued this whole sentence on after
    it: on 18 Nov 2026, 42 of the 140 live pages read "Yes. 263,503 people were
    playing Adopt Me at our last check... No. It is picking up a little." Both
    halves are written out here rather than cut apart with a regex at the other
    end, so rewording one cannot quietly stop the other from working.
    """
    t, m, days = a["trend"], a["month"], a["days"]
    if days < 10 or t is None:
        # No lead to strip: this one does not answer yes or no in the first place.
        rest = ("We have not been watching this game long enough to say which way it is "
                "going. Check back in a week or two.")
        return ("Too new to say", "var(--l3)", rest, rest)
    # The last two weeks matter most; the longer view stops one odd week fooling us.
    score = t if m is None else t * 0.65 + m * 0.35
    players = short(a["avg7"])
    if score >= 15:
        rest = (f"More people are playing than a week ago, with about {players} "
                f"in the game at a typical moment.")
        return ("Growing", "var(--l1)", "No, the opposite. " + rest, rest)
    if score >= 5:
        rest = f"It is picking up a little, with about {players} players at a typical moment."
        return ("Slowly growing", "var(--l1)", "No. " + rest, rest)
    if score > -5:
        rest = (f"It has about the same number of players as last week: roughly {players} "
                f"at a typical moment.")
        return ("Steady", "var(--l2)", "No. " + rest, rest)
    if score > -20:
        rest = (f"Fewer people are playing than a week ago, though about "
                f"{players} are still in the game at a typical moment.")
        return ("Getting quieter", "var(--l4)", "Not dead, but it is sliding. " + rest, rest)
    rest = (f"It is dropping quickly: a lot fewer people than a week ago. About {players} "
            f"players are still there at a typical moment, so it is quiet rather than empty.")
    return ("Losing players fast", "var(--l5)", rest, rest)


def scrub(svg, h, labels, ys, texts, hues, pre="", post="", cls=""):
    """Wraps a chart drawn here at build time so it can be dragged like the hourly graph.

    The chart itself stays a plain SVG, so a search engine and anybody with
    JavaScript off still see it. On top go a dashed line and one dot per series,
    which SCRUB_JS in SHARED_JS slides along as somebody drags, hovers, taps or
    presses the arrow keys, writing that point's numbers into the readout below.

    Every position is worked out HERE, from the same x()/y() that drew the line,
    and handed over as percentages of the box - so the browser does no maths of its
    own and the dot cannot drift off the line the way graphCursor would if its H
    stopped matching dayGraph's. Percentages also matter because these charts use
    preserveAspectRatio="none": a circle drawn inside the SVG would be squashed
    into an oval, so the dots are HTML on top instead.

    labels: one per point. ys: per point, one viewBox y per series. texts: per
    point, the readout's HTML. hues: one CSS colour name per series ("acc", "alt").
    pre/post: extra HTML drawn behind / in front of the line (graph_frame()), and
    cls an extra class for the box.
    """
    n = len(labels)
    pts = [[round(i / (n - 1) * 100, 2), [round(y / h * 100, 2) for y in ys[i]], texts[i]]
           for i in range(n)]
    dots = "".join(f'<b class="sdot" style="border-color:var(--{c})"></b>' for c in hues)
    pdots = "".join(
        f'<b class="pdot" style="left:{pt[0]}%;top:{pt[1][k]}%;'
        f'background:var(--{c})"></b>'
        for pt in pts for k, c in enumerate(hues))
    return (f'<div class="scrub{" " + cls if cls else ""}" tabindex="0" role="group" aria-label="Drag across the '
            f'graph, or use the arrow keys, to read any day" '
            f'data-scrub="{html.escape(json.dumps(pts, separators=(",", ":")))}">{pre}{svg}'
            f'<i class="sline" hidden></i>{pdots}{post}{dots}</div>'
            f'<p class="readout chartout" aria-live="polite"></p>')


def sparkline(daily, spikes):
    """A line chart of the last 45 days, with the spike days picked out.

    Framed by graph_frame(): a scale on the left, the newest day ringed, and the
    first and last dates underneath."""
    pts = daily[-45:]
    if len(pts) < 3:
        return ""
    vals = [v for _, v in pts]
    lo, top, ticks = nice_scale(vals)
    # Kept level with .spark's CSS height: preserveAspectRatio is none, so a
    # coordinate space taller than the box drawn on screen only thins the line.
    w, h = 600, 190
    x = lambda i: round(i / (len(pts) - 1) * w, 1)
    y = lambda v: round(GRAPH_PAD_TOP + (top - v) / (top - lo)
                        * (h - GRAPH_PAD_TOP - GRAPH_PAD_BOT), 1)
    line = " ".join(f"{x(i)},{y(v)}" for i, (_, v) in enumerate(pts))
    spike_days = {d for d, _ in spikes}
    svg = (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" '
           f'aria-label="Typical players each day over the last {len(pts)} days">'
           f'<defs>{wash("gwspark", "acc", .34)}</defs>'
           f'<polygon points="0,{y(lo)} {line} {w},{y(lo)}" fill="url(#gwspark)"/>'
           f'<polyline points="{line}" fill="none" stroke="var(--acc)" stroke-width="2.5" '
           f'vector-effect="non-scaling-stroke" '
           f'stroke-linejoin="round" stroke-linecap="round"/></svg>')
    # Spike days are HTML dots like every other reading, only bigger and in the
    # second colour: a circle inside this stretched SVG would be drawn as an oval.
    spk = "".join(f'<b class="pdot gspk" style="left:{round(i / (len(pts) - 1) * 100, 2)}%;'
                  f'top:{round(y(v) / h * 100, 2)}%;background:var(--alt)"></b>'
                  for i, (d, v) in enumerate(pts) if d in spike_days)
    behind, front = graph_frame(h, [d for d, _ in pts], ticks, y, [(vals[-1], "acc")])
    texts = [f'<b>{when(d)}</b> &middot; about <b>{v:,}</b> players'
             + (' &middot; much busier than usual' if d in spike_days else '')
             for d, v in pts]
    note = ('<span class="k spk"></span>A day that was much busier than usual. '
            if spk else "")
    note += scale_note(lo).strip()
    return (scrub(svg, h, [d for d, _ in pts], [[y(v)] for _, v in pts], texts, ["acc"],
                  pre=behind, post=spk + front, cls="gax")
            + (f'<p class="hleg">{note}</p>' if note else ""))


def levels_string(week):
    """Squashes a game's 7x24 table into 168 digits (0 = no data, 1 = very quiet, 5 = very busy).

    The homepage needs every game's shape to work out what is quiet *right now* in the
    visitor's own timezone, and 168 digits per game is small enough to put straight in the page.
    """
    vals = sorted(v for row in week for v in row if v is not None)
    if not vals:
        return "0" * 168
    q = [vals[int(p * (len(vals) - 1))] for p in (.2, .4, .6, .8)]
    out = []
    for row in week:
        for v in row:
            out.append("0" if v is None else str(1 + sum(1 for t in q if v > t)))
    return "".join(out)
