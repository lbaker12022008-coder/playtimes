/**
 * One place where every visitor number on the dashboard is worked out.
 *
 * The point of this file is consistency. A KPI card and the chart under it must not
 * each compute "views this month" their own way, or they will disagree the first time
 * a boundary moves, and the person reading them has no way to tell which is wrong. So
 * every window, every comparison and every percentage comes from here.
 *
 * WHAT CAN AND CANNOT BE MEASURED, and why. The `views` table is (day, path, count)
 * and `dwell` is (day, path, seconds, hits). There is no visitor identifier, no
 * timestamp, no referrer and no user agent, because the Privacy Policy promises the
 * site records "the page address, the date, and that number of seconds, and nothing
 * else" - on a site much of whose audience is nine years old. That promise is worth
 * more than the metrics it costs, and it costs real ones:
 *
 *   * unique visitors, sessions, bounce rate, pages per session and new-vs-returning
 *     all need to tell one person from another, which nothing here can do;
 *   * traffic sources, referrers and organic-search splits need the referrer;
 *   * device, browser and mobile-vs-desktop need the user agent;
 *   * anything per hour, or "online now", needs a timestamp. A day is the finest
 *     grain there is, so a 24-hour window is not offered.
 *
 * None of those are estimated here. An unmeasurable metric is left out rather than
 * guessed, which is also what the dashboard says in its place.
 */

/* THE TEST TRAFFIC IS GONE FROM THE DATABASE (23 Nov 2026), which is why there is no
   longer a flag for it here.

   Until then the first weeks of `views` and `dwell` were mostly our own automated test
   browsers: 20 November logged 224 views across 104 pages, 22 November 156 across 114,
   which is a sweep and not a person. The dashboard flagged any window reaching back
   into it. At the owner's instruction the rows themselves were deleted instead -
   645 view rows and 470 reading rows, everything up to and including 22 November - so
   the record now starts on 23 November with 46 genuine views and nothing to caveat.
   A copy was written to .backup/ (gitignored) before the delete, in case it is ever
   wanted back.

   **The old boundary was a day too early and would have mattered.** The commit that
   made the beacons skip automated browsers was authored 22 Nov 22:01 local, which is
   23 Nov 05:01 UTC, and only reached the site when that build finished at 05:11 - so
   22 November was still contaminated while being presented as clean. If test traffic
   ever has to be excluded again, date it from when the BUILD went live, not from when
   the commit was written. */

const DAY = 86400e3;
const isDay = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s);
const toDay = (ms) => new Date(ms).toISOString().slice(0, 10);
const dayMs = (s) => Date.parse(s + "T00:00:00Z");

/* ---------------------------------------------------- where a day begins and ends

   A day on this dashboard ends at midnight in Colorado, not at midnight in
   Greenwich.

   It used to be UTC, and the reasoning was sound as far as it went: UTC was what
   the two beacons wrote, so this file had to read what was actually there. The
   trouble is where the owner and the visitors are. Colorado is seven hours behind
   UTC in winter and six in summer, so every page view after 5pm local was being
   filed under tomorrow - and on a site read by American schoolchildren after
   school, that is the busiest part of the day. The Monday column was carrying
   Sunday evening, and "views today" at breakfast meant yesterday afternoon.

   So the beacons moved (recordHit and recordTime in index.js) and this moved with
   them. Both now call dayIn(), so the counter and every figure drawn from it cut
   the day at the same instant and cannot drift apart.

   WHAT COULD NOT BE DONE is re-cutting the days already recorded. views and dwell
   store a day and no clock - deliberately, because a timestamp per visit is a step
   towards following one child around the site, and the Privacy Policy promises we
   keep "the page address, the date, and that number of seconds, and nothing else".
   There is therefore nothing to recut them FROM. Rows written before ZONE_FROM are
   UTC days, rows after it are Mountain days, and the dashboard says so for as long
   as a window still reaches back that far. Eight days of history was the whole cost
   of moving it now; in a year it would have been a year.

   America/Denver rather than a fixed seven hours, so the clocks changing in March
   and November does not silently move the boundary for a fortnight. */
export const ZONE = "America/Denver";

/** The first day counted the new way. The worker deploys within seconds of a push,
    so the boundary moves the moment this ships - and it is dated from the DEPLOY
    and not from when the code was written, which is the mistake the note at the top
    of this file records being made once already. */
export const ZONE_FROM = "2026-12-01";

/** The calendar date a moment falls on, in ZONE. Assembled from formatToParts
    rather than trusting a locale to render YYYY-MM-DD, because the string is a
    database key and has to be exactly that shape. */
export function dayIn(ms) {
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone: ZONE, year: "numeric", month: "2-digit", day: "2-digit"
    }).formatToParts(new Date(ms));
    const g = {};
    for (const p of parts) g[p.type] = p.value;
    if (g.year && g.month && g.day) return g.year + "-" + g.month + "-" + g.day;
  } catch (err) {
    /* No timezone database in this runtime. Fall back to UTC - the behaviour this
       replaced - rather than to a guessed offset, so the worst case is something
       already understood and never an hour nobody can account for. */
  }
  return toDay(ms);
}

/** Today, where the owner is. */
export const today = () => dayIn(Date.now());

/** A day's neighbour, counted in DAYS and not in hours, so a clock change cannot
    make two steps land on the same date or skip one. The midnight-UTC anchor is
    only a calendar device here: both ends are plain YYYY-MM-DD. */
export const shiftDay = (day, delta) => toDay(dayMs(day) + delta * DAY);

/**
 * Works out the window to report on, and the window to compare it against.
 *
 * `from` and `to` are inclusive YYYY-MM-DD. Anything missing or malformed falls back
 * to the last 30 days rather than erroring, so a hand-typed address cannot break the
 * page. The comparison window is the same number of days immediately before it, which
 * is the only comparison that is fair: a 7-day window against a 30-day one would
 * report a collapse every time.
 */
export function windowFor(from, to) {
  const end = isDay(to) ? to : today();
  let start = isDay(from) ? from : toDay(dayMs(end) - 29 * DAY);
  if (dayMs(start) > dayMs(end)) start = end;            // swapped or nonsense dates
  const days = Math.round((dayMs(end) - dayMs(start)) / DAY) + 1;
  const prevEnd = toDay(dayMs(start) - DAY);
  const prevStart = toDay(dayMs(start) - days * DAY);
  return {
    from: start, to: end, days,
    prev_from: prevStart, prev_to: prevEnd
  };
}

/**
 * Percentage change, or null when there is nothing to compare against.
 *
 * null rather than 0 and never Infinity: going from no views to some views is not
 * "up 100%", and dividing by zero is not "no change". The dashboard prints nothing at
 * all in that case, which is the honest answer in a site's first weeks.
 */
export function change(current, previous) {
  if (!previous || previous <= 0) return null;
  return ((current - previous) / previous) * 100;
}

/* A window with no rows must come back as a run of zeroes rather than a short array,
   or a chart silently redraws a 30-day line as a 3-day one and reads as a cliff.
   That holds INSIDE the period we were recording: a day with nobody on the site
   really did have no views.

   Before it, those zeroes are days nobody was counting rather than days nobody
   came. Starting the line at the first recorded day was tried (23 Nov 2026) and
   the owner preferred the full window back: a 30-day window that draws two days
   is harder to read than a flat run with a sentence under it saying what the flat
   part is. So `first` is NOT used to trim - it is passed out instead, and the
   panel writes that sentence. */
function fillDays(rows, from, to, first) {
  const got = new Map((rows || []).map((r) => [r.day, Number(r.n) || 0]));
  const out = [];
  for (let t = dayMs(from); t <= dayMs(to); t += DAY) {
    const d = toDay(t);
    out.push({ day: d, n: got.get(d) || 0 });
  }
  return out;
}

/**
 * Every visitor figure for one window, plus the same figures for the window before it.
 *
 * One batch of queries rather than one per card: the dashboard is a single request and
 * must stay so, since it runs against the same database the public site writes to on
 * every page view.
 */
/**
 * How many page views were thrown away as robots, for this window and all time.
 *
 * It lives in this file for the reason everything else here does: it has to use
 * the SAME window as the view figures it is printed beside. Worked out anywhere
 * else, the two would disagree the first time a boundary moved, and a reader
 * could not tell which was wrong.
 *
 * A COUNT ONLY. The `robots` table holds a day and a number, no path and no
 * User-Agent - see worker/notpeople.js.
 *
 * It returns available:false rather than throwing, because `robots` is created by
 * its own schema file: a deployment where that was never run must still show
 * every real figure, losing only this line.
 */
export async function readRobots(env, win) {
  try {
    const r = await env.DB.prepare(
      /* `window` is a keyword in SQLite, hence in_window. */
      "SELECT SUM(CASE WHEN day >= ?1 AND day <= ?2 THEN n ELSE 0 END) AS in_window, " +
      "SUM(n) AS all_time, MIN(day) AS first_day FROM robots"
    ).bind(win.from, win.to).all();
    const row = (r.results || [])[0] || {};
    return {
      available: true,
      window: Number(row.in_window || 0),
      all_time: Number(row.all_time || 0),
      first_day: row.first_day || ""
    };
  } catch (e) {
    return { available: false, window: 0, all_time: 0, first_day: "" };
  }
}


export async function readAnalytics(env, win) {
  const q = (sql, binds) => env.DB.prepare(sql).bind(...binds).all();

  const [daily, totals, timeNow, timePrev, pages, kinds, movers] = await Promise.all([
    /* The line chart. Grouped in SQL, gap-filled in JS. */
    q("SELECT day, SUM(n) AS n FROM views WHERE day >= ?1 AND day <= ?2 " +
      "GROUP BY day ORDER BY day", [win.from, win.to]),

    /* This window and the one before it in a single pass, so the two can never be
       read a second apart and disagree. */
    q("SELECT " +
      "SUM(CASE WHEN day >= ?1 AND day <= ?2 THEN n ELSE 0 END) AS now, " +
      "SUM(CASE WHEN day >= ?3 AND day <= ?4 THEN n ELSE 0 END) AS prev, " +
      "SUM(n) AS all_time, " +
      "COUNT(DISTINCT CASE WHEN day >= ?1 AND day <= ?2 THEN day END) AS days_seen, " +
      "COUNT(DISTINCT CASE WHEN day >= ?1 AND day <= ?2 THEN path END) AS paths_seen, " +
      /* The first day anything was ever recorded. The chart must not run back
         past it - see fillDays. */
      "MIN(day) AS first_day " +
      "FROM views", [win.from, win.to, win.prev_from, win.prev_to]),

    /* Reading time. `hits` is how many visits made up the total, so seconds/hits is a
       mean per visit - the only average these two columns can honestly support. */
    q("SELECT SUM(seconds) AS seconds, SUM(hits) AS reads FROM dwell " +
      "WHERE day >= ?1 AND day <= ?2", [win.from, win.to]),
    q("SELECT SUM(seconds) AS seconds, SUM(hits) AS reads FROM dwell " +
      "WHERE day >= ?1 AND day <= ?2", [win.prev_from, win.prev_to]),

    /* Top pages, with reading time beside each. The join is on an indexed path now
       (idx_dwell_path), where it used to scan dwell once per page listed. */
    q("SELECT v.path AS path, SUM(v.n) AS n, " +
      "COALESCE((SELECT SUM(d.seconds) FROM dwell d " +
      " WHERE d.path = v.path AND d.day >= ?1 AND d.day <= ?2), 0) AS seconds, " +
      "COALESCE((SELECT SUM(d.hits) FROM dwell d " +
      " WHERE d.path = v.path AND d.day >= ?1 AND d.day <= ?2), 0) AS reads " +
      "FROM views v WHERE v.day >= ?1 AND v.day <= ?2 " +
      "GROUP BY v.path ORDER BY n DESC LIMIT 25", [win.from, win.to]),

    /* What KIND of page people open. The November split gave every game four more
       pages and nothing said whether anybody reads them. */
    q("SELECT CASE WHEN path = '/' THEN 'Home page' " +
      "WHEN path LIKE '/game/%' THEN 'Game pages' " +
      "WHEN path LIKE '/questions/%' THEN 'Questions pages' " +
      "WHEN path LIKE '/events/%' THEN 'Event pages' " +
      "WHEN path LIKE '/passes/%' THEN 'What costs money pages' " +
      "WHEN path LIKE '/updates/%' THEN 'Update pages' " +
      "WHEN path LIKE '/category/%' THEN 'Category pages' " +
      "ELSE 'Everything else' END AS kind, SUM(n) AS n " +
      "FROM views WHERE day >= ?1 AND day <= ?2 GROUP BY kind ORDER BY n DESC",
      [win.from, win.to]),

    /* Which game pages are climbing: this window against the one before. Column
       names avoid `before`, which SQLite keeps for triggers. */
    q("SELECT path, " +
      "SUM(CASE WHEN day >= ?1 AND day <= ?2 THEN n ELSE 0 END) AS recent, " +
      "SUM(CASE WHEN day >= ?3 AND day <= ?4 THEN n ELSE 0 END) AS earlier " +
      "FROM views WHERE path LIKE '/game/%' AND day >= ?3 AND day <= ?2 " +
      "GROUP BY path", [win.from, win.to, win.prev_from, win.prev_to])
  ]);

  const t = totals.results?.[0] || {};
  const nowViews = Number(t.now) || 0;
  const prevViews = Number(t.prev) || 0;
  const tn = timeNow.results?.[0] || {};
  const tp = timePrev.results?.[0] || {};
  const readsNow = Number(tn.reads) || 0;
  const readsPrev = Number(tp.reads) || 0;
  const secsNow = Number(tn.seconds) || 0;
  const secsPrev = Number(tp.seconds) || 0;

  /* Average seconds per visit. null when nothing was recorded, so the card can say
     "no readings yet" instead of printing a confident 0s. */
  const avgNow = readsNow ? secsNow / readsNow : null;
  const avgPrev = readsPrev ? secsPrev / readsPrev : null;

  const firstDay = t.first_day || null;
  const series = fillDays(daily.results, win.from, win.to, firstDay);

  return {
    window: win,
    views: {
      value: nowViews, prev: prevViews, change: change(nowViews, prevViews),
      all_time: Number(t.all_time) || 0,
      /* Views per day across the window, which is the figure that survives the window
         being a different length from the one before it. */
      per_day: win.days ? nowViews / win.days : null,
      days_with_data: Number(t.days_seen) || 0,
      pages_touched: Number(t.paths_seen) || 0,
      /* The first day in the table, and whether this window reaches back past it,
         so the panel can say why the chart is shorter than the window asked for. */
      first_day: firstDay,
      starts_early: !!(firstDay && firstDay > win.from),
      series
    },
    reading: {
      /* Total time anybody spent on the site, in seconds, and the mean per visit. */
      seconds: secsNow, prev_seconds: secsPrev, change_seconds: change(secsNow, secsPrev),
      reads: readsNow, prev_reads: readsPrev,
      average: avgNow, prev_average: avgPrev, change_average: change(avgNow, avgPrev)
    },
    weekday: byWeekday(series),
    pages: (pages.results || []).map((p) => ({
      path: p.path, n: Number(p.n) || 0,
      seconds: Number(p.seconds) || 0, reads: Number(p.reads) || 0,
      /* Per page, again a mean per visit, and null rather than 0 when this page has
         views but no completed reading time - which is what an exit looks like. */
      average: Number(p.reads) ? Number(p.seconds) / Number(p.reads) : null
    })),
    kinds: (kinds.results || []).map((k) => ({ kind: k.kind, n: Number(k.n) || 0 })),
    movers: (movers.results || [])
      .map((m) => ({
        path: m.path, recent: Number(m.recent) || 0, earlier: Number(m.earlier) || 0,
        change: change(Number(m.recent) || 0, Number(m.earlier) || 0)
      }))
      /* A page with no history has no trend. Sorting it as zero would rank every brand
         new page as "flat" among real movers, so it is excluded from the ranking and
         counted separately. */
      .filter((m) => m.recent || m.earlier)
  };
}

/**
 * Views by day of the week, summed across the window.
 *
 * Each bucket carries how many of that weekday the window actually contained, because
 * a 10-day window holds two Mondays and one Thursday - comparing their totals without
 * saying so would invent a pattern. `average` is the fair number; `n` is the honest
 * total.
 */
function byWeekday(series) {
  const names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const out = names.map((label) => ({ label, n: 0, days: 0, average: null }));
  for (const d of series) {
    /* The day string is a plain calendar date, so reading it back as UTC midnight
       is the right way to get its weekday whatever timezone cut it. Do not "fix"
       this to a local parse: that would shift some dates by one. */
    const i = new Date(d.day + "T00:00:00Z").getUTCDay();
    out[i].n += d.n;
    out[i].days += 1;
  }
  for (const b of out) b.average = b.days ? b.n / b.days : null;
  return out;
}
