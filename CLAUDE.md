# PlayTime: project notes for Claude Code

## About the owner
Beginner with almost no coding knowledge. Explain every step in plain language, give exact click-by-click or copy-paste instructions, and say what they should see when it works. Never assume they know Git or terminal commands.

## What this is
A website called **PlayTime** that shows when popular Roblox games are busiest and quietest (hourly heatmaps from public player counts). Goal: grow search traffic, then earn money from ads. Not affiliated with Roblox: keep the disclaimer in the footer and never use "Roblox" in the domain name. Many visitors may be kids, so the site must work fully without signing in, and must never collect personal data from anyone who has not signed in (COPPA). The one exception is the optional "Sign in with Roblox" described below; do not add any other account, sign-up or data collection. **One exception since 4 Dec 2026, the owner's call: Google Analytics (automatic outside the UK/EEA/Switzerland since 10 Dec 2026, opt-in inside)** - see "Google Analytics (opt-in only)" below before touching any of it.

## How it works
1. `cloud/collector_cloud.py` (uses `collector.py`) reads universe IDs from `games.txt`, calls Roblox public APIs, and appends rows to `games.csv` and `samples.csv` on the **`data` branch**. (Icons are not stored: `build_site.py` fetches them fresh from `thumbnails.roblox.com` at build time.)
2. `.github/workflows/collect.yml` runs it every ~30 minutes, 3 samples 10 minutes apart per run.
3. `cloud/build_cloud.py` turns the CSVs into `data.db`, then `build_site.py` writes the static site to `docs/` on **`main`**. While building, `roblox_api.py` also fetches the things that change on their own and are not worth storing: icons, descriptions, game passes and the creators' event calendars.
4. `.github/workflows/build.yml` runs **four times a day (04:30, 10:30, 16:30 and 22:30 UTC)**, by hand, and automatically on any push to `main` that changes `build_site.py`, `roblox_api.py`, `cloud/build_cloud.py`, `collector.py` or `games.txt`. It commits `docs/`. **It was once a night, and the thing that moved it was a game's own picture**: creators repaint an icon to advertise an update, often a countdown that is wrong within hours, and on 14 Nov 2026 34 of the 140 icons on the live site had changed within half a day of the build that fetched them - two more within the half hour after the next build. Six hours is the cap on how wrong a picture can be, and it cannot be zero while the site is built as files rather than fetched per visitor. The admin dashboard's "has not rebuilt" warning is tuned to the same number (8 hours, in `worker/index.js`) and must move with it. **Its last step stages the built pages onto whatever `main` is now rather than replaying anything, and that matters**: `main` moves while a build is running - a second commit right after the one that triggered it is enough - and a plain `git push` is then rejected as not-a-fast-forward, while a rebase cannot replay the commit either (the checkout is shallow and both sides touch `docs/`). The site is already built and checked by then, so anything that fails at that step throws a perfectly good site away with no sign on the site that anything happened. That is exactly how `NOINDEX = False` built cleanly on 14 Nov 2026 and never reached anybody. **Changing the workflow file does not trigger a build** (it is not in `paths`), so after editing it, start one by hand: GitHub -> Actions -> "build site" -> Run workflow. **If a change to `build_site.py` ever seems not to have reached the site, check Actions before touching the code** - the build failing is far likelier than the code being wrong.
5. **The worker starts steps 2 and 4, not GitHub's timer** (1 Dec 2026). GitHub treats a workflow `schedule` as best effort: `collect` was getting about 20 of its 48 runs a day through late November, and from 30 Nov 2026 - the day after a GitHub Actions incident - one or two a day, with the site build down to one. Every run that started succeeded; the clock had simply stopped. `worker/kick.js` runs from the worker's ten-minute cron and starts `collect` (every :00 and :30), `build` (04:30, 10:30, 16:30, 22:30) and `discover` (04:00, with `dry_run: "false"`, since a hand-started discover defaults to a dry run) through `workflow_dispatch`. It needs **`GH_DISPATCH_TOKEN`**, a fine-grained GitHub token for this repo only with **Actions: Read and write**, set as a Cloudflare secret; without it, it does nothing. **The `schedule`s in the workflow files are left in on purpose** as a backstop, so a lost or expired token falls back to the old behaviour rather than to nothing; a job started twice just queues behind itself in its `concurrency` group. **If a cron time in `.github/workflows` changes, `JOBS` in `kick.js` and `WORKFLOWS[].every` in `ops.js` change with it.** A fine-grained token expires (a year at most), and when it does collection quietly falls back to GitHub's timer - so **if the collector slows again, check the token's expiry first**.
6. Cloudflare Workers (project `playtimes`) auto-deploys from `main` within seconds of each push. Its deploy command must be plain `npx wrangler deploy`; settings now come from `wrangler.jsonc`.

## Finding new games (`discover.py`)
**TURNED BACK ON 1 Jan 2027** at the owner's request ("there is a lot of new
ones"): both starters below are live again. The same day `MAX_TOTAL` went from 400 to
450 and four games averaging 0 players were taken out of `games.txt` (owner's call):
30 Floors Up, ASMR Troll Tower, Escape Da Cave and GET OUT. Low-but-alive games were
deliberately kept - "is X dead?" is a search people make. The pause history below is
kept for the reasoning.

**PAUSED 1 Dec 2026, and both of its starters are off.** Google's November 2026
core update completed on 24 Nov and the site's search impressions fell from 5,012
a day to 13 on that same day (see "The November 2026 core update" below). Nothing
in this script caused that - but it was quadrupling the site while Google was
reassessing it: **304 pages on 14 Nov, 781 by 20 Nov, 1,185 by 1 Dec**, at ten
games and fifty pages a morning, bound for `MAX_TOTAL` 400 games and roughly
2,000 pages, and by then reaching games almost nobody searches for. Growing a
three-week-old site fourfold with pages that cannot earn traffic is the opposite
of what a core update rewards.

- **Turning it back on means uncommenting TWO things**, and switching off only one
  is why both are named here: the `schedule` in `.github/workflows/discover.yml`
  **and** the `discover.yml` entry in `JOBS` in `worker/kick.js`. The worker's
  cron is what actually starts these jobs; the workflow's own `schedule` is the
  backstop for a lost token, so turning off either alone looks done and carries on
  adding ten games a day.
- Nothing is deleted, and **a hand-run from the Actions tab still works** and still
  defaults to a dry run. The collector still reads all 310 games already in
  `games.txt`; only the finding of NEW ones is paused.
- The rest of this section describes how it works and still applies.

Roblox's front page turns over in weeks. A game can go from nothing to 50,000 players
in days, and nobody searching for its quiet hours would find us. `discover.py` reads
Roblox's own charts once a day and appends what is missing to `games.txt`, so the site
keeps up without anyone remembering to check.

- **The charts endpoint is `apis.roblox.com/explore-api/v1/get-sorts?sessionId=<uuid>`**,
  and like omni-search it returns nothing at all without a `sessionId`. Page one holds
  Top Trending, Up-and-Coming, Top Playing Now, Fun with Friends and Top Revisited;
  `nextSortsPageToken` leads to Top Earning, Top Rated and Most Popular. Two pages is
  about 540 unique games. Each game arrives with `universeId`, `playerCount`,
  `genreL1` **and `contentMaturity`**, so one call does most of the work. Every sort on
  the page is used rather than a chosen few, so a sort Roblox adds later is picked up
  with no change here.
- **Three gates, and silence always counts as no.** A game must be labelled `minimal`
  or `mild`, have at least `MIN_PLAYERS` (2,000, which is where the quietest games
  already on the site sit), and be answered for by the player-count API. The maturity
  label is then **read a second time** from the endpoint the rule is written against
  (`experience-guidelines/get-age-recommendation`, under
  `ageRecommendationDetails.summary.ageRecommendation.contentMaturity`) rather than
  trusted from the charts. The two agreed on all 15 games spot-checked on 15 Nov 2026,
  including Murder Mystery 2, Dead Rails and BlockSpin all coming back `moderate` as
  the notes above say they should - but a lookup that *fails* returns `None` and the
  game is skipped, because the one thing this script must never do is add a game it
  could not check. There are tests for every one of those gates.
- **`MAX_ADD` (10) paces it and `MAX_TOTAL` (400) bounds it.** There were about 180
  eligible games waiting the day this was written, and adding them at once would more
  than double the site in one build with every new page saying "too new to say". The
  ceiling exists because nothing else limits the total: both jobs scale with the game
  count (a cold build is ~40s per 51 games), so an unattended job that only ever adds
  needs a stop.
- **It only ever adds.** Removing a game deletes its page through `prune()` and kills
  every link to it, so that stays a human decision.
- **A new ID has no page for about a day and a half**, until the collector reaches
  `MIN_SAMPLES`. That is `index_ok()` working, not a fault, so do not go looking for a
  bug on the day you add one.
- `.github/workflows/discover.yml` runs it at **04:00 UTC**, half an hour before the
  04:30 build. **Its commit message ends with `[skip ci]` on purpose**: `games.txt` is
  in `build.yml`'s `paths`, but a game added at 04:00 has no samples yet, so that
  build would produce a byte-identical site. The 04:30 build picks the IDs up anyway.
- **A run started by hand defaults to a dry run** (the `dry_run` input is `true`), so
  pressing the button cannot change the site by accident; the daily schedule passes no
  inputs and so runs for real. `python discover.py --dry-run` does the same locally.
- **Game names are untrusted and are treated as such.** They are written by Roblox
  creators, and the workflow puts them in a commit message, so `safe_name()` reduces a
  name to letters, digits and simple punctuation before it is written to
  `GITHUB_OUTPUT` - a newline there would let a name pose as another workflow output -
  and the workflow passes it through an environment variable in double quotes instead
  of letting the template paste it into the script.
- The push can be rejected if `main` moved, so the step retries with
  `git pull --rebase` (and the checkout uses `fetch-depth: 0`, since a shallow one
  cannot rebase). Unlike `build.yml`, a failure here costs nothing - no stale site,
  and tomorrow's run finds the same games - which is why it does not need that job's
  more careful dance.

## Admin dashboard (owner only)
- `worker/index.js` is a Cloudflare Worker deployed alongside the static site. It serves `/admin` (behind an admin code) and `POST /api/hit` (counts page views). Everything else is still plain files from `docs/`.
- Secrets live in Cloudflare, never in the repo: `ADMIN_CODE` and `SESSION_SECRET` (set with `npx wrangler secret put NAME`).
- Analytics are stored in the D1 database `playtime-admin` (`worker/schema.sql`). Page views only: path + date, no cookies, no IPs. Login attempts store a salted one-way hash for rate limiting and are deleted after 24h.
- **A browser driven by a test script is not counted** (22 Nov 2026). `HIT` in
  `build_site.py` wraps both the view and the reading-time beacon in
  `if(!navigator.webdriver)`. Until then the dashboard was mostly measuring **us**:
  on 22 Nov the site recorded 156 views across **114 different pages** in one day,
  which is a sweep rather than a person, and the header and updates work before it
  looks the same (105, 104 and 84 distinct pages on the 19th, 20th and 21st).
  Hundreds of one-second loads had pulled the homepage's average reading time down
  to 19 seconds while the pages real people had actually read sat at 35-70
  (`/privacy` 69s, `/install` 56s, `/game/steal-an-egg` 40s) - and `/growing`
  showed **2.0 seconds across 22 reads**, which no human does.
  - `navigator.webdriver` is the browser's own flag, set by Puppeteer, Selenium and
    Playwright and false in an ordinary browser. It is read and thrown away, so
    nothing further is collected about anybody, the Privacy Policy's promise still
    holds and `POLICY_DATE` does not move.
  - **It is not proof against a robot that wants to hide** - the flag can be
    switched off, and a crawler that runs no JavaScript was never counted in the
    first place. It is aimed at our own testing, which is what the numbers were
    actually full of.
  - **Proven in a real browser, not by reading the source**, the rule the backslash
    and backtick traps elsewhere in these notes teach. The test serves the built
    preview, answers `/api/hit` and `/api/time` itself, and loads one page twice:
    driven, where nothing arrives, and with the flag overridden to false, where
    both beacons arrive. `robotest.js`, in the scratchpad rather than the repo.
  - **Everything collected before this date is still polluted, and none of it has
    been cleaned.** An "all time" figure on the dashboard is therefore mostly us;
    only 22 Nov 2026 onwards means anything.
  - **And most of what came AFTER is crawlers, not people** (measured 1 Dec 2026,
    when the owner asked whether the page views were real). On 1 Dec the site
    recorded **642 views across 487 different pages, 415 of them seen exactly
    once** - which is a sweep of the sitemap, not anyone browsing - while only
    **100 reading-time beacons** arrived, so 542 views never stayed long enough to
    close a page. Google sent **zero clicks** that whole week, so almost none of it
    came from search. The spike (420 views on 30 Nov, 642 on 1 Dec, against ~110 a
    day before) lines up with requesting the AdSense review, which crawls the site.
    - **`navigator.webdriver` only catches OUR testing**, as the note above
      already says. Googlebot and Google's AdSense crawler both run JavaScript and
      do not set that flag, so they are counted as views.
    - **Honest reading of the numbers: a few dozen real people a day, not
      hundreds.** The reading beacons are the closest thing to a person, and even
      those averaged 11.7 seconds on 1 Dec - a glance, not the 35-70 seconds real
      readers showed before.
    - **Built the same day: `worker/notpeople.js`.** See below.
  - **And then ALL OF IT was deleted, on 2 Dec 2026**, at the owner's instruction
    ("delete all of the bots"), once the filter above was live and proven.
    - **1,249 view rows (1,750 views) and 331 reading rows (561 reads) went** -
      everything from 23 Nov to 2 Dec, the whole of both tables.
    - **"All the bots" and "all of it" were the same set, and that is the point.**
      No User-Agent was ever stored, so there is nothing in the database to tell a
      bot row from a human row after the fact; separating them would have meant
      guessing, and a guess presented as data is worse than an empty table. Every
      single day also carried the sweep ratio - **1.2 to 2.2 views per distinct
      page**, where a person reads two or three pages and a crawler reads one each
      of hundreds - and Google sent **zero clicks** from 25 to 29 Nov, so none of
      it could have come from search.
    - **Backed up first** to `.backup/views_20261202T045033Z.json` and
      `dwell_20261202T045033Z.json` (gitignored), the same way the 23 Nov
      clear-out was, so it can come back.
    - **Nothing else was touched**: `todos` (9 rows) and `users` (6 rows) are
      intact, and so are saved games and the push tables.
    - **The empty state was PROVEN, not assumed**, because completely empty is a
      state these tables had never been in since launch and the owner would have
      found out by opening the page. 30 checks ran the real SQL from
      `analytics.js` against an empty SQLite built from the project's own schema
      files, at 7, 30 and 90 days: the chart series comes back a **full run of
      zeroes rather than a short array**, `change()` is `null` rather than 0 or
      Infinity, the weekday breakdown still has seven entries, and no `NaN` or
      `Infinity` appears anywhere in the payload.
    - **So figures from 2 Dec 2026 onwards are people**, and there is no longer
      any period on the dashboard that needs a caveat. The previous note's rule -
      date an exclusion from when the change went LIVE, not when it was written -
      is why the cutoff is the deploy and not the commit.

- **Robots are not counted, and the User-Agent is read and thrown away**
  (`worker/notpeople.js`, 1 Dec 2026). `navigator.webdriver` catches a *driven*
  browser; Googlebot and Google's AdSense crawler run JavaScript and set no such
  flag, so they ran the beacon like anybody else and the dashboard was measuring
  crawlers (the measurement is in the bullet above). `isRobot()` gates both
  `/api/hit` and `/api/time` in `index.js`.
  - **Nothing about the User-Agent is stored**, nothing is derived from it, and no
    row gains a column - the same shape as the `webdriver` check. The Privacy
    Policy's promise is about what the site **records**, which is unchanged to the
    letter, so `POLICY_DATE` did **not** move. **Do not grow this** into anything
    that keeps the string, counts browsers or splits mobile from desktop: those
    were asked for and refused on 22 Nov 2026, and this file's "what the dashboard
    must never claim to measure" list still stands.
  - **A real person wrongly binned is the worse error**, because the whole point is
    to find out how many real people there are. So the pattern is names and
    unambiguous words, and three decisions in it are load-bearing:
    - **`google` alone is deliberately NOT in it.** The Google app on iOS sends
      `GSA/` in its User-Agent and is a real child reading the site, so a bare
      `google` would throw away genuine visitors. Google's crawlers are named one
      by one instead - including **`mediapartners`**, the AdSense crawler, which
      carries no "bot" and is very likely what the 30 Nov - 1 Dec spike was.
    - **`whatsapp` is not in it either.** The link-preview fetcher is a robot but
      an in-app browser can carry the same word and that is a person, and the
      fetcher runs no JavaScript so it never reaches the beacon anyway.
    - **`bot`, `crawl` and `spider` ARE in it** as plain words, because no
      mainstream browser has ever carried one.
  - **It is not proof against a robot that wants to hide.** A crawler can send any
    User-Agent, and one that runs no JavaScript was never counted. It is aimed at
    the honest ones, which is what the numbers were full of.
  - **45 checks**, in the scratchpad: 17 real browsers kept - including the Google
    app on iOS and Android and the Facebook, Instagram, WhatsApp and Roblox in-app
    browsers - and 28 robots binned. Worth re-running after adding any pattern,
    because that list is where a false positive would appear.
  - **The reply is the same 204 either way**, so nothing outside can tell a view
    was ignored.
  - **It COUNTS what it threw away**, in `robots` (`worker/schema_robots.sql`): a
    day and a number, nothing else. Without it a view count falling from 642 to a
    few dozen reads as the counter breaking rather than as the filter working.
    `readRobots()` lives in `analytics.js` so it uses the **same window** as the
    figures printed beside it, and answers `available:false` rather than throwing
    if that schema file was never run. Shown as a line under the Traffic chart.
- `build_site.py` writes `worker/stats.js` on every `docs` build; the dashboard reads it. Preview builds skip it.
- **Clock times are Mountain time; DAY totals are still UTC and still say so**
  (1 Dec 2026, owner's request). Only the clock moved, and the split is deliberate:
  `views` and `dwell` store a **day**, which is what the two beacons write, so
  shifting that boundary would move views between days and **cannot be done at all
  for the days already recorded** - the time of day was never kept. A real moment
  can be re-expressed in another zone; a day cannot. The Recent runs card says this
  once, so the two kinds of time are not read as a contradiction.
  - Worked out with the browser's own timezone database (`America/Denver`) rather
    than by subtracting seven hours, so it stays right when the clocks change, and
    the column heading prints whatever the browser reports - **MST** half the year,
    **MDT** the other half - rather than naming a zone we assumed. `ZLBL` and the
    numbers come from the same attempt, so if a browser will not do timezones at
    all both fall back to UTC and the heading says UTC.
  - **Writing this broke the worker in the way this file keeps warning about**: two
    table names quoted in backticks **inside a comment** ended the template literal.
    The parse check caught it, which is exactly why that check exists - and it is
    the second time the warning itself has caused the fault.
- **The charts are drawn the way the site draws its own** (23 Nov 2026, owner's
  request: "make them the same as the ones on the live site, with the dots and
  everything"). `lineChart` now puts a dot on every reading like `dayGraph`, takes
  its colour from `var(--acc)` and `var(--alt)` rather than hand-mixed
  `hsl(275)`/`hsl(190)`, and draws the crosshair at the site's size. This widens
  the rule below: the colours still travel, and now the graph language does too.
  The layout around them is still the dashboard's own.
  - **The dots shrink and then stop.** The site plots 24 points across this width;
    this chart can be asked for 90 days, where dots 8px apart stop being dots and
    become a bar. Radius 4 above 20px of spacing, 3 above 11px, none below.
  - **It also fixed a real bug.** The wash under the line was drawn in one sweep
    across every point, nulls included, so a day we recorded nothing for still had
    solid colour under it - the line broke there and the fill did not, which undid
    the only thing the broken line is for. It is built run by run now.
  - **Checking it does not need `wrangler dev` or the real database.** The
    scratchpad harness imports `dashboardBody()`, pulls the inline script out,
    evaluates it in a page carrying `theme.js`'s own palette, and screenshots
    `lineChart` in both themes with a deliberate gap in the data.
- **It looks like the public site, and the colours are not copied by hand.** `build_site.py` also writes `worker/theme.js` on every `docs` build, holding the `LIGHT` and `DARK` palettes as strings, and `worker/index.js` imports them into its `:root` rules. So a colour changed in `build_site.py` reaches the dashboard on the next build and the two cannot drift apart. **Only the colours travel**: the layout is the dashboard's own, because the site is for a visitor reading about one game and the dashboard is for one person reading numbers. The theme button saves to the same `pt_theme` key the site uses, so a choice made on either carries to the other. Preview builds skip `theme.js` as well, and the build workflow commits it alongside `stats.js`.
- **Four tabs, not one long page** (`Overview`, `Visitors`, `Games & data`, `Launch checklist`). Which one is open is kept in `pt_admin_tab`. The panels are four `<div>`s filled by `render()`, and only the visible one is not `hidden`, so everything is built once from a single `/admin/data` call.
- **The Overview opens with "Needs doing"**, built from real conditions only: an overdue build, a stalled collector, IDs Roblox did not return, `NOINDEX` still on, `MIN_SAMPLES` below 200, no domain, no page views yet. When the list is empty it says so rather than showing nothing. **Do not pad it with advice that is always true**: the point is that anything on it is something to go and do.
- **Numbers are drawn, not listed.** `lineChart`/`chartCursor` are the page-views line and its drag-to-read crosshair, built the same way as the site's `dayGraph` and `graphCursor` (a wash under the line, and a gap in the days breaks the line rather than being drawn as a zero we never recorded). `spark` is the tiny line inside a tile, `ring` the progress circle, `colBars` the days of the week, and `barRows` the sideways bars for pages and games. `lineChart` takes an `id` because its wash gradient needs a unique name on the page.
- **The Launch checklist shows only what is left.** Ticked items fold into a `<details class="donelist">` below the open ones, counted in its summary ("8 finished items"). They are **folded, not deleted** - the rows stay in `todos` in D1, because "did I ever do Search Console?" is a real question months later. Ticking a box moves that row between the two lists *after* the save lands (`settleTodo`), never before: a row that jumped before the server agreed would have to jump back on a failure and would read as the page glitching. `paintRings()` then redraws **both** progress rings, the Launch tab's and the Overview card's, which until Nov 2026 sat at their load-time number while the list beside them moved.
- **No CSS escape may be written anywhere in `worker/index.js`,** not even inside a comment. The dashboard lives in a backtick template literal, and a backslash followed by a digit (`content:'\25B8'`) is read as an octal escape, which is a **syntax error in a module and takes the whole worker down**. Writing that very warning out with an example is what caused it once. Describe such escapes in words, never in symbols - and the summary marker is therefore the browser's own triangle.
- **Five tabs, and the fifth is People** (18 Nov 2026). Sign-ins, saved games and
  notifications had been live for days with nothing anywhere to say whether any of
  them worked - the rows were in the same D1 database the dashboard was already
  reading. It shows how many have signed in and come back, how many games are saved
  and followed, which switches people choose, and **what the push service last
  answered for each device**, which until then was only readable by typing a
  `wrangler d1 execute` at a terminal. The overview raises a warning when any device
  is failing, because a notification that silently does not arrive is the one fault
  this site cannot otherwise notice.
  - **Counts and game names only: no display names, no Roblox IDs, no endpoints, no
    keys.** Knowing whether the feature works does not need to know who, and a
    dashboard is a screen that gets photographed and shared. `devList` selects five
    columns and none of them identify a person.
  - **Every people query goes through `soft()`**, which returns a fallback on any
    error. `users`, `favourites` and the three push tables are each created by their
    own schema file, so one that was never run must leave a quiet tile rather than
    take the whole dashboard down.
  - **`push_sent` is cleared to two days by `runPushCron`**, so the sends figure is
    a recent count and never a running total. The panel says so; do not reword it
    into "sent all time".
- **The launch framing is retired** (18 Nov 2026). The checklist is 8 of 9 done -
  only AdSense is left - so the tab is "Checklist" now and the all-clear line talks
  about the site running rather than being launch-ready. The three settled
  conditions (no domain, `NOINDEX` on, `MIN_SAMPLES` under 200) are **kept in the
  code** even though they can no longer fire: they are regression alarms now, not
  to-do items, and they cost nothing while silent.
- **Where visitors came from is deliberately NOT recorded.** It was asked for and
  turned down on 18 Nov 2026 for one reason: the Privacy Policy says we record "the
  page address, the date, and that number of seconds, and nothing else". That is a
  clean promise on a site read by nine-year-olds, and a referrer column would make
  it false - so it would mean rewriting the policy and moving `POLICY_DATE` to buy
  something Search Console already gives for nothing. What the dashboard shows
  instead comes out of the `views` table it already had: **what kind of page** people
  open (the Nov 2026 split gave every game four more pages and nothing said whether
  anyone read them) and **which games are climbing**, this week against last.
- The "Every game" table sorts and filters in the browser (`wireTable`), since all 100 rows are already on the page. Sorting falls back to the name so rows do not jump about between clicks, and a game with no trend yet sorts to the bottom instead of counting as zero.
- `worker/index.js` holds the dashboard inside backtick template literals, so **a backtick anywhere in the dashboard's own CSS or JavaScript ends the string early** - including in a comment. Keep its inline script on single quotes and concatenation, the way it is written now.
- Deploy with `npx wrangler deploy` (no `--assets` flag: `wrangler.jsonc` sets it, and passing both is an error).
- Never commit `.dev.vars` or `.wrangler/`.

### The admin data layer (stage 1 of the dashboard rebuild, 22 Nov 2026)
The dashboard is being rebuilt into a real analytics tool, and **accuracy was built
before any of the visuals**, deliberately: a beautiful panel full of numbers nobody
can trust is worse than the plain one it replaces.

- **`worker/analytics.js` is the only place a visitor number is worked out.** A KPI
  card and the chart under it must not each compute "views this month" their own way -
  the first time a boundary moves they disagree and the reader cannot tell which is
  wrong. `windowFor(from, to)` picks the window **and the equal-length window before
  it** (a 7-day window against a 30-day one would report a collapse every time), and
  `change()` is the only percentage on the page.
  - **`change()` returns `null`, never `Infinity` and never a misleading `0`.** Going
    from no views to some views is not "up 100%". Not hypothetical on a site this
    young: `/game/fish-it` had 37 views one week against **0** the week before. The
    card prints nothing rather than a number that cannot mean anything.
  - **Every day boundary is midnight in Colorado** (1 Dec 2026, owner's request:
    "i want the data to be in colorado mountain standard time not utc"). It was UTC
    until then, and the reasoning was sound as far as it went - UTC was what the two
    beacons wrote, so the dashboard had to read what was there. The trouble is where
    everybody is: Colorado is seven hours behind UTC in winter and six in summer, so
    every page view after 5pm local was filed under tomorrow. On a site read by
    American schoolchildren after school that is the busiest part of the day, so the
    Monday column was carrying Sunday evening and "views today" at breakfast meant
    yesterday afternoon. Measured at the time rather than argued about: one probe
    asked both questions at the same instant and got **2026-12-01 in the zone against
    2026-12-02 in UTC**.
    - **`analytics.js` owns the boundary** - `ZONE`, `ZONE_FROM`, `dayIn()` and
      `shiftDay()` - and both beacons in `index.js`, the KPI tiles, the window and
      every chart call the one helper. That is the same rule as "only one place works
      a visitor number out", applied to the calendar: a tile and the chart under it
      must not cut the day at different instants.
    - **`America/Denver`, never minus seven hours.** A fixed offset is right for half
      the year and silently an hour out for the other half, and the day that matters
      most is the one the clocks change on. There is a test for the summer offset.
    - **`shiftDay()` counts DAYS, not 24-hour blocks**, because a day is not always
      24 hours long. Stepping back thirty blocks across the March or November change
      lands on the same date twice and loses one off the far end of the window. The
      same trap caught `ops.js`, whose day strip was built out of
      `floor(ts / 86400)`.
    - **The days already recorded could NOT be re-cut, and were not.** `views` and
      `dwell` keep a date and no clock, which is the Privacy Policy's promise and not
      an oversight, so there is nothing to recut them from. Rows before `ZONE_FROM`
      are UTC days; `zoneNote()` says so for as long as a window still reaches back
      that far and then stops drawing itself, the same shape the old test-traffic
      warning had. **Eight days of history was the whole cost of moving it on
      1 December**; in a year it would have been a year, which is the argument for
      never putting this off again.
    - **`ops.js` re-cut its whole history and needs no caveat**, because `ops_runs`
      carries a real timestamp. Page views are the only thing that cannot.
    - **The Google charts get no timezone label at all.** Search Console's day
      boundaries are Google's, and the help pages do not say which zone they are cut
      in - so the panel says the days are cut by Google rather than naming a zone we
      have not established. Do not "finish" this by writing Pacific on it without
      evidence. `gsc.js` asks for a window in the owner's calendar, which is only
      which dates we request.
    - **Proven inside workerd, not just in Node.** `dayIn()` falls back to UTC if the
      runtime has no timezone database, so a Worker without one would have made the
      whole change a silent no-op that passed every test on a machine with full ICU.
      A throwaway probe worker on its own port answered correctly for both seasons
      before any of this shipped.
    - `export.js` is deliberately untouched: its timestamp column is named
      `last_reading_utc` and really is UTC, and the `date` column in the by-day CSV
      is now the owner's own date, which is the natural reading for the person
      downloading it.
  - A window with no rows comes back as a **run of zeroes, not a short array**, or a
    chart quietly redraws 30 days as 3 and reads as a cliff.
  - 22 checks cover the window and comparison maths, and the SQL was cross-checked
    against the live database computed a second way - 1219/323/2115 both ways.
- **The test traffic was DELETED from the database on 23 Nov 2026**, at the owner's
  instruction, and `CLEAN_FROM` went with it. Until then the first weeks of `views` and
  `dwell` were mostly our own automated test browsers - 20 Nov logged 224 views across
  104 pages, 22 Nov 156 across 114, which is a sweep and not a person - and the
  dashboard flagged any window reaching into them.
  - **645 view rows and 470 reading rows went**, everything up to and including
    22 November: 1,919 of 2,121 views. What was left was 46 genuine views from
    23 Nov - and that too has since gone; see the second clear-out below.
    A copy was written to `.backup/` (gitignored) first, so it can come back.
  - **The old boundary was a day too early**, which is worth knowing if this ever has
    to be done again. The commit that made the beacons skip automated browsers was
    authored 22 Nov 22:01 local - 23 Nov 05:01 UTC - and only reached visitors when
    that build finished at 05:11. So 22 November was still contaminated while being
    presented as clean. **Date an exclusion from when the BUILD went live, not from
    when the commit was written.**
  - Today's rows were checked before choosing the cutoff rather than assumed: the
    paths our own tests hit that morning (`/game/doors`, `/privacy`) do not appear in
    23 November at all, so the filter was working and that day is genuinely clean.
  - Gone with it: the warning banner, the suppression of growth claims and of the
    rising/falling lists, and the `includes_our_test_traffic` column in the CSV. The
    tests that asserted those were updated rather than deleted.
- **`worker/ops.js` answers "is the back end working", which nothing could before.**
  Collecting, building and discovering happen in GitHub Actions, which this worker
  cannot see, so a stall could only be *inferred* from how old the data looked - a
  symptom, and silent about whether a run failed or simply never started.
  - The repo is **public**, so GitHub's REST API answers **with no token**, and
    `status=failure` with `per_page=1` gives an all-time failure count in one call.
  - **It is a D1 table, not a fetch per page load**, for three reasons each sufficient
    alone: GitHub serves only the last 100 runs of a workflow and `collect` runs 48
    times a day, so longer history exists only if we keep it; unauthenticated GitHub
    allows 60 requests an hour **per IP** and a Worker's egress IPs are shared with
    every other Cloudflare customer, so that budget is not ours to spend on page
    loads; and the Cache API is per data centre, so a copy warmed by the cron is not
    the copy a dashboard in another city reads.
  - **`ok` is 1, 0 or NULL - three states, not two.** A run with no answer yet must
    never be drawn as a failure.
  - **Durations are the median, not the mean**, so one run waiting on a Roblox timeout
    cannot speak for a normal one. First real reading: collecting takes a remarkably
    steady **20m 46s of its 30-minute window**, building 5m 57s, discovering 31s.
  - `overdue` allows the workflow's own interval **plus ten minutes**, because the
    cron that records it runs every ten - a warning nobody can act on is worse than
    none.
  - The window count and GitHub's all-time count are reported **separately** and must
    stay so: the last 100 build runs hold 2 failures while all 151 hold 5, and
    blending those would be a made-up number.
  - `WORKFLOWS[].every` is the schedule from `.github/workflows`. **If a cron there
    changes, this number has to change with it**, or "overdue" is measured against a
    schedule that no longer exists. `staging` is deliberately absent: it deploys the
    test copy and must never put a status light on this page.
- **`POST /admin/sync` is the "refresh system status" button**, admin-only and
  POST-only with the same cross-site check `setTodo` uses, because one press spends
  six calls from that shared GitHub budget.
- **Two indexes were missing and the slowest query had nothing behind it.** `views`
  and `dwell` are both `PRIMARY KEY (day, path)`, which serves `WHERE day >= ?` and
  **cannot serve a lookup by path at all** - so reading time per page, a correlated
  subquery, scanned the whole of `dwell` once per page listed. `idx_dwell_path` and
  `idx_views_path` are `(path, day)`, that order because it serves both an exact path
  with a date range and a `LIKE '/game/%'` prefix.
- **Verifying the admin side needs a throwaway `.dev.vars`, never the real code.**
  `npx wrangler dev --remote` with an `ADMIN_CODE` and `SESSION_SECRET` generated on
  the spot reaches the **real** D1, so the queries are tested against real data while
  the production secrets stay untouched and no code enters a chat transcript. Delete
  the file afterwards. Two gotchas: **send no `Origin` header** when posting the login
  from curl, or the cross-site check answers 403; and killing it needs **the whole
  process tree from the top `bash.exe` down**, because `workerd` respawns if you kill
  only it - seen twice here, exactly as the note further down warns.

### The dashboard itself (stages 2-7, 22 Nov 2026)
Seven tabs - Overview, Traffic, Games, System, Search, People, Checklist - in
**`worker/admin_ui.js`**, which replaced 905 lines of dashboard inside `index.js` with
an eight-line call so the router is a router again. The login page still uses
`index.js`'s own `SHELL` and `bar()`, so nothing in the rebuild can break the way in.

- **The two rules that take the whole worker down still apply, and now apply here.**
  No backtick anywhere in the content (the file is template literals; one ends the
  string early) and no CSS escape, meaning a backslash followed by a digit, which
  reads as an octal escape and is a syntax error in a module. The inline script is
  single quotes and concatenation throughout and must stay that way. **Checking this
  does not need a browser**: importing `dashboardBody()` in Node, pulling the
  `<script>` blocks out and running `new Function()` on each catches it in a second,
  and that check is worth re-running after any edit here.
- **Every KPI card carries four things**: what it is, the number, how it compares with
  the equal-length period before, and a tooltip saying exactly how it was worked out.
  The tooltip is a floating box rather than a `title` attribute, because a `title`
  never appears on a touch screen.
- **No comparison is drawn when there is nothing to compare against.** `change()`
  returns null and the card says "no comparison" rather than 0% or an arrow - see the
  data-layer notes above.
- **There is no 24-hour option in the date filter and there must not be**, because
  page views are stored against a day. Offering one would mean inventing an hour.
- The game table sorts and filters in the browser, since all 200-odd rows are already
  there. **A game with no trend yet sorts to the BOTTOM**, not as zero, which would
  rank it among the genuinely flat ones as though we knew it was flat.
- Clicking a game opens a **panel, not a page**, so the sort and the search survive it.
- **The games table has a scroll control ABOVE it as well as below**, because the
  table is 200 rows deep and the real scrollbar at the bottom is a screen and a half
  from the column headings you are trying to line something up with.
  - **It is drawn, not a second native scrollbar, and that is not decoration.** Chrome
    here uses overlay scrollbars: measured, both the strip and the table report
    `offsetHeight === clientHeight`, a zero gutter, so a native bar is invisible until
    you are already scrolling. A control nobody can see is worse than none - it is
    there, it works, and it cannot be found. The drawn one is always visible and
    behaves the same whatever the operating system does with scrollbars.
  - It reads and writes the table's own `scrollLeft`, so there is no second scrollable
    box to keep in step and the two cannot disagree. Grabbing the thumb keeps it under
    the finger; pressing the bare track jumps. It hides itself when the table already
    fits.
- **`missing_ids` is NOT a list of dead games, and treating it as one cried wolf
  every morning** (23 Nov 2026). It is every ID in `games.txt` with no collector row
  at build time, which conflates two unrelated things: a game Roblox really will not
  answer for, and a game `discover.py` added at 04:00 that the collector has not
  reached yet.
  - **Proved, not guessed.** The 05:41 build listed ten unanswerable IDs; the 11:28
    build listed **none**, because all ten had been collected in between. They were
    the ten `discover.py` added that morning. The notes under "Finding new games"
    already say a new ID has no page for about a day and a half - this is the same
    fact arriving as a false alarm on the dashboard.
  - **`trackMissing()` in `index.js` remembers when an ID was first seen missing** and
    calls nothing dead until it has stayed missing for `MISSING_GRACE` (24 hours). A
    real deletion is reported a day late, which costs nothing; a new game is never
    reported at all. The map lives in `admin_meta.missing_since` and is **rebuilt
    rather than merged**, so an ID that comes back is forgotten and cannot carry a
    stale timestamp if it ever goes missing again.
  - The payload carries `missing.confirmed` and `missing.waiting` separately. The
    Games tab shows the waiting ones as a **calm note that says it resolves itself**,
    never a warning, and the Hide button sends only the confirmed ones - hiding a
    game that was added this morning would bury it before anyone knew whether it was
    really gone.
  - A browser check caught a **ReferenceError in the new code that only fired when
    every dead ID was hidden**, because the condition short-circuits before reaching
    it otherwise. The tab rendered its "something went wrong" fallback and no error
    reached the console. Reading the code did not catch it; three failing assertions
    did.
- **Dead game IDs are HIDDEN, never removed** (23 Nov 2026, owner's call: "can you
  just hide them in case they go public again"). Ten IDs in `games.txt` come back
  empty because the game was deleted or made private, and the dashboard was nagging
  about them.
  - **Leaving them in the file is the right answer, not the lazy one.** A private
    game can be made public again, and because the collector keeps asking, such a
    game starts recording again **by itself** with nobody doing anything. The cost is
    one lookup a run. Taking the IDs out would mean noticing by hand that a game had
    returned, and adding it back.
  - **Hiding is per ID, and that is the whole design.** A switch that silenced the
    warning outright would never tell you about a game that dies *next* month.
    `admin_meta.hidden_ids` holds the acknowledged ones, `insights.js` filters
    `missing_ids` against it, and a new dead ID still raises a warning.
  - `POST /admin/hide-ids` is admin-only with the same cross-site check the other
    writes use, and digits-only on the way in. **Nothing anywhere edits `games.txt`** -
    that stays a human decision, as the discover.py notes already require.
  - The hidden ones stay listed in a fold on the Games tab with a button to bring
    them back, because "which ones did I hide?" is a real question months later - the
    same reasoning the checklist's finished items follow.
- **The dashboard is capped at 1560px, not SHELL's 1100px.** Measured at 1100, 1500,
  2000 and 2600px, the reading column stayed **838px at every one**, so the games table
  (1057px) could never fit and a 2560px monitor showed two thirds empty. The rule lives
  in the dashboard's own stylesheet, which `dashboardBody()` alone emits, so the
  **sign-in page keeps its 1100** and is unaffected.

#### The collector does NOT run every 30 minutes, and finding that out was the point
`collect.yml` asks for `*/30`. Measured against GitHub's own run history on
22 Nov 2026, the real gap between runs is about **62-76 minutes**: a run takes some
21 minutes, the `concurrency` group stops two overlapping, and GitHub throttles
scheduled jobs on a free account. So the site gathers roughly **19-23 collection runs
a day rather than 48**, which is why a game accumulates about 68 readings a day and
not 144.

- **This is why `overdue` is measured, not assumed.** Written against the cron string
  it was permanently true, and an alarm that is always on is never read. `readOps()`
  now takes the **median gap between real runs** and calls a job late only past twice
  that. Both numbers are shown on the System tab ("Asks to run every 30 min / Actually
  runs every 62 min"), because the difference between them is itself the useful fact.
- **If a cron in `.github/workflows` changes, `WORKFLOWS[].every` must change with
  it** - it is the floor under the learned cadence.
- A "next expected" time that has already passed is printed as **"any time now"**
  rather than naming an hour that has gone, which reads as a fault when it is not.

#### The activity feed, and the one thing missing from it
`worker/feed.js`: collection and build runs, sign-ins, saved games and notifications
sent, newest first.

- **Page views are not in it and cannot be.** `views` holds a day and a path and no
  clock. A timestamp per visit is a step towards being able to follow one person
  around a site read by nine-year-olds, so the panel says that outright rather than
  leaving a gap that looks like a bug.
- **Nobody is named.** "Somebody signed in" is the whole of a sign-in event. Game
  names and slugs appear; display names and Roblox IDs never do.
- **UNITS ARE THE TRAP HERE.** Everything the site writes uses `Date.now()`, which is
  **milliseconds**: `users.created`, `users.seen`, `favourites.added` and
  `push_sent.at`. Only `ops_runs.started` is seconds, because GitHub reports seconds.
  Mixing them **does not throw** - a millisecond value compared against a second value
  is simply always greater - so the filter passes every row and the feed sorts into
  the year 58,000. Checked against the live database rather than assumed, which is
  what caught `push_sent.at`.

#### Search Console is CONNECTED (23 Nov 2026) and it changed what we know
`GSC_CLIENT_EMAIL` and `GSC_PRIVATE_KEY` are set in Cloudflare, a Google Cloud service
account named `playtime-admin` is a full user on the property
`sc-domain:playtimestats.com`, and the worker's own cron fetched 23KB of real figures
within ten minutes. Secrets apply immediately; no deploy was needed. **The account's
full address is not written here on purpose**: this repo is public, and while a
client_email is not a credential it names the Google Cloud project. Read it back from
Cloudflare, or from Search Console under Settings then Users and permissions.

**First 29 days: 97 clicks from 11,405 impressions, CTR 0.85%, average position 6.9.**

- **Nine of the top ten searches reaching this site are about game UPDATES**, not busy
  hours: "all adopt me updates in order", "dandys world updates in order", "practical
  basketball patch notes", "build a boat for treasure update log". The single biggest
  page is **`/updates/dandy-s-world` with 3,356 impressions**, more than six times the
  homepage. `/updates/practical-basketball` sits at position 2.
  - **So do NOT thin out the updates pages.** It was suggested on 22 Nov that the
    low-word-count sub-pages might be dropped from the sitemap to concentrate Google's
    attention; this is the measurement that says the opposite. They are the pages
    winning. The site's own framing ("when is it busiest") is not what brings people.
- **The audience is NOT overwhelmingly on phones, and the ads note says it is.**
  Google reports **desktop 45 clicks / 4,650 impressions, mobile 44 / 6,011, tablet
  8 / 744** - essentially an even split on clicks, with mobile shown more and clicking
  less. The reasoning under **Ads** above still holds (a phone-only visitor seeing no
  advertising at all was most of the income switched off), but the phrase
  "overwhelmingly on phones" is now known to be wrong and should not be used to
  justify anything further without re-reading these numbers.
- **One stale address is still earning**: `http://www.playtimestats.com/game/jailbreak`
  has 2 clicks from 47 impressions. Harmless - it 301s - but it shows Google still
  holds pre-redirect `www` addresses, the same way it held the `.html` ones.

Setting it up, and what to do if it ever breaks:
- **The property is discovered, not configured.** Search Console names a domain
  property `sc-domain:example.com` and a URL-prefix one `https://example.com/`, and
  asking about the wrong one fails **identically** to having no access at all.
  `syncGsc()` asks Google which properties the account can see first: none means the
  service account was never added as a user and the error says exactly that; one means
  use it; several means name the right one with `GSC_SITE`.
- **There is a standalone test in the scratchpad that separates our half from
  Google's** in four steps - sign the assertion, swap it for a token, list the
  properties, run a real query - reading the key from the JSON file and never printing
  it. Step 2 failing is our half (API not enabled, or a mangled key); step 3 returning
  nothing is the Search Console half (the account was never added as a user). Worth
  rebuilding if sign-in to Google ever misbehaves, for the same reason the Roblox
  `invalid_grant` test is worth keeping.
- **`npx` fails in the owner's PowerShell terminal**: "running scripts is disabled on
  this system", a `PSSecurityException` on `npx.ps1`. Every `npx` command fails there,
  not just one. **`npx.cmd` works** and needs no system change; `Set-ExecutionPolicy
  -Scope CurrentUser RemoteSigned` is the permanent fix if ever wanted. Git Bash is
  unaffected, which is why the same commands work from there.
- **The private key was piped, never pasted** - `node -e "...private_key" | npx
  wrangler secret put GSC_PRIVATE_KEY` - so it reached Cloudflare without passing
  through a clipboard, a terminal history or a chat transcript. Same rule the VAPID
  pair and the Roblox client secret follow. The downloaded JSON file is a working key
  and should be deleted once the secrets are set.
- **Google finalises figures two to three days late**, so the window ends three days
  ago and `dataState: "final"` is deliberate. Asking for yesterday returns partial
  numbers that then change, which would read as a collapse and recovery every day.
- **The clicks chart gap-fills with zero and says how many days had any.** Google
  returns only days with activity - 10 rows for a 29-day window - and joining those up
  would draw them as consecutive. Zero is honest here, unlike for our own page views:
  a day Google reports nothing for really did have no clicks, rather than being a day
  we failed to record.

#### Google Analytics tab (6 Dec 2026, owner's request)
`worker/ga.js` reads GA4 property **567374318** (measurement id `G-EBS7M6JTNP`, loaded
by Tag Manager `GTM-542NHRGP` only after a visitor presses Allow - see
`sitegen/feat_consent.py`) through the Google Analytics Data API, and the dashboard's
**Analytics** tab draws it. It reuses the Search Console service account and
`accessToken(env, scope)` from `gsc.js`, so there is no second key. The cron fetches
at most hourly into `admin_meta.ga_data`; "Fetch again" posts `/admin/ga`.
- **Every figure is visitors who pressed Allow, never all traffic**, and the tab says
  so. The site's own page-view counter on Traffic stays the full count.
- **Two setup steps live outside the repo**: the Google Analytics Data API enabled in
  the Cloud project, and the service account added as a **Viewer** under Admin,
  Property access management. A 403 names both.
- `GA_PROPERTY` (a Cloudflare variable) overrides the id without a code change.
- **Source crossed with country and with landing page** (1 Jan 2027): two tables
  with engaged share and average visit per row. Added because chatgpt.com was the top
  source while China was the top country, and the separate lists could not say
  whether those were the same visitors or whether they were people at all. Both
  reports `.catch` to empty so a bad dimension cannot break the sync.
- **China is filtered out of every GA figure** (`EXCLUDE_COUNTRIES` in `ga.js`,
  1 Jan 2027, owner's call). The breakdown showed 157 China visits as (direct), 4%
  engaged, 3 seconds average - a robot - while ChatGPT visitors from ~25 other
  countries were ~50% engaged at 30s-3m, so they are real. The panel says the filter
  is on. Our own `views` counter is unaffected.

#### Exports, insights and Search Console
- **`worker/export.js`** writes CSVs that honour the dashboard's window and borrow
  `adminData`'s payload, so a download cannot disagree with the screen it came from.
  - **`cell()` is a security measure, not formatting.** Game names come from Roblox
    creators and a spreadsheet treats a field opening with `=`, `+`, `-` or `@` as a
    **formula**, which executes when the file is opened. It is neutralised with a
    leading apostrophe. **Numbers are passed through untouched**, and that is not
    tidiness: the guard matches a leading minus, so running it over numbers turned all
    112 negative trend values into TEXT and nothing could be charted.
- **`worker/insights.js`** ranks what needs attention worst-first. **The guards are
  the feature.** This site sees about ninety views a day, so a percentage must clear a
  floor on the **absolute** numbers before it may speak (1 view becoming 5 is not "up
  400%"), a Roblox trend needs fourteen days behind it, one failure in forty is not a
  pattern, and any window still holding our own test browsers has its growth claims
  **suppressed outright** rather than caveated - a caveat on an alarm is an alarm
  nobody trusts. The collector using 69% of its slot is by design and stays silent.
- **`worker/gsc.js`** signs a service-account JWT with WebCrypto (RS256, the pattern
  `push.js` already uses for VAPID), because a Worker cannot run Google's Node
  libraries. It syncs **once a day, not every ten minutes**: Google finalises figures
  two to three days late and the API has a quota, so the window ends three days ago
  and asking more often spends the quota to receive identical numbers.
  - It reports **four distinct states** - not configured, never fetched, error, ok -
    because "nothing here" has four different meanings and only one is a fault. The
    not-configured state carries its own setup steps, so the site is safe to deploy
    before any of the setup is done, the same rule the Roblox keys follow.
  - **Still to do by hand**: a free Google Cloud service account, its JSON key, that
    key's `client_email` added as a user on the Search Console property, then
    `npx wrangler secret put GSC_CLIENT_EMAIL` and `GSC_PRIVATE_KEY`. The private key
    arrives with its newlines written as backslash-n depending on how it is pasted;
    `importKey()` accepts both, which is the single likeliest thing to go wrong.

#### Testing the admin side
Tests live in the scratchpad, not the repo: the window and comparison maths, the
insight noise guards, the CSV formula guard and unit handling, and the whole dashboard
in a real browser across all seven tabs. The browser run checks that every tab renders,
that nothing throws, that no request 404s, that the table search and sort work, that the
game panel opens and closes, that a CSV really downloads, and that nothing scrolls
sideways at 390px.
- **Use a throwaway `.dev.vars`, never the real admin code**, and delete it afterwards.
- **`wrangler dev --remote` answers 403 to the login form**, because the worker sees a
  different host from the page and the cross-site check fires. That is a dev-mode
  artifact - in production both are the same domain. Mint the session cookie instead:
  it is `expiry.hmac(SESSION_SECRET, expiry)` and the secret is one you just generated.
- Killing it needs **the whole process tree from the top down**; `workerd` respawns
  twice if you kill only it.

#### What the dashboard must never claim to measure
Asked for in the Nov 2026 upgrade brief and **deliberately not built**, because the
Privacy Policy promises the site records "the page address, the date, and that number
of seconds, and nothing else", and that promise is worth more than the metrics:

- **Unique visitors, sessions, bounce rate, pages per session, new vs returning.** All
  need to tell one person from another. A signed-out visitor gets **no cookies at
  all** and much of this audience is nine years old. The firmest no of the lot.
- **Traffic sources, referrers, organic-search splits.** Need the referrer, and were
  turned down once already on 18 Nov 2026 for this same reason.
- **Device, browser, mobile vs desktop.** Need the user agent.
- **Anything per hour, and "visitors online now".** Need a timestamp; `views` stores a
  **day**. So a 24-hour option is not offered in the date filter, and must not be.
- **Website uptime**, which cannot be measured from inside the thing being measured.

The owner was shown each of these with what it would cost and **chose to keep the
promise as it stands** (22 Nov 2026). None are estimated instead - the panel says what
it cannot know. If one is ever wanted it means rewriting the Privacy Policy and moving
`POLICY_DATE`, not a quiet schema change.

**Google Search Console is wanted and is the next integration** (owner's choice,
22 Nov 2026): it is the one way to get real search queries, impressions,
click-through rate and average position, and it needs no privacy change because the
data is Google's aggregate about the site, not anything about a visitor. It needs a
free Google Cloud service account added as a user on the Search Console property.
**Dashboard buttons that would write to GitHub were declined** in the same breath, so
adding or removing a tracked game stays a git edit and no GitHub token is stored.

## Sign in with Roblox (optional, 13+)
- `worker/auth.js` serves `/auth/login`, `/auth/callback`, `/auth/logout`, `/api/me`, `/api/favs` and `/api/delete-me`. `worker/index.js` calls `handleAuth()` and does nothing else with it.
- Purpose: saved games follow a person between devices. **Everything on the site still works signed out**, and a signed-out visitor gets no cookies at all.
- We store only: Roblox user ID, display name, and saved game slugs (`worker/schema_auth.sql`). No email, password, age or browsing history. Roblox blocks under-13s from authorising outside apps, so signers-in are 13+.
- OAuth is the plain authorization-code flow with `client_secret`. That is correct for a confidential client like a Worker; Roblox only *requires* PKCE for public clients that cannot keep a secret. Do not "fix" this by adding PKCE without testing, since Roblox's docs say to send either the secret or a verifier, not both.
- If `ROBLOX_CLIENT_ID`, `ROBLOX_CLIENT_SECRET` or `SESSION_SECRET` is missing, `configured()` is false, `/api/me` answers `available:false`, and **no sign-in button is rendered**. So the site is safe to deploy before the setup below is done.
- `MAX_FAVS` in `worker/auth.js` and `MAXFAVS` in `FAVJS` must stay equal.
- Saved-game merging: the first time a device signs in to an account it hands over anything saved locally, and records that account's id in `pt_joined`. After that the server wins, so un-saving a game on one device is not undone by another device's older list.

### Unblocked by the domain, 13 Nov 2026
`playtimestats.com` is registered and attached to the worker, so the redirect URL Roblox kept
refusing is now a real address. A **second OAuth app** was made at that point: the live client id
is `5479373624062556036`, and the old app (`5285601446665495033`) should be deleted. Both secrets
were re-put with `wrangler secret put`, which takes effect immediately with no deploy.
**The client secret was rotated on 14 Nov 2026** and the new one is live; the test below was
repeated against it and came back `invalid_grant`, so the pair Roblox holds is the pair we hold.
A secret pasted into a chat ends up in that chat's transcript, so set the next one by running
`npx wrangler secret put ROBLOX_CLIENT_SECRET` and typing it at the prompt, where it reaches
Cloudflare without passing through anything else. Only `https://playtimestats.com/auth/callback` needs registering now: the worker 301s
every `www` request to the bare name before anything else runs, so `/auth/login` is never reached
on `www` and a second redirect URL would never be used.

**`www` 301s everything now, and the paragraph below it is the old measurement.**
Re-measured 20 Nov 2026, twice: `www/`, `www/privacy`, `www/game/doors`, `www/sitemap.xml`,
`www/popular`, `www/robots.txt`, `www/favicon.svg`, `www/api/me` and `www/admin` **all 301**
to the bare name. So the live duplicate described below is gone, and a `www` address now costs
one extra hop rather than being a second copy of the site. It is kept because the reasoning
still holds: **every canonical tag names the bare domain**, and that is what kept Google
straight while the duplicate existed, so do not remove those on the strength of the redirect.

**`www` only redirects for addresses the worker actually answers, and the notes used to claim
otherwise.** Measured 15 Nov 2026, and no longer true - see above: `www/auth/login`, `www/api/me`, `www/admin` and
`www/reminder.ics` all 301 to the bare name as intended, but `www/`, `www/privacy`,
`www/game/doors` and `www/sitemap.xml` answer **200** - a complete live duplicate of the static
site on a second hostname. The reason is `wrangler.jsonc`: `assets` has no `run_worker_first`, so
Cloudflare serves any request matching a file in `docs/` straight from the asset layer and the
worker's redirect never runs. What keeps Google straight is that **every canonical tag names the
bare domain**, including the ones www itself serves, so do not remove those. If the duplicate is
ever to be closed properly, a Cloudflare **Redirect Rule** (dashboard, runs ahead of assets) is
the way; `run_worker_first: true` would also do it but puts every static request through the
worker. The sign-in half is unaffected either way, since `/auth/login` is a worker route.

**The session cookie names the bare domain**, so one sign-in covers the site and its `www`
alias. It used to be host-only, which is why signing in on one host and opening a link on the
other read as being signed out. If sign-in ever starts "forgetting" people again, check what
hostnames answer before suspecting the cookie.

**Signing out clears both forms of the cookie, and must keep doing so.** A cookie set with a
`Domain` and one set without it are two different cookies to a browser, so the first real
sign-out deleted the domain one, left the host-only one from before the change in place, and
sent the person back to the homepage still signed in with no way out but clearing their browser
data. `clearSession()` returns both lines and `clearedHeaders()` appends them, because a
`Response` takes only one value per header name in a plain object. Signing in drops the
host-only form too, so a stale cookie cannot sit in front of a new session.

The history below is kept because it explains why things are shaped this way.

**Roblox will not accept a `workers.dev` address as a redirect URL.** The Creator Hub refuses to
save it ("the link is invalid"), and an authorize attempt against an app without it saved ends on
Roblox's own red "Authorization Error - Redirect URI is invalid for this application" page.
`workers.dev` is a shared domain anyone can take a subdomain on, which is the usual reason an
OAuth provider blocks one. **So step 1 cannot be finished until `DOMAIN` is bought**, and buying
it is now a blocker for sign-in rather than only for the sitemap. Do not spend time re-testing
the `workers.dev` address: it has been tried on two different Roblox accounts.

Everything on our side is done and verified: `ROBLOX_CLIENT_ID`, `ROBLOX_CLIENT_SECRET`,
`ADMIN_CODE` and `SESSION_SECRET` are all set in Cloudflare, `users` and `favourites` exist in
D1, and the client id and secret are known-good - a token request with a deliberately invalid
code comes back `invalid_grant` (the code), not `invalid_client` (the credentials). That test is
worth repeating whenever sign-in misbehaves, because it separates our half from Roblox's half in
one call.

**While it is blocked, the button should not be on the live site.** `configured()` is true as
long as the three secrets exist, so the button renders and leads straight to Roblox's red error
page. Deleting `ROBLOX_CLIENT_ID` (`npx wrangler secret delete ROBLOX_CLIENT_ID`) is the switch:
`/api/me` then answers `available:false` and no button is drawn. Put it back once the domain is
registered as a redirect URL.

**The OAuth app belongs to the Roblox account `gp_isweird`.** It was moved there in Nov 2026
from an earlier account; the old app should be deleted. Moving it again means redoing steps 1
and 2 only - nothing in the repo names an account, and D1 keys people by their own Roblox user
id (`info.sub`), which is global rather than per-app, so saved games survive an app change.

1. Create the OAuth app at `create.roblox.com/dashboard/credentials?activeTab=OAuthTab`. App
   Category **Account Linking Tools** (the category decides which scopes are offered), scopes
   `openid` + `profile`, redirect URL `<site>/auth/callback` - register every address the site
   answers on, including the `workers.dev` one. Max 10 URLs, 256 characters each.
2. `npx wrangler secret put ROBLOX_CLIENT_ID` and `npx wrangler secret put ROBLOX_CLIENT_SECRET`.
   Secrets apply to the running Worker immediately; **no deploy is needed** for a credential swap.
3. `npx wrangler d1 execute playtime-admin --remote --file worker/schema_auth.sql` (creates
   `users` and `favourites`).
4. `npx wrangler deploy`.
5. Submit the Roblox app for review. Until it passes, Roblox caps the app at 10 signed-in users,
   so sign-in works for testing but not for the public. Needs a demo video under a minute that
   starts signed out and shows the whole flow, plus the privacy and terms URLs (`/privacy` and
   `/terms`, which the site already serves).

**On a phone, signing in can open the Roblox app instead of the login page - and
that is Roblox's doing, not ours.** Diagnosed 17 Nov 2026 after it was reported, and
measured rather than guessed:

- `/auth/login` sends people to `apis.roblox.com/oauth/v1/authorize`, which is
  **identical on mobile and desktop** (checked against the live site with both user
  agents) and which the Roblox app does **not** claim - there is no
  `apple-app-site-association` or `assetlinks.json` on that host at all.
- If the person is **not already signed in to roblox.com in that browser**, Roblox
  then 302s to `www.roblox.com/login?returnUrl=...`, and that host **is** claimed:
  `www.roblox.com/.well-known/assetlinks.json` declares
  `delegate_permission/common.handle_all_urls` for `com.roblox.client`, so the Android
  app claims **every URL on the domain**, login included. Android hands the page over,
  the app has nothing to do with it, and the person lands on the app's home screen or
  a game. On iOS the app claims only `/games/*`, `/share/*`, `/join/*`, `/catalog/*`,
  `/bundles/*` and `/communities/*` - **not** `/login` - but Roblox's login page
  carries `<meta name="apple-itunes-app">`, so Safari offers the "Open in the app"
  banner.
- **There is nothing to change on our side.** The `prompt` parameter Roblox documents
  (`none`, `login`, `consent`, `select_account`) does not avoid the login page for
  somebody who is signed out, and we cannot alter Roblox's app or their assetlinks.
- **Already signed in to roblox.com in that browser and it never happens**, because
  the login hop never occurs - authorize goes straight to consent on `apis.roblox.com`.
  That is why it works on a computer and why the first report of it turned out to be
  **an incognito tab**.
- **It is still the normal case for a first-time visitor on a phone**, who has no
  more signed in to roblox.com in that browser than an incognito tab has. So
  `PHONETIP` says so next to every sign-in button: *"If the Roblox app opens instead
  of the sign-in page, open roblox.com in your browser and sign in there first, then
  come back and tap this again."* It appears under the button in the side panel, in
  Plan my session and on `/notifications`.
  - **Shown below 900px only**, by CSS rather than by sniffing the user agent. It is
    really about having the Roblox app installed, and a small screen is the best
    proxy; 900 rather than the 620px mobile stylesheet because an iPad held upright
    is 768px and has the app too. The base `display:none` and the media query are
    written **next to each other**, because both are one class and a media query adds
    no specificity - source order is all that decides it.
  - It is wording, not a fix. Nothing in our code can stop Roblox's app claiming
    Roblox's own URLs; this turns a dead end into a short detour.
  - The 110-character rule on the Plan my session control does **not** cover it. The
    test measures that control with `.phonetip` removed, because the rule is about
    the control staying bare and this is a separate, deliberate warning.

**"Redirect URI is invalid" in the INSTALLED app, while the website signs in fine, means
the app is on the wrong address.** Diagnosed 18 Nov 2026 after it was reported on the PC
app. `redirectUri()` in `worker/auth.js` builds the return address out of the address the
request arrived on, and the manifest's `start_url` and `scope` are relative - so an
installed app is glued to whatever host it was installed from, for every page inside it,
for ever. This one had been installed from the `workers.dev` address, which still answers;
sign-in there asks Roblox to return to `<something>.workers.dev/auth/callback`, which is
not registered and which Roblox will not let anybody register. Hence Roblox's red page in
the app and a working sign-in in an ordinary tab, at the same moment, on the same machine.
- **The fix is to install it again from the real domain**, not a code change. Redirecting
  the wrong host to the right one does not rescue an app already installed on it: the app
  is scoped to that origin, so the redirect pops out into a browser tab, and the cookie is
  then set on a domain the app cannot read. Nothing but reinstalling moves an app's origin.
- **`/auth/login` on any host but `playtimestats.com` now 302s there** (`worker/index.js`,
  18 Nov 2026), carrying `?back=` with it, so a sign-in can never again start on an address
  Roblox will refuse. Only `/auth/login`, so the test copy stays browsable, which is what it
  is for; `localhost` is left alone so `wrangler dev` can still be signed in to. Nothing was
  lost by it, since sign-in has never worked on the test copy and cannot be made to. It turns
  the red page into a working sign-in on the real site; it does not move an installed app.
- **It is not only `workers.dev`.** `wrangler.jsonc` sets `preview_urls: true` and
  `.github/workflows/staging.yml` deploys a second copy, so there are several live hosts
  to install the wrong one from. Only `www` is redirected to the bare name
  (`worker/index.js`), and that is a 301 of the request, not of an installed app.
- **Uninstalling with "also delete data" ticked takes the sign-in cookie with it**, which
  reads as the site forgetting you on restart. The cookie itself is a 60-day `Max-Age`
  one (`worker/auth.js`), so a sign-in that does not survive a restart is the browser
  clearing it - Chrome's "Clear cookies and site data when you close all windows", or an
  uninstall - rather than anything here.

**You cannot check the app's own settings from outside.** Roblox's `/oauth/v1/authorize` redirects
to its login page whatever you send it - a wrong `redirect_uri`, or a client id that does not exist
at all, both come back as the same 302. So a bad redirect URL only shows up as a failure *after*
someone signs in. Test by actually signing in; do not read a 302 as proof the app is configured.

## Reading age
**Much of this audience is nine years old, and the words are written for them.**
Measured on 17 Nov 2026 rather than guessed at: every page type's visible text was
pulled out and scored, and the site already sat at about a US grade 4-6, so this is a
standing rule rather than a rewrite waiting to happen.

- **Short sentences do more than short words.** The pass that moved the numbers
  mostly split sentences in two - the homepage's "Where the numbers come from" was
  three sentences, one of them 35 words long with a colon in the middle, and is now
  five. Afterwards no page but the game pages had a sentence over 24 words, and that
  one is the hours table's own header row, not prose.
- **Where it still reads high, check whose words they are.** `/events` scores a grade
  9, and every bit of that is Roblox creators' own event titles. Nothing on that page
  that we wrote is hard.
- Things that were changed and are worth not changing back: "it is deliberate, not an
  oversight" (now "we leave them out on purpose"), "Estimates and observations" (now
  "Our guesses, and what we really saw"), "we try never to muddle them", "The fine
  print" as a heading, and a 45-word sentence on `/notifications` listing the four
  things we store, which is now four list items.
- **The estimate/observation distinction survives the plain words.** "Typical" and
  "average" are still our guess, "highest seen" is still one real reading, and the
  two are still never blurred - see "Estimate vs observation" under Search engines.
  Simpler words, same promise.
- The scorer is in the scratchpad, not the repo: it reads a built folder, prints a
  Flesch-Kincaid grade and words-per-sentence per page type, and lists every sentence
  over 24 words so they can be read rather than trusted to a number.

## Look and layout
- **Logo**: `logo_svg()` draws a timer ring with a play button inside, inline in the page so it stays sharp and costs no request. `FAVICON` is the same drawing written out as `favicon.svg`.
- **Light/dark**: the dark palette is written once as `DARK` and dropped into the stylesheet twice, for `@media(prefers-color-scheme:dark)` on `:root:not([data-theme=light])` and for `:root[data-theme=dark]`. The site follows the device until the visitor presses the button, after which their choice is kept in `pt_theme` and wins. **Any new dark-mode rule must use a variable, not its own `prefers-color-scheme` block**, or the manual toggle will not reach it.
- **Grid or list**: the toggle only sets `data-view` on `<html>` (kept in `pt_view`), and the stylesheet does the rest, so one button anywhere changes every list of games on the site. Grid is the default. `view_toggle()` / `row_head()` place it.
- `BOOT` runs in the head before anything is drawn, so neither the theme nor the view flashes the wrong way round.
- **A saved game un-saves itself on the page behind, and `PT.again()` is what does
  it** (20 Nov 2026). `PT.ready(fn)` registers a redraw and runs it; what was
  missing was a way to run them all again. Pressing **back** does not re-run a
  page's scripts - the browser keeps the whole page alive and hands it back exactly
  as it was - so somebody who saved a game, opened it, pressed Save again to un-save
  it and went back was looking at a saved section still showing it, with
  `localStorage` already saying otherwise. Measured on the live site before the fix:
  the stored list read `[]` and the tile was still there. It was not only a stale
  grid: `getFavs()` returns `PT.favs` when that is set, so the in-memory list was
  stale too, which is why `PT.again()` clears it **before** redrawing.
  - **Two triggers, and neither is a timer.** `pageshow` with `persisted` is the
    back button, and `storage` is the same thing done in another tab - it fires only
    in the tabs that did **not** do it, which is exactly the ones holding a stale
    list. It is guarded to the `pt_favs` key (and to a `clear()`, which arrives with
    no key), so a theme or recent-games change in another tab redraws nothing.
  - **Everything registered through `PT.ready` is covered at once**, which is the
    point of putting it there rather than in the homepage's own script: the saved
    grid, the saved rows on the event calendar, the Save button itself and the rows
    on `/notifications` all answer the same question and cannot now disagree.
  - Tested in a real browser, both journeys, against the preview **and** against
    the live site to prove the bug was real rather than guessed at. The sweep that
    goes with it loads every page type and fires both triggers, because `FAVJS` is
    in the head of all of them.
- **Game switcher** (top left, `CHROME_JS`): the last 8 games viewed, kept in `pt_recent`. Each game page sets `window.PT_GAME` near the end of its body, which must stay *before* the `CHROME_JS` tag at the end of the page. `CHROME_JS` is on every page, so it may only use helpers from `FAVJS` (which is in the head) such as `ptEsc` - not `esc` from `SHARED_JS`, which only chart pages load.
- **AdSense is set up as far as it can go without approval** (1 Dec 2026). The
  publisher id is `ca-pub-5612498722015958` and it is **not a secret** - it is in
  every page and in `ads.txt`, which anybody can read.
  - **`ADS` and `AD_SLOTS` are deliberately two settings.** `AD_CLIENT` builds the
    loader into the head of every page, which is all Google's review needs;
    `AD_SLOTS` holds the three real ad unit ids and is what `SHOW_RAILS` reads. So
    the live site carries no rails at all while the review runs, rather than three
    blank boxes for however many days it takes. **Filling in `AD_SLOTS` is the one
    change that turns advertising on.**
  - **`ads.txt` is written by the build from `AD_CLIENT`**, and the id in it is
    `pub-...` while the id in the page is `ca-pub-...`. That difference is the IAB
    spec's and Google's, not a typo, and getting it wrong is the usual reason
    AdSense goes on reporting the file as missing - so it is derived, never typed
    twice. `prune()` only deletes `.html` and `.ics`, so a top-level file is safe.
  - **Every unit carries `data-tag-for-age-treatment="0"`, which is the owner's
    call of 1 Dec 2026** ("i dont need it targeted for children"). **TFCD and TFUA
    are deprecated** and TFAT replaced them: **1 is child, 2 is teen, 0 is neither,
    and both 1 and 2 switch personalised advertising and remarketing off**, so 0 is
    the only value that leaves them on. There is no middle setting, which is the
    fact that decided this - "teen" would have been a more accurate label and worth
    exactly the same money.
    - It was `1` for about two hours first, written on the assumption that much of
      this audience is nine years old. **That assumption had never been measured.**
      What has been measured points the other way: Search Console reports **45
      desktop clicks against 44 mobile**, and the searches arriving here include
      "practical basketball patch notes" and "build a boat for treasure update
      log". Roblox sign-in is 13+ by Roblox's own rule. These notes already record
      one audience assumption - "overwhelmingly on phones" - being asserted, used
      to justify an ads decision, and then disproved by the numbers; this is the
      second.
    - **The operator determines the audience, and the owner is the operator.** What
      rests on that call, so it can be revisited rather than rediscovered: Google
      classifies content itself whatever the tag says, and much of the subject
      matter here is played by children; a **site-level setting in the AdSense
      dashboard would override this**, since Google applies whichever treatment is
      more conservative; and **personalised ads in the EEA and the UK need a
      consent message**, configured under Privacy and messaging in AdSense, not in
      this repo.
    - **The Privacy Policy describes whichever value this is**, so the two move
      together and `POLICY_DATE` moves with them. It used to promise "we tell
      Google that this site is made for children"; it now says Google may pick ads
      from your visits to other sites and points at the opt-out. **A policy left
      saying something untrue is far worse than a mistagged slot**, and nothing in
      the code would have caught it - the same trap as the homepage that went on
      advertising the deleted calendar reminders for a day.
    - A tag on the request still **beats any site-level setting**, which is why it
      is written per unit either way.
  - **Manual units, not Auto ads, and that was a decision.** Auto ads are one
    script and Google places the ads itself, but Google's documentation says
    nothing about whether the child tag reaches them, and this is not a thing to
    guess at. Manual units are documented, and the three rails were already
    fixed-size slots.
  - **A preview NEVER renders a real unit**, whatever `AD_SLOTS` holds
    (`slot = AD_SLOTS.get(where) if OUT == "docs" else None`). Real ads on a page
    nobody is reading are **invalid traffic**, which Google counts against the
    account and has closed accounts over.
  - **The side rails ask for a fixed 160x600 and the bottom strip is responsive**,
    because of the boxes they sit in. A rail is 168px wide, 600px tall and
    `overflow:hidden`, so a responsive unit can come back taller than its box and
    be **clipped - which is a policy breach, not a cosmetic fault**. The bottom
    strip is 66px on a phone and 98px from 900px up, so that one has to be told to
    fit the width it is given. `AD_SHAPE` holds the two answers.
  - **No `aria-hidden` on a real unit.** An ad is a focusable iframe, and hiding a
    focusable thing from a screen reader while the keyboard still tabs into it is
    worse than not hiding it. The empty placeholder box keeps `aria-hidden`,
    because there genuinely is nothing in it. The rails carried it unconditionally
    until this change.
  - **The Privacy Policy switches wording on `ADS`, so it changed the day the
    loader went live rather than the day the first ad appears** - Google's code is
    running on the page throughout the review, so "we show ads" would have been
    wrong and silence would have been worse. It reads "We use Google AdSense to
    show ads"; **do not reword it to "shows ads"**. `POLICY_DATE` moved to
    1 Dec 2026.
  - **`AD_SLOTS` is filled in and the rails are live** (1 Dec 2026): left
    `7173455884`, right `2225874822`, bottom `8599711482`. The units were made as
    AdSense's default **responsive** ones; the two side rails are nonetheless
    asked for at a fixed 160x600 in the page code, which is allowed - the slot id
    is an identifier, not a size.
  - **An ad that does not arrive must leave NOTHING behind, and that needed
    fixing before the slots could go in.** `.railb` painted its glass, blur and
    border unconditionally, so an unfilled request left a grey bar across the
    bottom of every page. **This is not a review-period problem**: the site is
    tagged as directed to children and therefore serves non-personalised ads
    only, which have less demand behind them, so an unfilled request is ordinary
    here. There are **two** ways for nothing to turn up and each needs its own
    rule:
    - AdSense answered and had nothing: it writes `data-ad-status="unfilled"` on
      the `<ins>`, and `.railb:has(>ins[data-ad-status="unfilled"])` collapses the
      strip.
    - AdSense never answered at all - blocked, offline, or the site not approved
      yet - and **writes no attribute ever**, so a rule waiting on `unfilled`
      waits for good. The paint therefore lives on
      `.railb:has(>ins[data-ad-status="filled"])` and not on `.railb`, and
      anything else is invisible empty space.
    - **The strip must keep its size and stay in the layout until then.** AdSense
      measures the box to choose an ad, so a box hidden before the ad loads
      measures zero width and is **never filled at all**. Collapse after, never
      hide before.
    - The side rails need none of this: they carry no background, so an unfilled
      one is invisible margin on a wide screen.
    - These are the one place in this stylesheet where a later single-class rule
      does **not** win, because `:has()` carries its argument's specificity.
  - **The CSS was proved in a browser with FAKE `<ins>` elements and no AdSense
    script on the page**, across all four states (filled, unfilled, never
    answered, preview placeholder). That is the only way to test it: a real page
    load would have scored real ad impressions, which is the very invalid traffic
    the preview guard exists to prevent. **For the same reason, do not point
    puppeteer at the live site now that ads serve** - check the markup with curl,
    which runs no JavaScript, and leave the visual check to the owner.
  - **Still to do, and only the owner can**: the site was at "Requires review"
    on 1 Dec 2026 with ownership verified. Until Google approves it, every unit
    comes back unfilled or unanswered and the page looks exactly as it did
    before - which is the whole point of the rules above. Worth one look at the
    bottom strip on a real phone the day ads first serve, since a clipped ad is
    a policy breach and nothing here can test that before Google fills it.
- **Ads**: `ad_rail()` gives a left rail, a right rail and a sticky bottom strip, sized but empty, with ids `ad-left`, `ad-right`, `ad-bottom`. The AdSense loader belongs in `ADS` and goes in the page head **once**; the rails must never repeat it. `SHOW_RAILS` means the slots show dashed outlines in previews and are left out of the live site until `ADS` is filled in, so visitors never see empty grey boxes. Rails need 1480px of screen. **The bottom strip runs at every width**, 66px on a phone or a tablet and 98px from 900px up, and it is the only slot a phone ever sees. It used to start at 900px too, on the reasoning that phones should stay clean - which meant every phone and an iPad held upright carried no advertising at all, and since this audience is overwhelmingly on phones that was most of the site's income switched off. It would have shown up only after AdSense was live and the earnings made no sense. 66px is about a 50px banner once the padding and the rule are taken off: a bar on an 844px-tall phone is spending screen the visitor came for, so it takes as little as an ad can take and still be one. `z-index:8` keeps it under the header (9), the scrim (25) and the drawer and sheet (30), so an open menu covers it; `position:sticky` rather than `fixed` means it still takes its space at the end of the page, so the footer is never left hidden underneath it. Measured on emulated devices at 390, 768, 1024, 1280 and 1920 across four page types: present at all twenty, rails still only from 1480, nothing scrolls sideways. **The middle track is capped at the width the page actually uses** - 820px, or 1400px when `page()` adds `wideads` alongside `ads` - rather than `1fr`. A `1fr` middle track swallows every spare pixel, so on a 2560px monitor the reading column stayed 820px in the centre while the ads sat nearly 700px out at the edges, reading as two stray boxes instead of a page; capping it lets `justify-content:center` centre all three together. It must stay `minmax(0,Npx)` and never a flat width, or a screen between 1480 and 1776px scrolls sideways on the wide pages.
- **The bar is ONE width, 1200px, on every page and at every screen size** (19 Nov
  2026, owner's call: "why does the header get smooshed when i go to a new tab").
  It used to be written to match the column underneath it - `.hdr.narrow` at 820px
  on a reading page, `.hdr.wideads` following the middle track when the ad rails
  squeezed it - so that the logo sat exactly above the first word. That is right on
  any one page and wrong across five of them: clicking Events, Compare or Plan in
  the bar shrank the bar itself by 244px, slid the logo 122px sideways and squeezed
  the eight links into a scrolling strip, which reads as the page breaking rather
  than as a cap being respected. **Both classes are gone** and `page()` writes a
  plain `<header class="hdr">`. The price is paid on a reading page, where the logo
  now sits left of the words, and on a wide page between 1380 and 1576px, where the
  rails pull the column 52px off the logo - which is what most sites look like and
  what nobody notices. Measured after at 1200/1440/1920/2560 across nine page types:
  the band is 1200px and the logo is in the same place on every one.
  - **The rails were the last thing moving it, and they moved it furthest at 1440px**
    - the commonest laptop width there is - because `calc(100% - 376px)` bottoms out
    around there. That is what pushed Compare and Plan off the end of the bar.
  - **Eight links fit with 12px to spare, and that was measured.** At `.93rem` and a
    14px gap they came to 606px and the bar could spare 595 with somebody signed in,
    so Plan sat over the edge and the strip scrolled. `.9rem` and 11px is 583.
    `navfit.js` walks seven widths signed in and signed out; if a ninth link is ever
    added, run it before believing it fits.
- Content is 1400px wide (`.w.wide`), 820px for reading pages. The logo used to sit exactly above the first word under it; both use the same 16px side padding, which is what made that land on the pixel. **The 820px cap has to out-rank `.shell>*{max-width:100%}`**, which is also one class and comes later in the stylesheet: a plain `.w` lost to it and every reading page (Privacy, Terms, About, Events, Compare, Plan) ran the full width of the window - measured 1920px across on a 1920px screen, flush left, with the logo 280px further in. `.w.wide` was never affected, because two classes beat one, so only the reading pages looked wrong. They are re-stated as `.shell>.w` and `.shell>.w.wide` for the weight. **`.w` also carries `width:100%`, and that is not spare either**: it is a grid item with auto side margins, and an item with auto margins is sized to its contents rather than stretched to its track, so a wide page whose contents happened to be narrow drew a narrow column and centred *that* - `/popular.html` came out 1024px, `/trending.html` 1001px, `/growing.html` 1060px, `/404.html` 1001px, each starting at a different distance from the logo. Measured after: all 16 page types start and end exactly level with the header at 320, 390, 430, 620, 768, 1024, 1280, 1500, 1600, 1920 and 2560px, with and without the ad rails.
- **Phones**: the mobile stylesheet is `@media(max-width:620px)`. The site used to scroll sideways on a phone, and these rules are what stop it. **Measure before changing any of them** (see the note below): every one was found by measuring, and several things that looked like the cause were not.
  - **A sideways-scrolling strip must be `display:block` + `white-space:nowrap`, never a `flex-wrap:nowrap` flex row.** A nowrap flex container reports the total width of its items as its max-content width and its parent grows to fit, even though the strip has `overflow-x:auto` and scrolls. The category pills (1347px of them) dragged the whole homepage to 1094px inside a 390px phone. `.tabs` and `.pills` are both written this way now; `.wrap` is fine because it is a plain block.
  - **Any design width is written `max-width:min(Npx,100%)`**, never a bare `max-width:Npx`. `.w.wide`'s `max-width:1400px` beat `.shell>*{max-width:100%}` on specificity, so the clamp has to live on the width itself. Same for `.hdr .in`.
  - **`.shell>*` carries `min-width:0` AND `max-width:100%`.** `min-width:0` alone is not enough: `.shell` centres its track with `justify-content`, and an item in a centred track may grow past the track to fit its contents.
  - **Every grid floor is `minmax(min(Npx,100%),1fr)`**, never `minmax(Npx,1fr)`, which is a hard minimum (`.passes` at 290px was wider than a card on a small phone).
  - **`body` carries `overflow-wrap:break-word`**, with `overflow-wrap:anywhere` on anything holding Roblox text (`.desc`, `.gdesc-in`, `.evt`, `.pass`, `.tname`). Creators paste group links into descriptions and a 61-character URL is about 430px. `anywhere` rather than `break-word` there because only `anywhere` shrinks the min-content width, which is what lets a grid or flex item give way.
  - `.grid` clips sideways (`overflow-x:clip`, `overflow-y:visible`) because `.tile::before` is meant to spill 25% past each tile. Clip, not hidden, and x only, so the hover lift still shows.
  - `body{overflow-x:clip}` is the net under all of it. **Clip, not hidden**: `hidden` would make the body a scrolling box and the sticky header would stop sticking.
  - On a phone `.ghead` puts the picture on its own line (`.ghead>div{flex:1 1 100%}`) so the words get the full width, and `h1` drops to 1.5rem.
- **One header, at every width**: logo, the PlayTime wordmark, the game picker, then the notifications bell, the search magnifier and the three-line button on the right. The panel that button opens holds the account, search and light/dark (`.dtop`, above the section links). **Search is the one thing that differs**: a wide screen has room for it, so from 900px up a magnifier sits in the bar (`.iconb.deskonly`, hidden by default and shown only inside the `@media(min-width:900px)` block) and the panel hides its own search row so the same control is not offered twice. **The row of section pills under the header is gone**: it was a second navigation that only ever showed on a wide screen, and the panel holds the same links plus two more. The footer still lists them as plain visible links, so none of the site's navigation is hidden from a search engine. Every control is bound by attribute, not id (`[data-search]`, `[data-themebtn]`), and the scripts bind **every** match - that is why the second magnifier needed no JavaScript at all, and why any further copy will not either. `ptPaint()` fills every `.acct` for the same reason, and `paintTheme()` keeps each labelled so a control cannot offer "Dark mode" on an already dark page. The sun/moon swap is keyed off `.themeic`. The bar is about 65px tall, 57px on a phone.
- **Installing the site is a page, `/install`** (`install_body()`), not a row in a menu. Every game page links to it under the notification panel (`[data-installlink]`, hidden by `CHROME_JS` once `ptInstalled()` is true, since there is then nothing left to explain), and the footer links to it so it is not hidden from a search engine.
  - **It is also a row in the panel behind the three-line button** ("Get the app",
    added 17 Nov 2026). It was reachable only from the footer and from the
    notification panels for a week, and the owner reported there was **no way to get
    there without typing the address** - which was very nearly true, because the
    footer is at the bottom of a long page and the panel is how people actually move
    around this site. It is written straight into the panel's `<nav>` rather than
    into `TABS`, because `TABS` is also the footer's list and the section pills, and
    this is not a section of the site. It is a page because the steps differ on every platform and **Apple's cannot be automated at all** - no API lets a website install itself on an iPhone - so the only thing that works there is clear instructions, and instructions do not belong behind a toggle in a menu.
  - `/install` also carries `[data-install]`, a **real** install button that `CHROME_JS` reveals only where the browser has actually offered. **The offer arrives before `CHROME_JS` runs**, which is why it is caught in `FAVJS` (in the head) and kept on `PT.prompt`, with `preventDefault()` so the browser does not also throw its own bar across the page; `CHROME_JS` sets `PT.onprompt` so it can repaint if the offer lands later. An offer may be used **once**, so pressing the button takes it (`PT.prompt = null`) rather than copying it.
  - **The iPhone steps have the owner's own screenshots on them** (16 Nov 2026), one per step, each with a red arrow drawn on it: the three lines in Safari's address bar, Share, Add to Home Screen, then Add. The steps are written to match those pictures exactly, so **if the pictures are ever replaced the wording has to move with them** - Safari's own route to Add to Home Screen has changed before.
  - **The three device sections are drawers** (`.howto`, `data-dev`), and the one
    matching the device opens itself - `ptIOS()`, then Android in the user agent,
    else a computer. The page ran 4,419px on a phone with everything laid out one
    after another, so somebody on Android scrolled past four Apple screenshots to
    reach four lines that applied to them; collapsed it is 1,438px. They are **all
    shut in the markup** and opened by script, so somebody without JavaScript gets
    three closed drawers with readable headings rather than one opened at random,
    and the `<h2>` stays inside the `<summary>` the way `.gdesc` does it, so the
    page keeps its headings for search engines.
  - **The one-tap install button is hidden below 900px** (17 Nov 2026), at the
    owner's request: on a phone it is done by hand. Worth knowing before putting it
    back - it only ever appeared where the browser had **actually offered**, so it
    was never shown on an iPhone at all, and what this really removes is the
    shortcut on Android and small tablets. One media query, `.doc [data-install]`,
    two parts because `.remind` is a single class written further down.
  - **It says "add", not "install", wherever the Apple steps are meant.** Apple's own
    wording is Add to Home Screen, and the screenshots say Add, so calling it
    installing sent people looking for something that is not there.
  - **"I have already added it" exists because we cannot tell.** `ptInstalled()`
    reads `display-mode: standalone`, which is only true **inside** the added app -
    in a Safari tab it answers "not added" whether they have added it or not. So the
    line does not unlock anything, because Apple still refuses push from a tab: it
    says to open the site from the home screen and turn the bell on there. It is a
    plain `<details>` (`.already`), which is why it needs no JavaScript and survives
    the notifications page redrawing itself. It appears on `/notifications`, in the
    Plan my session card and inside the install popup.
  - **The computer section has its own four screenshots** (17 Nov 2026). Three are
    about *notifications* rather than adding the site, because on a computer nothing
    has to be added - web push works in an ordinary tab: the browser's Allow box, the
    settings icon to the left of the address (the way back in after pressing Block),
    and the Notifications switch behind it. The fourth, `pc4`, is the **install** icon
    at the other end of the address bar, on the Adding it steps.
  - **The Adding it steps name the buttons Chrome actually shows**: open it in your
    browser, click the install icon, then **Next** and **Install**. They used to say
    "look for the small add or install icon... or open the browser menu", then
    "Confirm", which described the shape of the thing rather than what it says.
    Chrome's wording has changed before and will again, so **if these go stale, the
    screenshot has to move with them** - the same rule the Apple steps follow.
  - **It says the icon is Chrome and Edge only.** Firefox on a computer cannot add a
    website at all, so somebody in Firefox would otherwise hunt for an icon that is
    not there. Notifications still work in it, and the line says so, because that is
    the thing they actually came for.
  - **A browser screenshot needs a different width cap from a phone one.** `.shots
    img` caps at 270px, which is right for a tall phone picture and unreadable for a
    browser window; `.shots.wide img` caps at 520px, the pictures' own width, so they
    are never upscaled. Two classes, so it beats the rule above whatever the order -
    the same trap as everywhere else in this stylesheet.
  - **Each one is cropped to the part being talked about before the arrow is drawn.**
    The first two were whole 1834px browser windows, and at 520px the Allow button
    was illegible; cropped to 550px and 560px of real screen the words can be read.
    The arrow is sized as a fraction of the picture (5% head, 1.6% shaft) rather than
    in fixed pixels, because the site-settings panel is only 330px wide and the phone
    shots' 54px arrowhead would have been a third of it.
  - **"If they still do not appear" is about Windows, not us.** Windows holds a
    notification switch on top of the browser's, and it is usually the one in the
    way: Settings, System, Notifications; Do not disturb off; then the browser itself
    in the list of apps underneath. There is nothing in our code that can read or set
    any of that, so it is written as instructions and always will be.
  - They live in **`brand/install/step1..4.webp`** (the Apple steps) and
    **`pc1..3.webp`** (the computer ones), and the build copies every `.webp` in that
    folder byte for byte into `img/install/`, so a new picture needs no change to
    `build_site.py`. The arrows were drawn once with Pillow in a scratch script, not
    at build time: `build_site.py` needs no image library and the build server
    installs nothing, which is the same rule `roblox_api.py` follows. They are all
    520px wide, 4-45KB each. **`prune()` does not cover them** - it only deletes
    `.html` and `.ics` - so a renamed picture would linger and has to be removed by
    hand.
  - `ptIOS()` and `ptInstalled()` live in `FAVJS` because both this and the notification panel on game pages ask the same two questions, and two copies would drift. iPadOS reports itself as a Mac, so a Mac with a touch screen is an iPad.
  - Its own IIFE **after** `CHROME_JS`'s main one, because that gives up early on any page without the game switcher and this is on every page.
  - **Testing this needs the offer suppressed, not simulated.** Chrome fires `beforeinstallprompt` for this site for real - a manifest with the right icons is now enough, no service-worker fetch handler needed - and **claiming to be Safari in the user-agent does not stop it**, because the UA string is not what Chrome's installability check reads. So `installui.js` throws the real offer away to test the Apple path; without that it is only ever testing Chrome, which is exactly how three tests "failed" misleadingly the first time.
- **The name and the bell are in the bar on a computer only, and nowhere on a phone** (16 Nov 2026). A phone's bar has room for the logo, the game picker and two buttons; a name in there squeezed the picker to a stub. Nothing becomes unreachable: below 900px the panel carries both the account block and a **Notifications** row, and from 900px up the panel drops that row because the bell is in the bar - the same trick the search magnifier already used. **The 900px rules are written `.hdr .nots`, not `.nots`**, because the base `display:none` is a one-class rule further down the stylesheet and a media query adds no specificity; a single class lost to it and the bar stayed empty at every width. That is the third time this trap has bitten here.
- **Signed out on a computer, the bar carries "Sign in"** in the same slot the name
  occupies when signed in (17 Nov 2026) - a plain `<a>` to `ptLogin()`, not a button.
  The delegated handler checks `tagName !== 'BUTTON'` and leaves it alone, because
  intercepting it would swallow the click and open an empty `#amenu`. Below 900px
  there is no room in the bar, so the panel keeps the sign-in link.
- **On a phone the account is a row that opens** (`.apop`, a plain `<details>`):
  the name, with "Signed in with Roblox" and Sign out folded inside, which is the
  same shape as the menu the name drops on a computer. A `<details>` rather than a
  bound handler for the reason `.already` is one - `ptPaint()` replaces this markup
  every time `/api/me` answers, and a handler put on the row would be thrown away
  with it. **A closed `<details>` keeps its contents out of `innerText`**, which is
  what four tests have now had to learn - the most recent being the admin
  dashboard's fold of hidden game IDs on 23 Nov 2026. Assert against
  `textContent` for anything inside a `<details>` that starts closed.
- **The name in the bar opens its own menu, and the panel then drops the account**
  (17 Nov 2026, owner's call, replacing the rule that the name should open the
  panel). The old rule was right while the panel held the name and Sign out: a
  second menu with the same two things is one more place for them to disagree. The
  fix was not to keep them in one place but to **move them**, so from 900px up
  `.dtop .acct.signedin{display:none}` and the bar's pill carries a small `#amenu`
  holding "Signed in with Roblox" and Sign out. Below 900px there is no pill, so the
  panel keeps the account and `#amenu` is never drawn. One of each at every width.
  - **The sections hold their width and the NAME gives way** (19 Nov 2026). A long
    Roblox display name made the pill 182px instead of 94px and pushed Compare and
    Plan off the end of the bar - at **every** width, 1920px included, because the
    band is capped at 1200px however wide the screen is. `.hnav` is `flex:0 0 auto`
    now, and `min-width:0` runs down through `.acctbar` and `.acctb` to `.albl`,
    which already had the ellipsis. The bar is navigation first, and the whole name
    is one press away on the button the menu hangs from. `longname.js` measures it
    at four widths with a 30-character name.
  - **The bar shows the PICTURE and nothing else, and the name is the first line
    of the menu it opens** (19 Nov 2026, owner's call: "just change it to only
    display their icon after they log in"). This reverses the rule above it, which
    said the name was written across the button and deliberately not repeated in
    the menu - that was right while the button was a pill, and the button is a
    42px square now, so the name had to move rather than vanish. It is still said
    **once** on a computer, just in the other half of the same control; below
    900px there is no picture in the bar at all and the panel keeps the name, as
    it always did.
    - The real gain is that the one control in the bar whose width nobody could
      predict is now a fixed 42px. `longname.js` used to measure the pill at 182px
      with a 30-character name, which is what pushed Compare and Plan off the end;
      it measures 42px at every width now, with any name.
    - `.acctbar .acctb.onlypic` is the icon-only shape, **two classes** because
      `.acctb` and `.iconb` are both one class and `.iconb` is written further
      down. The signed-out button keeps its words: a lone person-glyph with no
      label is not an invitation to sign in.
    - **`placeMenu()` hangs the card off the button's RIGHT edge now**, not its
      left. A 218px card hung off the left of a 42px picture ran out past the
      three-line button, and the keep-it-on-screen clamp then shoved it back, so
      it lined up with nothing at all.
  - **The bar's spacing is three groups, and the gaps say which** (19 Nov 2026,
    owner's call: "fix the spacing across the entire header, it is off, some
    things are really close to each other"). It had grown four gaps with no system
    - 12px after the logo, 16px before the sections, 24px after them, 12px between
    the controls at the right end - so a row of 42px squares 12px apart read as
    neither one group nor four separate buttons. The rule now:
    - **8px between all four controls** (the picture, the bell, the magnifier,
      the three lines), **18px between groups** (logo, game picker, sections),
      **16px to the edge**, which is what the page below the bar uses.
    - It was 14px between the person and the other three for a few hours on
      19 Nov 2026, to hold the tools off an account that was a wide pill with a
      name across it. **The picture is the same 42px square as the rest now, and
      one wider gap among four identical squares reads as a mistake rather than
      as a grouping**, so they are even. The `.hdr .nots:empty+.iconb` trick that
      kept the signed-out gap level went with it.
    - The 8px is `.hrow`'s own gap and **every wider gap is a margin added on
      top**, so a control dropped into the bar joins the tools group by default
      rather than landing at some arbitrary distance.
    - **`.hdr .nots:empty+.iconb` is what keeps it 14px when signed out.** The
      6px that makes 14 sits on whichever control starts the tools - the bell when
      somebody is signed in, the magnifier when there is no bell to carry it.
      `.nots` stays in the page when it is empty (`:empty` only hides it), so the
      sibling selector still has something to sit next to.
    - The phone block zeroes the logo's margin: below 620px the bar holds three
      things and 10px of it is worth more as a gap than as a separation.
  - **A 320px phone needs its own rule, and `@media(max-width:360px)` is it**
    (20 Nov 2026). The three-line button was hanging **11px past the right edge
    of the window** - measured on the live site, not in a preview - because
    14+122(logo)+9+picker+9+38(button)+14 comes to 336 inside 320. It is only
    clipped rather than unreachable, since `body{overflow-x:clip}` catches it,
    which is exactly why it went unnoticed: nothing scrolls sideways and the
    page looks fine until you count the lines on the button.
    - **The picker is deliberately not what gives way.** It was fixed at one
      width that same day so "Pick a game" never gets an ellipsis of its own;
      the brand is the one thing in the bar that can lose a few pixels without
      losing anything it has to say, so the block drops the wordmark to 1.05rem
      and the timer ring to 26px, with the bar's padding at 10px and its gap at
      7px. 310px of 320 after, with the whole button on screen.
    - It is written **after** the 620px block, because both are one class and a
      media query adds no specificity - the same trap as everywhere else here.
  - **`.dtop .acct{display:none}` depends on the bar offering sign-in.** For a few
    hours on 17 Nov 2026 the pill was drawn only for somebody already signed in, and
    hiding this block left a signed-out visitor on a computer with **no way to sign
    in anywhere on the site** - the page looked perfectly normal, there was simply
    nothing there. It was briefly `.acct.signedin`; the signed-out pill is what made
    the plain rule safe again. **If that pill is ever taken out of the bar, this has
    to go back to hiding only the signed-in half.** Caught by `acct.js`, which walks
    three `/api/me` states across ten widths; nothing a screenshot would have
    shown.
  - `#amenu` is written **outside `<header>`** with `.drawer`, `.sheet` and `.ipop`,
    for the same reason they are: `.hdr` has `backdrop-filter`, which makes the
    header the containing block for anything `position:fixed` inside it.
  - It is bound by **delegation from `document`**, because `ptPaint()` replaces the
    pill every time `/api/me` answers and a handler on the button itself would be
    thrown away with the old markup.
- **The account is in the panel, and the bell is in the bar** (16 Nov 2026). The account spent two weeks in the bar on the grounds that a face is easier to find than a menu item; the owner wanted the bar down to icons so the notifications bell could live there, and the name and Sign out were already in a menu hanging off the bar, so this is the same two things in a place with room for them. **Both are written EMPTY** - `<div class="acct">` in the panel and `<div class="nots">` in the bar - and `ptPaint()` in `FAVJS` fills them once `/api/me` has answered, because a built page is the same file for everyone and only the worker knows who is signed in. `:empty{display:none}` on each is what stops an unfilled one holding a gap open, which is also the whole behaviour when the Roblox keys are missing: nothing is written and the header reads as though sign-in never existed.
- **The bell is drawn only for somebody signed in**, because notifications are offered to signed-in people only and for anybody else it would lead to a page explaining why it is empty. **It is a plain link to `/notifications`, not a dropdown** (16 Nov 2026): three switches per game plus a device to turn on outgrew the corner of a phone screen, and a menu that size quietly becomes its own little application. It is an `<a class="iconb">`, which is why `.iconb` carries `text-decoration:none`.
- **Every `.acctb` rule is written `.acct .acctb`, and that is not tidiness.** `.iconb` sets `display:grid` and `width:42px` and is written *further down* the same stylesheet, and `.gmenu` sets `left:0` for the game picker at the other end of the bar. A media query adds no specificity, so each one-class rule simply lost to the later one: the pill came out as a 42px square with the glyph stacked **on top of** the word, and the menu opened rightwards off the screen (measured 252px wide ending at 473px inside a 390px phone). Two classes settle all three whatever the order. This is the same trap as `.w` vs `.shell>*` above - **in this stylesheet, assume a later single-class rule will beat yours.**
- **The account button is bound by delegation from `document`, never directly.** `ptPaint()` replaces that markup every time it runs, so a handler put on the button itself is thrown away with the old markup and the menu quietly stops opening. `e.target.closest` is guarded (`e.target.closest&&...`) because on iOS a click that has bubbled to the document can arrive at a text node, which has no `closest` - the same thing that once stopped the reminder links working.
- **Both cards drop straight down from the bar with rounded edges** (17 Nov 2026,
  owner's call, after demand.gg). `.drawer` was a full-height drawer sliding in from
  the right edge; it is a 262px rounded card now, and `#amenu` is the same shape at
  218px. `max-height` plus `overflow-y:auto` is what keeps a long list scrolling
  inside the card rather than running off the bottom of the window.
  - **Script places them, CSS does not, and that is not tidiness.** Pinned 16px from
    the window edge the panel sat **260px to the right of the three-line button** on
    a 1920px screen, because the bar's own band is capped and centred - and the cap
    is not one number (1400px wide, 820px reading, narrower again with the ad rails
    up), so no CSS value can follow it. `drop(el, btn, edge)` reads the button and
    places the card: **sideways from the button, down from the bar**. Measured after
    at 320/390/620/768/1024/1500/1920/2560 on both a wide page and a reading page -
    the right edge lines up with the button to the pixel at every one.
  - **Down from the BAR, not from the button**: the button is inset inside the bar by
    its padding, so hanging the card off the button put its top 5px above the bar's
    own bottom border, and the card is above the bar in the stacking order, so it
    drew over it.
  - **The scrim no longer dims.** A full-page dim behind a small rounded card reads
    as a modal, which it is not; `.scrim` is now an invisible click-catcher and
    `.sheet`, which really does take the screen over, carries its own dimming.
- **`.drawer` and `.sheet` are written after `</header>`, not inside it, and must stay there.** Both are `position:fixed`, and `.hdr` has `backdrop-filter`, which makes the header the containing block for any fixed descendant. Inside the header the side menu was 88px tall instead of the height of the screen, and the search panel was pinned to the header's own box, so it read as sitting under the game picker. **Anything `position:fixed` that should cover the page belongs outside any element with `backdrop-filter`, `filter` or `transform`.**
- **Checking a layout on a phone**: do not reason about it, and do not trust a headless screenshot — Chrome on Windows will not open a window under about 500px, so a 390px screenshot is really a 500px page cropped, which looks broken when it is not. Use real device emulation (`puppeteer-core` driving the installed Chrome, `page.emulate` with a 390x844 viewport). The test that matters is whether the page can actually be dragged sideways: `window.scrollTo(9999,0)` and read back `window.scrollX`. To find a culprit, walk down from `body` into the widest child repeatedly, then hide each child of the offender in turn and watch the width.
- **The glow behind a tile** is that game's own colour. `roblox_api.fetch_icon_hues` reads each game's icon while the site is built and works out the one hue it reads as; `tile()` writes that onto the tile as `--glow`, a bare number, and the stylesheet does the rest on `:hover` and `:focus-visible`. **Only the hue is stored.** Saturation and lightness are fixed in the CSS, because left to themselves some icons would glow in a muddy brown and others in a glare. A game whose icon has no real colour in it (3008, for instance, which is grey on purpose) gets no `--glow` at all and falls back to `--glowh`, the accent's own hue. `--glowa` is the strength, weaker on a light page (.32) than a dark one (.5), where a bright colour spreads further and would wash the words out. The glow is half as wide again as the tile and `z-index:-1` inside an `isolation:isolate` stack: the icon is not see-through, so a glow the size of the tile would be entirely hidden behind it. **The two rows of controls above the games get a rim, not a glow.** The chips ("What are you looking for?") and the category pills light up on `:hover`/`:focus-visible` with a `box-shadow` that follows the border and stops there - `--rim`, one line, shared by both - rather than the tile's blob behind the whole control, which read as the chip changing colour. **They are all the accent, deliberately.** A tile borrows its own icon's hue because it has one; a category and a question do not, and a hue per category was tried and read as decoration pretending to mean something. They still use `--glowh` and `--glowa`, so a palette change moves the tiles and these together. **The chosen chip does not glow on its own** - it is marked by its inset ring - because a light that is always on stops reading as a response; it does light up while it is the one being pointed at, which needs its own rule since `[aria-pressed=true]` and `:hover` have equal specificity. The mobile block drops `.chip`'s shadow, so it re-states the hover as rim-only: a tap leaves `:hover` stuck on in most phone browsers and would otherwise hand the shadow back.
- **Bento grid (`.bento`)**: a page's sections laid out as a grid instead of one tall column, so several are on screen at once. `.bento` is a 12-column grid and a card says how wide it is with `sp4`..`sp8`; with no class it is full width. **Below 900px every card goes back to full width**, and the spans only exist inside that media query. **The grid never reorders anything** (no `grid-auto-flow:dense`), so the HTML order stays the reading order for screen readers and `check_seo.py`. Cards use `align-items:start` and keep their own height rather than stretching: what goes in them varies far too much, and stretching turns a short card into a mostly empty box. `span(block, n)` adds the class to a section that builds its own card (`history_html`, `faq_html`, `calendar_html`, `about_game_html`, `parents_html`), and returns "" untouched for a section that had nothing to say. Used by the game pages and `/busiest-hours.html`; **a game page is `wide=True` because of it**. **`.lstack` is the one place two cards share a column.** A grid row is rigid, so a card shorter than the one beside it just leaves the space under it empty: "The short answer" is 239px and "Plan my session" is 735px, which left a 496px hole on every game page. The short answer and "Is X dead?" are now stacked inside one `sp7` column next to it, which also freed the 45-day history chart to run full width and closed a second 767px gap further down. It is a nested flex column rather than `grid-row:span 2` because spanning splits the slack evenly between the rows, opening an arbitrary gap *between* the two cards instead of closing it. **`.lstack`'s gap must stay level with `.bento`'s** - 14px, and 18px again inside the 900px block - or the column reads as loose beside the card next to it. Measured before and after: the page's empty space went from about 1,615px to 586px. `similar_html` is deliberately left outside the grid, since it is already a full-width row of tiles and is not a card.
- **The game's description is a drawer** (`.gdesc`), directly under the heading rather than a card further down: it is the first thing a visitor wonders and the longest thing to re-read, so it opens on demand. The `<h2>` lives inside the `<summary>` so the page keeps its heading for search engines and for heading-by-heading navigation. The arrow is two CSS borders, not a picture. Because it is already behind a click, the old 600-character truncation is gone and the whole description goes in. The common-questions card is last in the grid and full width, so the page ends on them.
- **The game heading is a panel** (`.ghead`): a glass card over the game's artwork with the icon lifted out of its top on a negative margin, and the first row of the bento pulled up underneath it (`margin-top:-30px`) so the page opens with layers rather than stacked boxes. `.ghead` carries `z-index:2` to stay above the cards tucking under it; if you remove that, the cards will cover it.
- **Colours** are the owner's black and neon purple palette. **Dark mode is it exactly, as supplied**: background `#0A0A0F`, cards `#171521`, accent `#A855F7`, secondary `#C084FC`, text `#F5F3FF`. Light mode is the same idea turned over (`#0A0A0F` ink on a faintly purple near-white `#F6F4FB`, accent `#7E22CE`), because the same purple cannot be readable on both a light and a dark page. **`--acc2` is decorative and `--alt` is the data colour, and they are different hues on purpose.** `--acc2` is the supplied secondary purple and only ever appears in gradients and on the edge of a soon-starting event. `--alt` is a cyan, and it draws the second game on `/compare.html`, the second set of bars in the hourly chart, and the spike dots on the 45-day line. Those have to be tellable from `--acc` at a glance, so **never give `--alt` a purple**, or those three stop working. `--btnink` is the text colour on a filled accent button (white light / `#0A0A0F` dark); **a filled button must use `var(--btnink)`, never `#fff`**, since white on `#A855F7` is only 3.96. The logo's ring and play button are drawn in `#0A0A0F` for the same reason. **The heatmap `--l1`..`--l5` means crowding, not depth: green `#A8EBCB` is quiet, amber `#EEA830` is middling, red `#E26D68` is busy.** It is deliberately independent of the site palette, because it is a traffic light, not decoration; a palette change should leave it alone. Hue alone would not carry it, since red-green colourblindness is common and much of this audience is children, so the perceived lightness also falls in even steps (L* 88, 81, 74, 67, 60) and the bands stay tellable apart in greyscale. **If you ever retune a band, re-check both its hue and its lightness.** `verdict()` borrows the same ramp as a good-to-bad scale, which only works while `--l1` is the green end. The heatmap's "right now" marker carries two rings, a dark one for the bands (always light) and a light one for an hour with no samples (transparent, so in dark mode it sits on the near-black page). Every value here was measured against the surface it sits on rather than picked by eye; all body text clears 4.5:1 in both themes. The amber `.ptag.sale` tag also sits outside the palette on purpose. **Do not write a colour's name into page text** (the 45-day chart caption used to say "Purple dots"): it goes stale on every palette change.
- **The search panel** (`#sheet`, opened from the panel's first row) searches every game. It fetches `/games.json` the first time it is opened, so a visitor who never searches never downloads it. Both it and the side panel guard for their own absence, since `CHROME_JS` runs on every page.
- **Player count history is a two-line graph** (`history_lines`): the typical count
  and the highest seen, on **one shared scale**. The shared scale is the point - the
  gap between the lines is how far a game's quiet moments sit below its peak, and two
  charts each scaled to themselves would hide exactly that. Drawn at build time, not in
  the browser, because a day is a day in any timezone. The table is still written
  underneath inside a `<details>`: every number a page claims should be readable as
  text, and nothing can read an SVG. **The key uses coloured blocks, never colour
  names** - a colour named in text goes stale on the next palette change, which the
  45-day caption did once already.
- **The homepage does not list the site's own sections** (17 Nov 2026). "What you
  can do here" was a card of eight links - the same ones the panel holds - sitting on
  the one page where the menu button is nearest to hand, and it had already gone
  stale once (it was still advertising the deleted calendar reminders). The homepage
  now runs games, then "Where the numbers come from", then the footer. **The footer
  is what keeps every section linked for a search engine**, so it is not optional
  and nothing should be taken out of it.
- **The homepage leads with game UPDATES, not busy hours** (2 Dec 2026). Measured
  from Search Console before building it: of the top 100 queries reaching the site,
  updates were **77% of clicks and 76% of impressions**, player counts 14% and 22%,
  and "best time to play" - the phrase the title was built around - did not appear
  once. The hub `/roblox-updates` had **no impressions at all**, because nothing
  prominent linked to it.
  - Title "Roblox Game Updates in Order & Player Counts"; "in order" is the exact
    shape people type. Player counts stay, being the second thing people search.
    Busy and quiet stay in the lede: nobody searches them, but nobody else has them.
  - **"Update lists", never "every update".** A list is only what the creators
    chose to post - Anime Adventures is on update 21.5 by its own name and has one
    event on Roblox - so "every" would be a claim the data cannot back.
  - `latest_updates_html()` (in `sitegen/updates_events.py`) is a row of the six
    most recently updated games under the search box, linking to their updates
    pages and to `/roblox-updates`. **Only games passing `index_ok()`**, so no
    homepage link is spent on a page Google is told to ignore. It has its own id,
    `#latestupd`, and sits outside the `#all` grid that the search box and the
    busy/quiet chooser filter, so it holds still while somebody narrows the list.
  - **Four tiles on a phone, not six** (`#latestupd li:nth-child(n+5)` in
    `sitegen/style.py`). Measured: six pushed "All games" from 499px to 1,319px on
    a 390px phone; four puts it at 1,076. That remaining cost is the price of
    leading with updates and was taken knowingly.
  - **The honest limit**: update searches land on the game updates pages, not the
    homepage, so this does not by itself lift "dandys world updates". It tells
    Google what the site is about and passes the homepage's weight to the pages
    that win.
  - Measured on a local preview with every ad domain blocked: LCP 916 ms against
    996 before, CLS 0, nothing scrolls sideways at 320/390/768/1280.
- **The homepage lede is one sentence.** It was four lines saying the same thing three
  ways. The two numbers that make it believable - games tracked and readings taken -
  are still there, in small type underneath, because they are the reason to trust the
  rest of the site and not what somebody arriving needs to read first.
- **Graphs, not bars.** `dayGraph(vals,R,label,hue)` in `SHARED_JS` draws an SVG line with a translucent wash under it, so a visitor sees the shape of a day rather than 24 separate columns. **Two things decide whether a day reads as a day or as a gentle curve, and both were measured.** (1) The box is **720x320**, not 720x250: at 250 it drew 865x300 on a laptop, nearly three times wider than tall, and a day's entire rise and fall came to 126 real pixels spread over 865 - a slope that looks flat however the numbers are scaled. (2) `graphRange(B)` runs the axis from the week's quietest hour to its busiest instead of from zero; across the live site one day's line used only 39% of the height on a zero axis, and about 52% on this one. Together the swing went from 115 to 169 real pixels, about 1.5x. **It is the WEEK's range, not the day's** - scale each day to itself and a quiet Tuesday looks identical to a heaving Saturday, which is the one thing this chart exists to tell apart. **An axis that does not start at zero must say so**, and `#scalenote` under the graph names both end numbers in words. `graphCursor` repeats `H` and the same mapping, so change one and the crosshair floats off the line; there is a test that reads the dot's position back against the path. The line *breaks* where an hour has no samples instead of joining across the gap, which would invent data we never collected. `graphCursor(svg,out,vals,max)` adds the crosshair: drag, click, hover, touch-drag, or arrow keys, and the readout under the graph names the hour and the player count. Touch drags call `preventDefault` so the page does not scroll out from under the finger, and the graph is `tabindex="0"` so a keyboard reaches it.
- **The week grid answers in the same box the graphs use** (19 Nov 2026). It had a
  line of text under it while the hourly graph beside it answered under the pointer,
  which is two places to look for the same kind of fact on the same card. `hmSay`
  fills both and `tipShow` is only ever called for a mouse; the line is hidden from
  900px up by `.readout.chartout` rather than deleted, because **on a touch screen a
  finger covers the square it is pointing at**. It needs a `pointermove` handler as
  well as `pointerover`: the squares are 26px apart, so moving along a day without
  one left the box behind on the first square.
  - **On a phone the tapped square is RINGED, not grown** (19 Nov 2026, owner's
    call). It used to scale to 2.2 so there was something finger-sized to tap
    again; the owner would rather the grid held still, since a square that jumps
    out from under the finger that pressed it reads as the page moving about.
    Every other square stays live either way.
  - **`.hm .c.sel` has to say `padding:0`, and that is not tidiness.** `.sel` is
    also the class on every `<select>` on the site (`.sel{padding:10px 13px}`,
    further down and one class), and a one-class rule that declares something a
    two-class rule does not simply applies - so the tapped square picked up a
    dropdown's padding and went from 11x17 to 28x22. It had been doing that for as
    long as the square was being scaled up anyway, which is what hid it.
- **The row of buttons under the game's heading is the page's navigation** (`.actions`, `jump_html`): Play, Game updates, Save, and then a jump link for each section far enough down the page to be worth one - Events and the common questions. A visitor arriving from Google lands on a long page and the row says where everything is, in one place rather than as a second strip of links. **Compare was removed from it in Nov 2026** to make room; `/compare` is still reached from the panel and the footer, but no longer arrives with this game already chosen. **A jump link is only drawn when its section exists** - `anchor()` puts the id on the card and `jump_html` is handed only the blocks that came back non-empty, so a game whose creators have announced no events cannot offer a link to an id that is not on the page. Plain anchors, no JavaScript, which is also what lets Google offer the same sections underneath our own search result. **`.bento>*` and `.lstack>.card` carry `scroll-margin-top`** (78px, 68px on a phone): the header is sticky and about 65px tall, so without it every jump lands with the heading hidden underneath the bar. Measured on a real emulated phone and at 1024/1440: every jump clears the header by 26px or more and nothing scrolls sideways.
- **The glow under the chosen game tab is thrown UPWARDS, and that is forced**
  (20 Nov 2026). It was reported as Overview, Updates, Questions and Costs not
  glowing the way Events does; all five share one `.gtab.on::after` rule and
  measured **pixel for pixel identical** on all five pages, so there was nothing
  between them to fix. What the measuring did find is that the halo was **cut in
  half on every one of them**: `.gtabs` scrolls sideways, and a box that scrolls
  on one axis clips the other whatever is written, so the column of pixels below
  the line went straight from the bar to the flat page colour. The game's heading
  panel sits under the row as well and is above it in the stacking order, so it
  would cover that half even unclipped. Offsetting the shadow upward puts all of
  it where it can be seen, which is the only way to make the glow stronger
  without re-plumbing the row. **If `.gtabs` is ever made not to scroll, this can
  go back to an even halo.**
- **`/updates/<game>.html`** holds everything about one game's updates: the recent-changes list, the update rhythm and the spike days. Game pages link to it with a "Game updates" button near the top rather than carrying the whole section themselves. `prune()` cleans this folder too, and `c["has_updates"]` is what puts the page in the sitemap.
- **Game passes** (`pass_card`, `parents_html`, `roblox_api.fetch_passes` with `passView=Full`): picture, name, what the creators say it contains, and the price in Robux and dollars. The only labels are ones the data supports: `Cheapest`, `Newest` and `On sale now` (Roblox's own `priceDiscountDetails`). **Never add a "recommended" or "best" badge**: the game-pass API returns no sales, ratings or popularity of any kind, so a ranking would be invented, and the people reading it are often children about to spend real money. The page says so in as many words.
- **Game artwork behind the heading** (`banner_html`, `roblox_api.fetch_banners`): the wide 768x432 picture from Roblox's `multiget/thumbnails`, blurred and faded into the page colour behind the top 360px. Game pages use their own, category pages use their biggest game's, and the homepage has none on purpose (picking one game there would read as an endorsement). It is decorative, so it is `aria-hidden` and simply absent when Roblox has no picture. Opacity is `--bannerop`, weaker in light mode (.17) than dark (.3), because dark heading text on a light page needs the art to stay faint. The banner is the first thing in `<body>` at `z-index:0` with `.shell` above it at `z-index:1`; the sticky header is see-through, so it picks the colour up.

## Calendar reminders: removed 16 Nov 2026
The site used to hand out calendar files - a day-picker on each game page that built
a `.ics` for the days you ticked, plus one file per upcoming event. **All of it is
gone**, at the owner's instruction: "I only want the app and browser notifications,
none that you have to go and add it to your calendar."

What went: the `Remind me` block, `/reminder.ics`, `worker/ics.js`, the `ics/` folder,
`write_event_ics`, `remind_btn`, `ics_file`, `ics_fold` and the day-picker styling and
JavaScript. `prune()` still covers `ics/`, which is what deleted the 88 stale files on
the next build; leave it covering that folder.

**The homepage went on advertising it for a day** - "Remind me - on any game's page,
tick the days you want and add them straight to your phone's calendar" sat in "What
you can do here" until 17 Nov 2026, describing a control that no longer existed
anywhere on the site. Deleting a feature means searching the prose for it, not only
the code: that bullet is nowhere near `remind_btn` and no test could have caught it.
It now offers notifications and a link to `/install`.

`bestHour()` **survived and moved into `worker/push.js`**, because notifications ask
the same question the calendar files did. The `.rem` and `.remind` CSS also survived:
the notification panel sits in the same place under the countdown and uses the same
button styling.

Worth keeping in mind rather than regretting: the calendar worked for **everyone**,
with no account and nothing stored, while notifications reach only people who sign in,
and need an install first on Apple devices. That was the owner's call, made with the
trade spelled out, and it got a good deal easier to live with on the same day: the
Roblox app passed review, so signing in is open to everybody rather than the first ten.
If reminders for signed-out visitors are ever wanted again, this is in the git history.

## Browser notifications ("tell me when to get on")
Built 16 Nov 2026. A signed-in person turns on any of **three independent switches**
per game - Quiet, Busy, Events - and their browser is woken about fifteen minutes
before whichever of those is next.

- **Three switches, not one choice.** They were a single `mode` column holding
  `'quiet'` or `'busy'` for the first few hours of their life, which made two
  perfectly compatible things mutually exclusive for no reason anybody could defend:
  plenty of people want telling about both, and an event is a different question
  again. `push_watch` now has `quiet`, `busy` and `events` columns, the `mode` column
  is **dropped**, and **all three off deletes the row** rather than leaving it sitting
  there looking switched on and sending nothing.
- **`/api/push/watch` replaces the whole row**, so anything that changes one switch
  must send the other two back as they are. Both the game page and the notifications
  page read the current row first and post all three; there is a test that catches a
  switch sending only itself.
- **`/notifications` is where they are managed** (`notifications_body()`), reached
  from the bell. Every game being followed, with its four switches, plus a test
  button. It is `noindex`: it is one person's own settings and is empty until the
  browser fills it in.
  - **Its prose said "three" over a list of four for a day** (fixed 17 Nov 2026):
    "What the three mean" headed four bullets, and "turning all three off" sat under
    four switches. Updates was added as a fourth switch and the words around it were
    not. Anything that counts the switches in prose has to move when `KINDS` does -
    there are two such phrases on this page and nothing enforces them.
- **The game page's own control is deliberately bare**: a line, three switches, and a
  link to the page. It had grown to a paragraph of explanation around a button, and
  the explanation belongs on the page that exists for it. Measured at 68 characters of
  wording, and there is a test that fails if it grows past about 110.
- **`PUSH_JS` drives both** rather than being written twice: it looks for `#notif`
  (the game page) or `#notifpage` (the page) and draws whichever it finds. The
  subscribe-this-device flow, the switch handler and the state cache are therefore
  shared and cannot drift apart.
- **The device is subscribed on the first switch anybody presses**, never on load: a
  browser only grants permission in response to a real gesture, and a site that asks
  on arrival is why browsers now bury the prompt. `ensureDevice()` is safe to call
  again - an existing subscription is reused and the server upserts - so no switch has
  to know whether it is the first.

- **Signed-in only, and that is not negotiable.** A push subscription is a permanent
  per-device identifier. Keeping one for a visitor who has not signed in would be
  holding personal data about someone who might be nine. Roblox blocks under-13s from
  authorising outside apps, so everyone who can turn this on is 13+. `worker/push.js`
  enforces it in `handlePush()`, not merely by hiding the button.
- **The notification titles are short, and the short part is the END.** Measured on
  17 Nov 2026 against all 158 real game names: **every single title was over 30
  characters, 99% over 40, and the longest was 81** -
  `"+1 Speed Keyboard Escape | Candy & Chocolate is usually quiet in about 15 minutes"`.
  A phone shows about one line of title, so what got cut was the tail, which is
  exactly where the useful part was: you were left with a game name and no idea why
  your phone had buzzed. The fixed wording is now `"<game>: quiet in 15 min"`,
  `"<game>: event in 15 min"`, `"<game>: new update"`, and `shortName()` caps the name
  at 26 characters with an ellipsis. Worst case went from 81 to 43, and there is a
  test that fails if any title across every real name passes 48. **The cap is how we
  choose what survives** - the phone truncates either way; cutting it ourselves is
  what keeps the ending. The detail stays in the body, which phones show when a
  notification is opened.
- **Tapping a notification lands on the game it is about**, through `data.url` in
  `docs/sw.js`, which also re-uses an already-open tab rather than piling up windows.
  The **test** notification is the exception and goes to `/notifications`: it is not
  about a game, and since it is the only one anybody can set off on purpose it was
  the only one whose landing place ever got noticed. It used to go to the homepage.
- **`worker/push.js`** serves `/api/push/state|subscribe|unsubscribe|watch|test` and
  exports `runPushCron()`. `worker/index.js` calls `handlePush()` and has a
  `scheduled()` handler; `wrangler.jsonc` runs it every ten minutes. **`CRON_MINUTES`
  in `push.js` must stay level with that cron**: the send window is the person's lead
  time *plus one interval*, so a late run still fires, and if the two disagree a
  notification is sent twice or skipped.
- **Two standards, both implemented by hand with WebCrypto**, because Node's
  `web-push` package does not run on Workers. VAPID (RFC 8292) is an ES256 JWT whose
  `aud` must be the push service's **origin**; WebCrypto's ECDSA signature is already
  the raw `r||s` a JWT wants. Message encryption (RFC 8291, `aes128gcm`) keeps the body
  from Google's and Mozilla's relays: body is
  `salt(16) | record size(4) | key length(1) | our public key(65) | ciphertext`, and the
  plaintext must end in a `0x02` delimiter or browsers reject it. **There is a test
  that plays the browser and decrypts our own output** - run it if you touch
  `encrypt()`, because a browser that cannot decrypt a message simply ignores it and
  nothing anywhere reports an error.
- **`push_sent` is keyed on the DEVICE, not the person,** and that was a bug found by
  testing: keyed on the person, somebody with a phone and a laptop had the phone claim
  the hour and the laptop skip silently, so half their devices never rang. A success
  must also **reset `fails` to 0** - devices are retired after five *consecutive*
  failures, and without the reset one that blipped monthly would be deleted after five
  good months.
- **A failed send takes its `push_sent` claim back** so the next run retries, rather
  than losing the day to one blip. A 404 or 410 means that subscription is dead for
  good and the row is deleted instead of retried for ever.
- **`nextWindow()` and `bestHour()` now both live in `push.js`.** `bestHour()` was in
  `worker/ics.js` and shared with the calendar files; those are gone, so it moved to
  the one place left that asks the question. There are tests for all 27 timezone
  offsets checking that the local hour the message names is really the local hour of
  the moment it was aimed at - get that backwards and every notification is an hour or
  a day out for half the world.
- **`/api/delete-me` deletes the three push tables too** (`worker/auth.js`). The
  Privacy Policy promises it, so the promise has to be true; the deletes are listed
  there rather than in `push.js` because that is the one place that promises to erase
  a person, and a feature added later must not escape it.
- **Apple only allows web push for an installed site.** A visitor in a Safari tab
  cannot subscribe at all, so the site now ships a **web app manifest** and the panel
  explains Share then Add to Home Screen instead of offering a button that cannot
  work. `manifest_json()`, and `app_icon()` draws **PNG** icons with `zlib` - no
  Pillow, same rule as `roblox_api.py`, since the build server installs nothing. They
  are generated rather than checked in so they cannot drift from `logo_svg()`; Android
  draws a notification icon at about 24px and ignores an SVG entirely.
- **`docs/sw.js` deliberately caches nothing.** A service worker serving pages from
  its own copy would hand people yesterday's player counts, which is the one thing
  this site must never do. It only listens for notifications.
- **Set up and live since 16 Nov 2026.** `VAPID_PUBLIC_KEY` and `VAPID_PRIVATE_KEY`
  are in Cloudflare and the three tables exist in D1, so `/api/push/state` answers
  `available:true` and the panel renders. The pair was generated and piped straight
  into `wrangler secret put` through its stdin, so the private key never went through
  a file, a command line or a chat - the same rule the Roblox client secret follows,
  kept by piping rather than by typing at a prompt. The public key is **not** secret:
  it is handed to every browser that subscribes, and `/api/push/state` returns it.
  `worker/make_vapid_keys.mjs` remains for generating a fresh pair by hand.
- **Rotating the VAPID key is not free once people have subscribed.** A browser ties
  its subscription to the `applicationServerKey` it was given, so a new pair silently
  orphans every existing subscription and each person has to turn notifications on
  again. Rotating cost nothing on day one because nobody had subscribed yet.
- **Proven end to end on 16 Nov 2026**: a real notification reached a real Chrome on
  Windows, so the stored private key signs correctly and the whole chain works. The
  first attempt looked like a failure and was not - Google answered **201** and the
  computer simply did not show the notification, which is why the status is now
  recorded (below).
- **"It said it sent one and nothing appeared" is the complaint to expect, and
  `fails` cannot answer it** - it counts failures only, so it stays 0 both when the
  send succeeded and when it was never attempted. `push_subs.last_status` and
  `last_try` are written on every attempt for exactly this: 0 means the message could
  not be built, -1 means the push service was unreachable, anything else is its real
  HTTP status, and **201 is a normal success**. Read it with
  `npx wrangler d1 execute playtime-admin --remote --command "SELECT fails, last_status, last_try FROM push_subs;"`
  before suspecting the code. Accepted sends are logged as well as refused ones.
- **Before suspecting the encryption, cross-check it against the reference.** The
  `web-push` npm package will not run in a Worker but runs fine in Node: have it
  encrypt a message and decrypt that with our own test's browser-side code, then
  compare the byte layout, headers and JWT claims. Done 16 Nov 2026 and they agree
  exactly, which is what ruled the crypto out in minutes.
- **Four switches, and a bell in each section they belong to.** Quiet, Busy, Events
  and Updates, all independent. On a game page they are not a row of switches in one
  card but a **bell per section**: one at the top of the page (a master), one in Plan
  my session, one on the event calendar, and one on the game's updates page. `KINDS`
  in `PUSH_JS` is the single list of them, read by the game page, the notifications
  page and the bells alike, so a fifth would be added in one place.
  - **A bell may carry its own game in `data-s`, and the page need not have one**
    (19 Nov 2026). Until then a bell meant "this page's game": `PT_GAME` said which,
    and `drawBells()` gave up when there was none - so the two pages that list every
    game, which is where somebody actually is when they decide they want telling,
    had nothing to press. `bellSlug(el)` reads the element's own `data-s` and falls
    back to the page's, `bellBtn()` writes it onto the button, and the click handler
    flips that game rather than `slug`. Every bell for the same game redraws
    together, so three rows of the same game's events cannot disagree.
    - **The site-wide event calendar gives every row a bell** (`.evt .evbell`,
      `data-short`), because that is the moment somebody wants it. `data-short` is
      what turns "Remind me before events" into "Remind me": the row above it has
      already said which game and which event.
    - **Plan my session has one under its Quiet/Busy buttons**, pointed at whichever
      game the dropdown is on. It lives OUTSIDE `#out`, which `draw()` rewrites from
      scratch every five minutes, and above the countdown rather than under the
      twelve-hour table - which is most of a screen further down and nowhere near
      the choice it belongs to. `PT.bells` is the redraw hook `PLAN_JS` calls when
      the game changes; nothing else uses it.
    - Both pages load `PUSH_JS` now. Neither has a `#notif` or a `#notifpage`, so
      nothing explains a failure there the way a game page does - the explanations
      stay on the pages built for them.
  - **The Plan my session bell follows the countdown beside it.** That card already has
    a Quiet/Busy chooser, and a bell next to it means "tell me before THIS window", so
    a third opinion of its own would have been one toggle too many in one card.
  - **The top bell is a LINK to the settings, not a switch** (17 Nov 2026). It was a
    master - on turned the quiet one on, off turned all four off - which is a blunt
    thing to put at the top of a page when the four switches it stood for are one tap
    away. It is `masterLink()` now, an `<a>` to `/notifications?game=<slug>`, and it
    still says "Notifications on" or "Notify me" so it reports the state it no longer
    sets. **It carries the game on purpose**: `/notifications` otherwise lists only
    games already followed or saved, so arriving from a game that is neither would
    land on a page that does not mention it, which reads as a broken link. `cameFor()`
    reads the parameter and `listed()` puts that game first, adding a row for it with
    all four off if it has none.
  - **Every bell label comes from `bellLabel()`.** It was written out in three places
    (the signed-out bell, the real one, and the one on an uninstalled Apple device)
    and they had already started to drift.
  - **Three say "before" and one says "about", and that is not a slip.** Quiet, busy
    and events all aim at a moment still to come, so "Remind me before quiet". An
    **update is already done** by the time Roblox reports it - see the fourth switch
    below - so "Remind me about updates" is the only honest wording; "before" would be
    a promise broken every single time one arrived.
  - **Signed out, a bell is a link into sign-in rather than nothing.** It was an
    empty slot until 17 Nov 2026, on the grounds that a control that cannot work
    should not be drawn; a bell is the clearest thing on the page to say what
    signing in is *for*, so it is now drawn as an `<a>` to
    `/auth/login?back=<this page>` and the visitor is returned here afterwards. It
    is never a toggle when signed out: a push subscription is a permanent
    per-device identifier, and keeping one for somebody who has not signed in
    would be holding personal data about someone who might be nine. The one
    explanation in Plan my session stays, since that is the only place with room
    for the 13+ note.
  - **With no keys set, or in a Safari tab on an iPhone, the slots do stay empty.**
    Those are cases where signing in would not help, so there is nothing to offer.
  - **`PUSH_JS` gave up on any page without `#notif` or `#notifpage`**, so the updates
    page - which has neither, only a bell - drew an empty slot until that test learned
    about `[data-bell]`. Caught by testing the real page rather than the game page
    twice.
- **Event notifications** are the third switch: something the creators have put on the
  game's Roblox calendar is about to start. **Updates** is the fourth, and the odd one:
  it looks *backwards*, because a change has already happened by the time Roblox
  reports it. `build_site.py` writes each game's last-changed timestamp into
  `events.json` beside the events, the dedupe key is that timestamp, and a change more
  than **12 hours** old is left alone - builds are six hours apart, so that is the
  staleness allowance with room to spare.
- **Saved games get a row on `/notifications`** with all four switches off, ready to
  turn on: saving a game is already somebody saying they care about it, and making them
  find it again to switch something on was a step with no purpose. The row says
  "saved", so it reads as an offer rather than as something already on.
- **Pressing a switch sends nothing.** It used to fire a sample notification off the
  first one anybody turned on; the "only once" guard was a flag on the state object,
  and `refresh()` replaces that object with a fresh answer from the server moments
  earlier, so the flag was never there and **every** switch sent one. Seeing what a
  notification looks like is what the **Send me a test** button on `/notifications` is
  for, pressed on purpose. There is a test that fails if a switch ever sends one again.
- **The first switch turned on without the site installed says so once**, with a link
  to `/install`. A note beside the switch, not a wall in front of it - outside Apple's
  world installing is an improvement rather than a requirement.
- **On an iPhone or iPad in a tab, pressing a bell opens a popup instead** (`.ipop`,
  `buildPop`/`openPop`/`closePop` in `PUSH_JS`, 17 Nov 2026). Apple allows no web push
  at all until a site is on the home screen, so there the bells used to render as an
  **empty slot**, which reads as the site being broken rather than as one step away
  from working. They are drawn as ordinary bells now and pressing one explains Share
  then Add to Home Screen, with a link to `/install` and its screenshots. It closes on
  the X, on Escape and on a tap outside the box, and **it enables nothing** - there is
  a test that fails if a watch is ever posted from an uninstalled Apple device.
  - **It is Apple-only, and that is deliberate.** Web push works in an ordinary
    browser tab on Android, Windows and Mac with no install at all, and that is the
    proven path - the first real notification reached a real Chrome on Windows. Gating
    those would switch off a working feature, and a browser that never offers an
    install button (Firefox has none on desktop, so `ptInstalled()` can never become
    true there) would be locked out for good with nothing to press. The owner asked
    for a gate everywhere, was shown that trade, and settled on this.
  - **The box is `var(--solid)`, never `var(--card)`.** `--card` is translucent for
    the glass look, which is right for a card on the page and wrong for a popup: the
    heading behind it read straight through the instructions. Caught in a screenshot,
    not in the markup.
  - It is appended to `<body>`, not written inside the header, for the same reason
    `.drawer` and `.sheet` are - `.hdr` has `backdrop-filter`, which would make the
    header the containing block for anything `position:fixed` inside it. `z-index:31`
    puts it above the drawer and the search sheet, which are both 30.
  - It is built once and kept, because `draw()` replaces the bells on every change and
    a popup living inside that markup would be torn down while it was open.
  - **The switches on `/notifications` go through it too.** They were drawn and
    clickable on an iPhone tab and simply threw an error, so the interception sits at
    the top of the delegated click handler and covers the bells, the switches and the
    test button at once.
  - The worker cannot call Roblox, so `build_site.py` writes **`docs/events.json`**
    (`{games: {slug: [{t, s}]}}`, upcoming only, 12 per game) from the `all_events` it
    already collects. Its own small file rather than part of `data.json`, which carries
    a week of player counts per game and is downloaded by visitors on two pages. About
    6KB. Freshness is one build (up to six hours), which is fine for events announced
    days ahead; an event announced *and* starting inside six hours is the one case this
    misses.
  - **The dedupe slot is the event's own start time** (`evt<unix>`), not the hour, so
    two events in the same hour are two notifications and neither silences the other.
    There is a test for exactly that.
  - `claimAndSend()` holds the claim-send-and-tidy bookkeeping that the window path and
    the event path both need, so the two cannot drift.
- **The 10-person cap is gone**: the Roblox app passed review on the morning of
  16 Nov 2026, so anybody can sign in and anybody can have notifications.
- Tests live in the scratchpad, not the repo: crypto round-trip, 27 timezone offsets,
  the cron's decisions against real SQLite, the HTTP routes against `wrangler dev`,
  and the whole UI in a real browser. About 226 checks. **If `wrangler dev` seems to
  ignore `.dev.vars`, look for a stale `workerd`**: `TaskStop` kills wrangler's parent
  but leaves `workerd` holding the port, and the old process then hot-reloads new code
  with its old environment - which looks exactly like the secrets being wrong. Kill
  the whole `wrangler dev` process tree, not just `workerd`, or it respawns.

## Countdowns, and events Google can read
- **`ptCountdowns()` in `SHARED_JS`** drives anything carrying `data-at` (a moment in
  unix seconds): "Next event in 2d 4h 11m" on the event calendar, and "Next update
  expected in ..." on an updates page. It **re-queries every tick** rather than caching
  the elements, because the next-update line does not exist until `PATTERN_JS` has
  worked out when that is.
- **Under an hour it shows seconds; days out it shows days and hours.** That is why it
  looks frozen for a minute at a time, and why the test for it injects a target a
  minute away rather than watching the real one - the first version of that test
  "failed" against perfectly good code for exactly this reason.
- **The next-update countdown is only drawn when an hour is known.** `update_pattern`
  sometimes knows the weekday and not the hour, and "some time on Friday" is not
  something to count seconds down to; saying otherwise would claim a precision the data
  does not have.
- **The quiet-window countdown on a game page keeps its own ticker** and is not part of
  this, because it also has to re-decide *which* hour it is aiming at every five
  minutes.
- **`event_schema()` writes upcoming events as schema.org `Event`**, which is the form
  Google reads for rich results. Roblox events happen inside a game rather than
  anywhere on a map, so they are a `VirtualLocation` pointing at the game and the
  attendance mode says online. Nothing is invented: name, start and end are the
  creators' own, and an event with no end is left without one rather than given a
  guess. `iso_moment()` writes the times, always UTC with the Z.

## Search engines (SEO)
All of this lives in `build_site.py`. Nothing here is a trick: every number a page claims is one it worked out from our own samples, and nothing is hidden from visitors to feed Google something different.

- **`page()` writes the head for every page.** It takes `canon` (this page's one real address), `image` (the picture for Discord/WhatsApp previews), `trail` (breadcrumbs), `schema` (structured data), `noindex` (keep this one page out of Google) and `modified`. **Every new page must pass `canon`,** or `check_seo.py` fails it.
- **Addresses carry no `.html`; files on disk still do.** Cloudflare serves the file `game/doors.html` at `/game/doors` and **307s `/game/doors.html` to it**, so the short form is the one every visitor actually lands on - the page-view table proves it, as every row recorded since launch is `/game/steal-an-egg`, never `/game/steal-an-egg.html`. Until 14 Nov 2026 the links, the canonical tags and all 304 sitemap entries said `.html`, which pointed Google at an address that redirects somewhere else on every page of the site, and left the admin dashboard's per-game reading times looking up a path that could never match. `write()` still takes a file name (`privacy.html`); `canon`, `trail`, `href`, `abs_url()` and the sitemap take an address (`/privacy`).  The regex sweep that did this keyed on the leading slash, since a file path never has one.
  - **The redirect is a 301 now, and it comes from two Cloudflare Redirect Rules
    rather than from Cloudflare's file layer** (20 Nov 2026). The built-in one was a
    **307**, which in Google's language means *temporary* - the old address stays on
    its books and gets re-checked for ever instead of being retired - and that is
    why Search Console was still full of `.html` addresses six days after nothing on
    the site linked to one. **The 307 cannot be changed in this repo**: it is
    hardcoded in the asset layer, and the only `html_handling` value that removes it
    (`none`) also stops `/game/doors` being served from `game/doors.html` at all. A
    Redirect Rule runs *ahead* of the asset layer, which is what makes it the one
    place this can be fixed - the same reason that is the suggested fix for `www`.
  - **Two rules, and the order is load-bearing.** `/index.html` must be caught first
    and sent to `/`, because the general rule strips the last five characters and
    would otherwise point it at `/index`, which is not a page. Then
    `https://playtimestats.com/*.html` to `https://playtimestats.com/${1}`.
  - **Wildcards, not regular expressions, and that is forced by the plan.**
    Cloudflare's own availability table gives Single Redirects regex support on
    Business and Enterprise only - *not* Pro - while wildcards are on every plan
    including Free, which is what this zone is on. Free allows 10 rules and two are
    used. So no rule here may use `regex_replace()`, however much tidier it reads.
  - **An address with a query string still gets the built-in 307**, because the
    wildcard is matched against the whole URL and `/game/doors.html?x=1` does not
    end in `.html`. It lands in the right place and keeps its query, so nothing is
    broken; it is left alone because Google's list is plain addresses and never had
    a query string on it. Closing it would mean a `/*.html*` pattern.
  - Measured after: all ten page types 301, every real page still 200, `/404.html`
    301s to `/404` while a made-up address still gives a real 404, and `/sw.js`,
    `/data.json`, `/games.json`, `/events.json`, both sitemaps, `robots.txt`, the
    icons, `/api/me`, `/admin` and `/auth/login` are all untouched. No chain is
    longer than two hops and none loops.
- **`lastmod` is each page's OWN date, and must never be the newest player count
  again** (1 Dec 2026). Every game sub-page used `iso_day(a["last"])` - the newest
  reading, always minutes old - so the sitemap told Google that **1,166 of its
  1,185 pages had changed today, on every one of the four daily builds**. A
  `lastmod` nobody can rely on is one Google learns to ignore, and 1,185 pages all
  moving at once reads as churn rather than as a site being looked after.
  - A **game page and a questions page keep the reading date**, because that one is
    defensible: their averages, trend and verdict really are recomputed daily.
  - The other three are dated from what they are actually made of, which we already
    fetch: `events` from the latest `createdUtc` among the game's events, `updates`
    from the later of `createdUtc` and `start` across events that have **already
    started** (that page gains a row when an update starts as much as when it is
    announced), `passes` from the latest `created` among the game passes.
  - **`content_day()` takes a FLOOR and it is not padding.** Natural Disaster
    Survival's game passes were made in 2017, so the first run dated that page
    `2017-06-16` - a page first built in November 2026. That is the same untruth as
    stamping everything with today, pointing the other way, and it invites Google to
    treat a current page as ancient. The floor is the game's first reading, which is
    when the page could first have existed.
  - **Privacy and Terms carry `POLICY_DATE`**, parsed by `policy_day()` rather than
    typed a second time, and written into the pages as well so the page and the
    sitemap cannot disagree. **About keeps today** - it states counts computed from
    the data, so it really does move daily.
  - **`changefreq` is gone.** It said "daily" on every page including the Terms of
    Service, which was the same untruth, and Google has ignored the field for years,
    so dropping it beats inventing a per-page value. `priority` stays: also ignored,
    but at least not a claim about the world.
  - Measured on a full preview build off real data: 5 distinct dates became 33,
    nothing before collection started and nothing in the future, and every page's
    `article:modified_time` matches its sitemap entry.
- **Three separate switches decide what Google sees**: `NOINDEX` for the whole site while designing, `noindex=True` for one page, and `sitemap.xml` for the list we actually ask Google to look at. `index_ok(card)` is the gate: a game needs 3+ days of history and to have been seen in 48+ of the week's 168 hours. Below that it keeps its page (it still works and is still linked) but is noindexed and left out of the sitemap, so the site never fills up with "too new to say" pages.
- **The facts are in the HTML, not only in the charts.** Everything from `DAYS` down to `game_schema()` in the "page sections" part of `build_site.py` writes a game's numbers out as text: the opening paragraph, `facts_html`, `short_answer`, `hours_table_html` (all 168 hours as a real table, inside a `<details>`), `history_html` (the day-by-day player count history) and `faq_html`. The charts, the heatmap and the countdown are still drawn by the browser, because only the browser knows the visitor's timezone. **Anything the builder writes is in UTC and says so**; the browser replaces `#best` and `#quiet` with the same fact on the reader's own clock.
- **Every answer on a questions page links to the part of the game page that
  shows it**, since the questions became a page of their own on 17 Nov 2026 and the
  charts stayed behind. `links` in `faq_html` maps a question to its address: the
  key numbers, the day-by-day history graph, the hourly graph, the 45-day trend
  under "Is it dead?", or the updates page. Visits has none, because nothing on the
  site shows more than the answer already does.
  - **The link is in the HTML only, never in the plain answer.** The same answers
    are handed to Google as `FAQPage` text, and link words in there would arrive as
    stray sentences. That is what `more(q)` is for.
  - **Only a card that exists is linked**, the rule `jump_html()` follows. The
    history card is dropped below three days of readings, so its links fall back to
    the key numbers rather than naming an id that is not on the page.
  - **Say "the game page", not "this page".** The best-time answer went on saying
    "the charts on this page show those times on your own clock" after the split,
    on a page with no charts on it - the same trap as the homepage advertising the
    deleted calendar reminders. Deleting or moving a section means searching the
    prose for it.
  - **An answer may only answer the question above it.** "Do people still play X?"
    opens "Yes" with a live count and then used to paste on the whole of
    `verdict()`, whose own first word answers "Is X dead?" - so 42 of the 140 live
    pages said "Yes. 263,503 people were playing Adopt Me... **No.** It is picking
    up a little." `verdict()` returns a fourth item now, the same sentence without
    its leading yes or no, and the questions page takes that one. The card on the
    game page still takes `[2]`, where "No." is the answer to the question it
    really asks. Both halves are written out in `verdict()` rather than cut apart
    by a regex at the other end, so rewording one cannot quietly stop the other
    working - and anything unpacking `verdict()` takes four values.
- **Estimate vs observation.** "Typical"/"about"/"average" is an average of our samples. "Highest seen"/"recorded" is a single reading we really took. Never blur the two, and never add a rating or review to the structured data: we do not collect either.
- **Structured data** is `jsonld()`: `VideoGame` + `Dataset` + `FAQPage` + `BreadcrumbList` on game pages, `ItemList` on the ranked lists, `WebSite` on the homepage, `Dataset` on `/busiest-hours.html`. **Both `Dataset` blocks carry `license`, pointing at our own `/terms`** - Search Console warned "Missing field license" on 14 Nov 2026 (non-critical) once it had crawled three pages. It is deliberately not an open licence such as CC BY: Terms says personal use and asks people not to copy the site wholesale, and publishing a licence that contradicts our own terms would be worse than the warning. **If the numbers are ever meant to be reusable, change both `Dataset` blocks and the "Using the site" section of Terms together**, and move `POLICY_DATE`.
- **`clean_name()` and `name_slugs()`**: Roblox creators rename games for every holiday (`[HALLOWEEN PT 3] Grand Piece Online`). The site uses the **core name** for headings, titles and addresses, so `/game/grand-piece-online.html` survives the rename instead of being pruned and rebuilt under a new address every few weeks, losing its links and its standing in Google. Square brackets and emoji are stripped; round brackets are left alone because they are often part of the real name. Ties are broken with the universe id so an address never changes build to build. `c["name"]` is the tidy name, `c["full"]` is what Roblox calls it today, and the game page says so in its opening paragraph.
  - **A name in another script falls back to the universe id, never to a shared
    word** (20 Nov 2026). `slug()` used to return the literal `"game"` when a name
    left no ASCII behind, so the one Arabic-named game on the site was published at
    `/game/game`, with `/passes/game` and `/questions/game` beside it. That is not
    just an address nobody would click: it is **one shared address**, taken by
    whichever such game sorts first, so adding a second non-Latin name would have
    moved a live page to `game-<uid>` and `prune()` would have deleted the old one -
    the exact failure this function exists to prevent. The fallback is
    `f"game-{uid}"`, passed in by `name_slugs()`, which is the only caller that
    knows the id. The other caller is the category pages, whose names come from
    Roblox's own genre list and are always plain English.
  - **Accents are folded before the address is built**, so a future `Pokemon` is
    `pokemon` rather than `pok-mon`. `unicodedata.normalize("NFKD", ...)` splits an
    accented letter into the letter plus its mark and the marks are dropped - stdlib,
    so the build server still installs nothing, the same rule `roblox_api.py` follows.
    It reaches Latin text only; another script has no ASCII to fall back to, which is
    what the id fallback above is for. Checked against all 168 live names when it went
    in: **no existing address moved.**
- **`/busiest-hours.html`** (`busy_page()`) answers "when is Roblox busiest?" across every game at once. Each game counts as a share of its own peak hour, so one huge game cannot drown out forty small ones. It is linked from the footer, the homepage and every game page, not from `TABS`, which is already full.
- **`sitemap.xml`** is the real sitemap, with `lastmod` per page. `sitemap.txt` is still written so an address already given to Google keeps working. **Sitemaps need full web addresses**, so they are useless until `DOMAIN` is set; the build prints a warning when it is empty.
- **`docs/404.html`** is a real page, and `worker/index.js` hands it back with a 404 status through the `ASSETS` binding in `wrangler.jsonc`. Do **not** set `not_found_handling` in `wrangler.jsonc`: Cloudflare would then answer every unmatched address itself and the worker would never run, breaking `/admin`, `/api/*` and sign-in.
- **`check_seo.py`** skips `/admin` and `/api/*`, because the worker answers those and there is no file to find. It reads a built folder and reports broken links, missing or duplicated titles and descriptions, a canonical that points at the wrong page, skipped heading levels, pictures with no alt text, structured data that is not valid JSON, and sitemap entries that do not exist. `python check_seo.py preview` after a preview build, `python check_seo.py docs` after a real one. The build workflow runs it and prints the report, but never fails the build on it.

## The December 2026 redesign (live 4 Dec 2026)
Built by a director session splitting the work across five agents, each in its own
git worktree with its own `sitegen/feat_<name>.py` part, then merged. **New CSS and
browser JS for these features lives in those files** (`GRAPH_CSS`, `COMPARE_CSS`,
`BUSY_CSS`, `CAL_CSS`, `MENU_CSS`, `CONSENT_CSS`, all written into every page head by
`page()`), so later work on one feature does not collide with another.

- **Every graph has a left scale with round ticks and faint grid lines**
  (`feat_graphs.py`). The labels are HTML laid over the SVG so they stay ~12px on a
  phone. `dayGraph` draws its scale in a 72-unit left gutter, and **the x position of
  point i lives in one place, `gX()` in `SHARED_JS`** - `graphCursor`, the
  /busiest-hours day buttons and the week graph all read it, so change it there or
  the crosshair floats off the dots. `dayGraph` takes any number of points (24 hours
  or 7 days). The owner tried, then asked to remove, a dotted line to the latest
  value: do not bring it back. The history and "Is X dead?" charts start at 0 unless
  that would flatten them, and then say where they start.
- **/compare is two lines, not bars** (`opt.more` on `dayGraph`/`graphCursor`), each
  game as a share of its own busiest hour, which the page says in words.
- **/busiest-hours is interactive**: heatmap squares answer and open their day, a
  day graph with Mon-Sun buttons, and hour-of-day and day-of-week as dot graphs. The
  old tables are folded under "See the numbers" for search engines.
- **/events and /game-updates are month calendars with a game search**
  (`feat_calendar.py`, one shared implementation). Days are the visitor's own
  timezone. Events show on the day they START (about 100 run on any day); updates
  come from `/update-days.json`, fetched only on /game-updates. `?game=<slug>` opens a
  calendar filtered. The full lists stay in the HTML for Google and no-JS visitors.
- **/roblox-updates is merged into /game-updates** ("This week" first). The worker
  301s `/roblox-updates` to `/game-updates#this-week`, and the build deletes the old
  file because a file in `docs/` is served before the worker runs.
- **The panel menu is grouped with icons** (`MENU_GROUPS` in `feat_menu.py` replaced
  `PANEL_MORE`; notes above that mention `PANEL_MORE` are history).
- **/contact is the contact page**, linked in the footer next to About. The email
  left the foot of every page and About (`foot_contact()` is now unused); the
  Privacy Policy keeps its own Contact heading on purpose.
- **/embed is on the test copy only** - see the badges notes under Files.

### Google Analytics (automatic, except opt-in in the UK/EEA/Switzerland)
The owner chose on 4 Dec 2026 to add Google Tag Manager container `GTM-542NHRGP`,
after being shown that it breaks the old promise of no cookies for signed-out
visitors. It was done so the promise is replaced by an honest one, not quietly broken:
- **Changed 10 Dec 2026, owner's call ("my site isn't targeted to kids")**, after
  being told the FTC judges a site's audience by its subject and visitors rather than
  by what the owner says. Outside the UK, the EEA and Switzerland the tag loads with
  no box; inside them nothing loads until the visitor presses Allow. `GET /api/geo`
  in `worker/index.js` answers `{ask}` from `request.cf.country` against `ASK_FIRST`
  and stores nothing; an unknown country, a failed check or one slower than 4s means
  "ask". **Do not drop the box for the UK/EEA** - their law needs consent first. It
  was opt-in for everyone from 4 to 10 Dec 2026.
- The answer is `pt_consent` in localStorage and is never sent to us. **Cookie
  settings** in the footer reopens the box; no after yes deletes `_ga` cookies.
- Never loaded for `navigator.webdriver` or in a preview build
  (`PT_CONSENT_TEST=1` turns it on in a preview for testing).
- **The Privacy Policy section "Google Analytics" (`#analytics`) describes this;
  `POLICY_DATE` moved to 10 Dec 2026.** Changing what loads means changing that
  section and the date together.
- The Analytics tag itself is configured inside Tag Manager by the owner, not here.
- Our own `views`/`dwell` counting is unchanged and still cookie-free.

## SEO recovery round (8 Dec 2026)
Four audit agents, then four build agents, then one merge. Evidence: the owner's
Search Console export for the 28 days to ~5 Dec (199 clicks, 23,193 impressions):
updates pages 10,459 impressions / 95 clicks, game 8,974 / 66, events 848 / 13,
passes 707 / 7, **questions 538 / 1**. "When is the next <game> update / what time"
searches: ~1,024 impressions at position 6-8 and **zero clicks**.
- **Index hygiene** (`c["index_side"]` in `build_site.py` decides each side page's
  noindex AND its sitemap entry, so they cannot disagree): every `/questions/` page
  is noindex; an events page is indexable only with an upcoming event and
  `EVENTS_MIN_OWN` (80) words of creators' text; a passes page needs `PASSES_MIN` (3)
  passes and `PASSES_MIN_OWN` (100) creator words. Sitemap 1,430 -> 808. Game and
  updates pages untouched. The thresholds were chosen from word counts, not proven.
- **A single page left out of Google is `noindex,follow`** (`robots_meta()`), so it
  still passes its links on. Only the whole-site `NOINDEX` switch is nofollow.
- Questions titles are "Is <Game> Dead? Is It Still Popular?" and depend on the name
  only - they used to change whenever the optional visits fetch failed.
- `event_schema()` marks only bounded events (an end, at most 7 days).
- **Updates pages open with "When is the next <Game> update?"** (`next_update_card()`
  in `updates_events.py`): an announced event first, else the latest update and the
  rhythm, always "expected", never promised. Titles lead with "Update Log". Each past
  update says how players compared with the same 24 hours a week before - correlation
  wording, needs 12+ hours seen in both; a summary only at 5+ measurable updates.
- **Game pages carry per-game habits compared with the median game**
  (`day_habits()`/`site_habit()` in `stats.py`): weekend boost, day-to-day change,
  time of day, swing. 21+ whole days required. They rely on `analyze()` having run for
  every game before any page is written. Rank wording is "of N ranked games".
- **Phone tables**: `fit_tables()` in `layout.py` stacks only the tables that
  measured badly (/records jumps, /plan) and left-aligns sentence columns.
- /compare and /plan default to the visitor's recent games (`pt_recent`), else the
  most played, instead of the first two alphabetically.
- **Judge it on Search Console from about four weeks after it goes live**, and on the
  Pages report: questions pages leaving the index is the intended effect.

## Overview pages answer first (1 Jan 2027)
The admin analytics showed people (many from chatgpt.com) landing on the overview
pages, not on game pages, and those pages opened on a calendar or a grid with no
sentence and nothing to click.
- **`month_answer()`** (`sitegen/monthly.py`) opens every month page and the
  `/most-popular` hub with a dated sentence: number one, the next two, the biggest
  climbers (1,000+ typical players in both months and +10%), last month's number one
  if different, then links to the top games' update logs (indexable ones only).
- **`biggest_updated_html()`** and **`biggest_events_html()`**
  (`sitegen/updates_events.py`) put the most played games that updated this week /
  have an event running as tiles at the top of `/game-updates` and `/events`, four
  on a phone like `#latestupd`.
- Every number was already on the page; these only say it first.

## IndexNow, and update logs that answer first (1 Jan 2027)
ChatGPT is the biggest source of real visitors (~64% of GA visits, China's bots
excluded) and ChatGPT's search leans on Bing. The owner added the site to Bing
Webmaster Tools (imported from Search Console) the same day.
- **`indexnow.py`** runs in `build.yml`: `diff` before the commit (HEAD still holds
  the old sitemap) lists sitemap addresses whose `lastmod` changed or that are new;
  `send` after the push, with a 60s wait for Cloudflare, POSTs them to
  api.indexnow.org. Only the live domain's addresses, never a preview's. **It always
  exits 0** and the send step is `continue-on-error`, because a missed ping costs
  nothing. It relies on `lastmod` being honest - if that ever goes back to "today"
  on every page, this would spam every page four times a day.
- **`INDEXNOW_KEY`** in `settings.py` is public by design; the build writes it to
  `/<key>.txt` (top level, so `prune()` leaves it). `staging.yml` does not ping.
- **`upd_lede()`** (`build_site.py`) replaced the identical line under every updates
  page heading with a dated answer: latest update and date with the year, then the
  announced next one (a fact) or the rhythm's guess (called a guess), then how many
  are listed. It uses the same `nxt` as `next_update_card()`, so the two agree.
- **Share buttons** (`SHARE_BTN` in `helpers.py`, script at the end of `CHROME_JS`)
  on every game page and side page (beside Save), every monthly ranking and every
  weekly recap. They share the page's canonical address: the share sheet on a touch
  screen, otherwise the address is copied and the button says "Link copied". Bound
  by delegation on `[data-share]`. Nothing is recorded - no counter, no third-party
  share widget, which would load trackers on a site read by children.

## Week share pictures (1 Jan 2027)
`sitegen/share_image.py` draws a 1200x630 PNG per week page (`/img/week/<YYYY>-wNN.png`)
as its `og:image`, and `/this-week` uses the current week's: the top five games with
their own icons, rank and typical players. No Pillow: text comes from
`brand/font/glyphs.json` (Nunito, OFL, pre-rendered coverage masks at three sizes,
ASCII plus a few marks), icons from `roblox_api.fetch_png_icons()` (150x150 PNG).
- **A finished week's picture is drawn once after the week ends and then kept.**
  `week_images()` looks for the `WEEK_FINAL` note inside the PNG, not just for the
  file: the file is already there on Monday, still saying "this week, so far". So to change the design for old weeks,
  delete `docs/img/week/` and rebuild. The current week is redrawn every build.
- It says "typical players", never live. A week with no ranking yet shows last week,
  titled "Roblox last week"; a drawing failure leaves the plain `/og.png`.

## The November 2026 core update
**Google's November 2026 core update began on 10 Nov and Google confirmed it
complete on 24 Nov 2026. This site's search traffic collapsed on the same day.**
Diagnosed 1 Dec 2026 after the owner confirmed Search Console showed no manual
action and no security issue.

      date      impressions  clicks  avg position
      20 Nov          5,012      33           7.3   <- peak
      23 Nov          2,573      21           7.5
      24 Nov            342       1           9.1   <- rollout completes
      25 Nov             13       0           5.2
      29 Nov             48       0          15.3

- **It is a demotion, not a deindexing, and the difference matters.** The pages are
  still indexed and still being shown - 13 to 48 impressions a day - at position
  15-19 instead of 7. If something were technically broken, impressions would be
  zero. Core updates routinely land their biggest moves in the final days of a
  rollout.
- **Ruled out, by measuring rather than reasoning**, and worth not re-doing:
  `robots.txt` allows everything; every page answers 200 with `index,follow`;
  canonicals are right; the sitemap serves; **Googlebot is served normally with no
  Cloudflare challenge** (requested with its user agent - this was the prime
  suspect); and all 1,185 indexable pages have a **distinct title and a distinct
  description**, zero duplicates.
- **The `site-upgrade` merge is NOT the cause**, though it is how we found that it
  reached `main` on 23 Nov 16:56 despite the note saying it needed asking for by
  name. The slide starts **21 Nov**, three days earlier, and that merge made pages
  longer and fixed invented claims.
- **Republishing creators' text is not the problem either.** On an updates page the
  creators' own words are a median **15%** of it; only 33 of 267 are half or more.
- **What was done about it**: `discover.py` paused (above) and `lastmod` made honest
  (under Search engines). Both reduce what a core update punishes and are worth
  keeping whether or not rankings return.
- **Google's own guidance is to wait a full week after completion before judging**,
  which was 1 Dec. The stored figures run three days behind, so recovery would show
  around 4-5 Dec. One source reported a December 2026 core update already
  announced, unconfirmed - so movement in the following weeks may not mean what it
  appears to.
- **Correlation, not proof.** The date match is very strong and every alternative
  above was eliminated, but it remains correlation.

## The site upgrade (branch `site-upgrade`, on the dev copy, NOT live)
Everything in this section is on the `staging` branch and therefore on
**https://staging-playtimes.lbaker12022008.workers.dev** only. The owner said
"upload to dev site until i say go live" on 23 Nov 2026 and then "wait for live"
when offered one fix early, so **nothing here may be merged to `main` without
being asked for by name.**

### The week grid has a game's own rise and fall divided out of it
`analyze()`'s `week` used to be the plain average of every reading ever taken at
that hour. That silently mixes the rhythm of a week, which is what the grid is
for, with the game's own growth or collapse, which is not.

- **Measured across 148 games on 23 Nov 2026**: 106 grids were within 20% of the
  game as it is now, 19 were out by half or more, and **The Hollow** - which fell
  from 96,000 players a day to 286 in the three weeks we had watched it - had a
  grid **43 times** its real size. Its page said *"Busiest: Saturday around 5 PM,
  about 134,407 players"* of a game with about 200 people in it. It says 647 now.
- Each reading is divided by the game's level at the time, hours are averaged as
  ratios, and the ratios are scaled back up by `avg7`.
- **The level is a SEVEN-DAY centred mean and the seven is load-bearing.** A level
  taken from each day alone divides out Saturday being busier than Tuesday, which
  is real and is one of the things people come here for. That was not a guess - it
  was tried, and it scored *worse than doing nothing*.
- **`HALF_LIFE = 14`**: a reading a fortnight old counts half as much.
- **Chosen by backtest, and the backtest is the thing to re-run before changing
  any of it.** Hold back the last 7 days of every game, build the grid from what
  came before, score each hour against what really happened:

      plain average (what main still ships)  median 18.9%   worst tenth 120.1%
      recency-weighted average               median 18.2%   worst tenth 113.9%
      trend divided out                      median 16.3%   worst tenth  88.4%
      trend divided out, plus recency        median 15.9%   worst tenth  87.2%
      the day's own mean as the level        median 29.5%   worst tenth 107.7%
      a blend of day and centred mean        median 20.4%   worst tenth  97.0%

- **Nothing observed is touched**, and there is an assertion for it: `peak`,
  `daily`, `peaks`, `low7`, `high7` and the coverage count are identical before
  and after on all 148 games. The estimate and the observation stay apart.
- Games whose grid was already current moved by at most 7.2%, typically 2.5%.
- **Everything downstream shares the one grid** - the heatmap, the hourly graph,
  `levels_string()` for the homepage filter, `data.json` for Compare and Plan, and
  `week_facts()`. Checked after the change: the game page, `data.json` and the
  homepage's 168-digit string agree on all 168 hours.
- **What it does NOT fix, and cannot**: a game whose weekly spike is collapsing.
  `+1 Speed Keyboard Escape` ran a Saturday 6 PM event at 1.25M, then 920k, then
  258k; any average of three points spanning a 5x decline overstates the next one.
  Extrapolating the trend would fix it and is exactly the thing this site does not
  do. It is one game, and the page is still far closer than it was.

### Roblox events come back OLDEST FIRST, and we were dropping the newest
`fetch_events()` asked for the default page size (about 22) and gave up after six
pages, so a game with more than about 130 events kept its oldest and **silently
lost its newest**. `EVENT_API` now carries `limit=100`, which fetches the lot in
two pages, and the cache key moved to `events3`.

- **Adopt Me had 187 public events and we were holding 147**, missing every one
  since late July. Its Events page was **empty**, `events.json` had nothing for it
  so no event notification could ever fire, the changelog claimed "all 147" of a
  longer list, and `update_pattern` was predicting from three-month-old dates.
  Grow a Garden was 11 events from the same cliff.
- **The rest of `roblox_api.py` was swept for the same fault and is clean.** A
  batch of 50 universe ids comes back 50 for icons, banners, games meta, votes and
  PNG icons; the one short answer was the known phantom `id 0`, which `build_site`
  drops anyway. No game has more than 50 game passes against a ceiling of ten
  pages of 100.

### Thin pages: measured, and mostly fixed by writing rather than hiding
Measured with the chrome stripped out, 23 Nov 2026: game pages median 1,193 words,
questions 619, updates 591, **passes 260 with 104 under 300**, **events 128 with
81 under 300**, and **`/plan` 79 words**, the thinnest indexed page on the site.

- **The 22 Nov decision not to drop low-word-count sub-pages from the sitemap was
  honoured.** That decision was taken with Search Console figures showing the
  `/updates/` pages are the ones winning. Those figures were not available in this
  branch, so the answer was to make the pages say more, not to hide them.
- **`/plan` went from 79 words to 612**: a card saying where the numbers come from,
  that quiet means each game against itself, that the clock is the reader's own and
  never stored, and that it is a guess not a timetable; then the quietest and
  busiest hour of the 24 biggest games in UTC, written before any script runs, each
  row linking to that game.
- **Events pages gained `event_habits()`** - how often the creators run an event,
  how long each lasts, how much warning they give, which kind Roblox calls them.
  All from dates we already fetch, none of it on the updates page. 65 of 83 pages
  carry it; median 128 to 206 words. **A Roblox "event" is not an hour-long party:
  the median one runs six and a half days.**
- **Category pages gained `category_rhythm()`**, and the comparison against the
  site as a whole is the point: "busiest Saturday at 5 PM" is nearly the same
  sentence on every category, while "these games fill up 4 hours earlier than
  Roblox as a whole" is worth reading. Shooters and simulation games do exactly
  that. Three games minimum - two games averaged is not the habit of a kind of
  game. `share_week()` is pulled out of `busy_page()` and both call it, so the
  site-wide page and the category pages cannot drift.
- **The only thing noindexed was 23 identical pages.** A game with no game passes
  gets a "What costs money" page of three sentences, and those three sentences are
  the same on all 23 but for the name. `c["no_passes"]` follows `c["no_updates"]`
  exactly: the page stays on the site and in the tabs, because "nothing to buy
  here" is a real answer for a parent, but it leaves the sitemap. 687 to 664.
- **Short is not the same as empty**, and the line is drawn there. A page whose
  list is empty is a near-duplicate of every other empty one; a page that is merely
  brief may still be the page somebody searched for.

### The updates pages, which are the ones bringing the traffic
- **Every past update opens to what the creators wrote.** 87% of the site's 2,913
  past updates carry a real description, median 143 characters, and only the newest
  six were ever shown. The in-order table is now `<ol class="chg">` of `<details>`.
  Roblox's own `eventCategories` label rides on each row, which is what makes a
  long list readable: Adopt Me's are 97 Festivals and 44 New content.
- **There is ONE list now, not two.** The page used to open with "Latest <game>
  updates", the newest six in full, above a list that then repeated them. The
  newest three of the long list are open on arrival instead.
- **`similar_updates_html()` is at the foot of every one**, six other games ranked
  the way "Similar games" ranks them and filtered to ones that have an update to
  show. Before it, the body of an updates page linked to nothing but the game it
  was already about, on the pages Search Console says people arrive at.
- **Giving a `<summary>` `display:flex` removes the browser's own disclosure
  triangle.** The intro promised a triangle and 147 rows looked like plain text.
  Nothing in the markup showed it; only a screenshot did. It is drawn as two
  rotated borders, the way `.gdesc` and `.howto` do it.

### Measured and deliberately left alone
Three things were suspected, measured, and found not to be problems. They are
written down so the measuring does not have to be repeated.

- **The 7-day trend is NOT biased by when the readings were taken.** It is the
  plain mean of one week's readings against the week before, so an uneven spread
  of readings across the hours could in principle tilt it without the game
  moving. Compared against an hour-balanced version (average each hour first,
  then average the hours) across 140 games: median difference **0.30 percentage
  points**, worst 2.1, and **the sign never flips**. The trend decides the
  Growing and Shrinking pages and the "Is X dead?" verdict, so a flip would be a
  page saying the opposite thing; there are none.
- **The 79KB of CSS inlined into every page is not worth moving to a file.**
  Measured on an emulated phone with a throttled connection and a 4x slower CPU:
  first paint 356-748 ms, LCP 432-1848 ms against Google's 2500 ms limit, on all
  eight page types. An external stylesheet would be cached between pages but
  costs a round trip on the first one, and the first one is where visitors
  arrive from Google. Nothing to win.
- **The week grid is thinly sampled in only 1.4% of its squares.** Across 24,864
  game-squares: 95.7% are drawn from 3 or more readings, median 7 over four
  weeks, 3.0% have none at all (and are drawn as a gap, not a zero). A rule
  requiring 3 readings before a square may be called the busiest or quietest hour
  was tried and changed nothing - the extreme swings are real, not thin cells.
- **`/plan` and `/compare` download `data.json`, which is 164KB raw but 73KB
  gzipped.** That is the whole site's week for 148 games. It does not delay the
  paint, because the page is drawn first and the data fills the tool afterwards.

### Correlation is not cause, and half that table was invented
"Days the player count jumped" matches each flagged day against the creators'
announced events. Measured 23 Nov 2026: of 98 flagged days across the site,
**48 line up with an event and 50 do not**.

- For the 48, "lines up with X" is correlation stated as correlation, which is
  all that can honestly be offered, and it stays.
- For the 50, the page used to say **"no event was listed, so it was probably an
  update or a popular video"**. Nothing in this codebase reads update logs or
  video views, so that was a cause invented out of nothing, on more than half the
  rows, under a column headed "What we think happened".
- It now says the creators announced nothing that day, so we cannot say why, and
  lists an update or a video as possibilities rather than as the answer. The
  column is "What we can tell you".
- **Spike detection itself is sound** and was checked at the same time: 98 days
  across 148 games, median 0 per game and never more than 2, with fast-growing
  games averaging 1.4 flagged days against 0.8 for flat ones - mildly elevated,
  on a sample of five games, which is not enough to call growth a false positive.

### A hidden tool makes everything under it jump
`/plan` hid its whole card until `data.json` arrived. That cost nothing while
there was nothing underneath it, and became **0.70 of cumulative layout shift** -
seven times Google's limit - the moment two cards were added below. The select
and the buttons are plain markup and are drawn immediately now, and `#out` holds
its own height (about 790px on a phone, 770 on a computer, measured at six
widths) so the answer appears into space already reserved for it.

- **The live site measured 0.000**, which is how this was known to be a new fault
  rather than an old one. Measure the live page before blaming yourself, and
  before blaming anybody else.
- Anything else that reveals a block after a fetch has the same shape of bug. The
  test is in the scratchpad: it reports CLS per page and names the elements that
  moved.

### Addresses that come and go, and claims that go stale
- **A game's events page no longer vanishes when its events end.** It existed only
  while something was upcoming, so when the last event finished `prune()` deleted
  it and the address answered 404 - an address that had been in the sitemap.
  **`/events/adopt-me` and `/events/blox-fruits` answer 404 on the live site
  today**, and both are long-running games with years of event history. The page
  now stays for any game that has ever had an event, carrying the "nothing
  planned right now" state and the habits card, with noindex while it is empty.
  137 pages instead of 83. A game that has never had an event still gets none.
- **"About every ten minutes" was the burst, not the day.** Measured across 140
  games and 177,417 gaps: median 10 minutes, mean 21, **2.82 readings an hour**.
  Two thirds of gaps are the three readings inside one run and 31% are over half
  an hour waiting for the next. The claim had been set on the stated grounds that
  "the collector runs every 30 minutes", which the ops measurement later disproved
  (62-76 minutes). Every page says **"about three times an hour"** now.
- **`/trending` said "Every night we compare..."** long after the build went to
  four times a day - and that page's own meta description already said four times
  a day, so it was contradicting itself.
- **`ago()` rounds months now instead of flooring them.** 59 days read as "1 month
  ago" and 89 days as "2 months ago": an error of up to a month that always made
  things look fresher than they were. Capped at 11 so it never says "12 months".
- **`versus_normal()` compares the last reading with a typical moment at that
  hour** - "about 63% busier than a typical Thursday at 1 PM". It says "when we
  took it" and **never "right now"**, because the page is built up to six hours
  before anybody reads it, and it stays silent entirely once `stale_note()` has
  flagged the reading as old rather than arguing with it. Below 15% it says "about
  as busy as usual": a quarter of games sit 15% or more from typical at any
  moment, so the line is not noise, and a 7% gap is not a fact.
- **The internal link graph is clean.** Of 756 built pages exactly one has nothing
  linking to it - `/404`, which is correct. The least-linked real page has three
  inbound links. Worth re-running after adding a kind of page, since an orphan is
  invisible by eye and gets no share of the site's standing.
- **Our prose states no hardcoded counts.** Swept every sentence containing a
  number word, excluding anything inside creators' text: nothing typed in. Five
  pages still say "every 10 minutes" and **all five are Roblox creators' own event
  descriptions** - their words, not ours, and not to be rewritten.

### Checking the branch
`verify_all.sh` in the scratchpad builds the preview and runs everything in one
go, printing a line per check: `check_seo`, the two unit suites, every page type
in a real browser for thrown errors and 404s, sideways scrolling at 320/390/768,
the shareable-comparison journey, the contrast of every element added here in
both themes, and a table of LCP and layout shift on an emulated phone. All seven
pass and no page comes near Google's limits.

- **Tests live in the scratchpad, not the repo**, which is the rule the push and
  reading-age suites already follow. The scratchpad is cleared eventually, so the
  value here is the list of what is worth checking rather than the files.
- **Contrast was measured from what the browser computes**, not read off the
  stylesheet, in both themes. Everything new clears its bar; the two with least
  room are the open changelog title at 4.55:1 and the kind pill at 4.71:1 in dark
  mode, both accent-on-card, so **anything that darkens `--acc` or lightens
  `--card` should be re-measured.**
- **The branch touches six source files and no build output**, so it merges into
  `main` with no conflict: `main` has moved only in `docs/` and `worker/stats.js`
  since the branch point, and nothing here goes near either.

### Smaller things on the branch
- **`swing_text()`** on every game page: "At its busiest there are about 6.3 times
  as many players as at its quietest, so picking your moment makes a big
  difference." 112 of 148 games are 3x or more; 3 barely move all week and are told
  so. It is arithmetic on the two numbers printed directly above it, so it cannot
  disagree with them.
- **The compare page writes `?a=`, `?b=` and `?d=` back to the address.** It read
  them on the way in and never wrote them, so sharing a comparison handed over a
  link to the default pair. `replaceState`, not `pushState`.
- **`tile()` and `grid()` take an optional target and meta line**, defaulting to
  what every other row shows, so the updates row could point at `/updates/` and say
  when each game last changed without a second copy of the markup.
- **`peak_note()`** adds "when a typical moment was about N" to the all-time peak,
  which is what makes The Hollow's 507,606 record legible next to its 286 players.
- **`stale_note()`** says when the newest reading is over six hours old, and
  `facts_html` admits when fewer than 168 hours of the week have been seen.
- **Duplicate readings are refused** - `samples` has a UNIQUE index on
  `(universe_id, ts)` and all three writers use `INSERT OR IGNORE`.
- **A day still in progress is left out of the day-by-day figures** (`DAY_HOURS_MIN
  = 18`), which was dragging the last point of every history chart down.

## Files
- **Batch of 2 Dec 2026 (owner's growth project), worth knowing before touching
  these again:**
  - **The trend and the typical count average DAYS, not readings** (`analyze()` in
    `sitegen/stats.py`). The collector's rate is uneven (30 Nov: 6 readings; 2 Dec:
    104), and a plain mean of readings let that timetable decide the trend. Each UTC
    day now counts once: its 24 hourly means, with missed hours filled from the week
    grid's shape. Simulated against the clean fortnight with realistic stalls, this
    halved wrong-direction trends (10.2% to 5.3%); dropping part-days was the worst
    option (21%), so **do not reintroduce `DAY_HOURS_MIN` there**. A trend needs 24
    read hours on each side. Observations are untouched, asserted on every game.
  - **`seo_title()` drops the brand before the meaning**: each headline is tried with
    " | PlayTime" and then without it, before a shorter headline is tried. It used to
    leave 273 of 277 questions pages titled "<game> Questions". Questions titles come
    from `questions_titles()` and only name answers the page really gives.
  - **`/game-updates` is the hub linking every indexable updates page**, newest
    first. Not `/updates`, because that would share an address with the `updates/`
    folder. It must keep listing exactly the updates pages left indexable - the rule
    sits next to the updates page's own `noindex`.
  - **Bell slots reserve their space** through `[data-bell]:empty::before`, an
    invisible copy of the signed-out bell, because `/api/push/state` fills them late
    and that made /events rows and the game-page button row jump. Its `content` words
    copy `bellLabel()` in `PUSH_JS`: **change a bell label and the CSS changes too**.
  - **/compare draws its controls in the HTML** and reserves the answer's height, as
    `/plan` does; CLS went from 0.565 to 0.016 on a phone.
  - **Rank on game pages**: "#N of M Roblox games we track", only for games with 7+
    days that pass `index_ok()`; a category rank only where 5+ ranked games share it.
    **Records** (busiest whole day, best 7 back-to-back whole days) only from 28 whole
    days (`RECORD_DAYS`) - before that the record nearly always lands in a game's
    first week. A best week below this week's typical figure is not printed.
  - **Monthly rankings**: `/most-popular` (hub) and `/most-popular-roblox-games/YYYY-MM`,
    both permanent addresses, in `sitegen/monthly.py`. Whole days only, each day its
    hour-balanced mean; a game is ranked with data on `MONTH_COVER` (75%) of the
    month's finished days - November's games fell either at 28-29 days or at 17 and
    below, and 75% sits in that gap. A month is noindex under `MONTH_MIN_RANKED` (20)
    ranked games, and a finished month that never reached it gets no page.
  - **`/vs/<a>-vs-<b>` pages are hand-picked pairs only** (`VS_PAIRS` in
    `sitegen/versus.py`, at most 15), each built only when both games pass `vs_ok()`.
    **Never generate every pair** - that is a doorway-page pattern Google penalises.
    Judge them on 30 days of Search Console before adding more.
  - **Badges** (`sitegen/badges.py`): `/badge/<slug>.svg` and `/badge/card/<slug>.svg`
    for every game that passes `index_ok()`, handed out by `/embed`. They show the
    7-day TYPICAL figure and must never say live or right now - a count pasted on
    someone else's site reads as live, and a typical figure stays true for hours. No
    tracking. SVGs stay out of the sitemap; `prune()` covers both folders and `.svg`.
    - **`/embed` is on the TEST COPY only** (3 Dec 2026, owner's call: it is
      something to hand to partner sites, not a page for every visitor). `DEV` in
      `settings.py` is true only when `staging.yml` sets `PT_DEV=1`; without it the
      build writes no `/embed`, no footer or game-page link, no sitemap entry, and
      deletes a leftover `embed.html`. **The badge SVGs are still built on the live
      site on purpose** - the code handed out points at
      `playtimestats.com/badge/...`, so stopping them would break every partner's
      badge. Hand partners the code from the test copy's `/embed`.
    - **Where a badge picture cannot go** (3 Dec 2026): Fandom wikis refuse pictures
      from other sites, Discord does not draw SVG, and YouTube, X and Roblox game
      descriptions take text only. `/embed` used to label its boxes "fan wikis" and
      "Discord-style text", so following them gave nothing. It now has a fifth box,
      **Just a link**, to the game page (Discord makes that a preview card from the
      page's `og:image`), and a section saying which places need it. `EMBED_JS`'s
      `codes` array must stay in the same order as `embed_snippets()`.
  - **Every game side page loads `PUSH_JS`** (3 Dec 2026). All five tabs carry a
    `data-bell="all"` "Notify me" slot in the button row, and Costs and Questions
    loaded no script to fill it, so the slot sat empty at its reserved width and Save
    floated a button's width from Play. `bell_tail` in `build_site.py` gives both
    pages `PT_GAME` and `PUSH_JS`; measured after, Save sits in the same place on all
    four side pages at 1280 and 390px. A new side page with that row needs it too.
  - **Weekly recap** (`sitegen/weekly.py`): `/this-week` and permanent
    `/roblox-week/<YYYY>-w<WW>` pages. Coverage is counted against the days actually
    collected (counted against all 7, the 30 Nov-1 Dec outage would have left week
    49 unrankable for ever); climbers and fallers compare the same weekdays, need
    1,000+ typical players in both weeks and a 10% move. **The archive is never
    pruned** - shared links must not turn into 404s; a thin week goes noindex.
  - **Navigation**: the panel's extra links are `PANEL_MORE` and the footer's columns
    `FOOT_COLS`, both in `layout.py`. **`games.json` is `{g: games, p: pages}`** so
    search finds hubs and vs pages too - **anything reading it must take `.g`**; the
    `/notifications` list did not, and would have lost its game names.
  - **The on-page banner is 256x144** (address rewritten in `banner_html`) and the
    768x432 one stays as `og:image`. Identical once blurred; phone LCP 2.10s to 1.83s.
    The Roblox image preconnect has no `crossorigin`, because the pictures are plain
    `<img>` loads and a CORS preconnect warms a connection none of them uses.
  - **`/records`** (`sitegen/records.py`) is observations only - "the highest we have
    recorded among the games we track", never Roblox's records - and its jumps use the
    updates page's correlation wording. **`/genres`** is the category hub (not
    `/category`, which would clash with the folder). A category page is noindexed under
    3 games or 150 words (`CAT_MIN_GAMES`/`CAT_MIN_WORDS`): Puzzle and Shopping on
    2 Dec 2026. **The panel already scrolls on a 390x844 phone**, so new hubs go in
    `FOOT_COLS`, not `PANEL_MORE`.
  - **Questions pages open with what the game page lacks** (do people still play it,
    visits, likes, release, update rhythm, rank) and its headline numbers come last,
    because Google was leaving questions pages "crawled, not indexed" beside the game
    page they repeated. The FAQPage schema follows the visible order.
  - **The game title's first choice, "<name> Player Count, Peak & Best Time to Play",
    is a CTR test** started 2 Dec 2026 (game pages: 1.13% CTR at position 7). Judge
    it on 28 days of Search Console before changing anything else in that title.
  - **`change30`** (30 days against the 30 before, worked out like the 7-day trend)
    stays empty until each window has 25 days with readings (`CHANGE30_DAYS`) and
    shows nothing at all until then - the first games qualify about 31 Dec 2026.
  - **/compare remembers recent comparisons in `pt_cmp`** (this browser only, never
    sent), recorded after 4 seconds on screen or on leaving, drawn by an inline
    script right after its slot so nothing jumps. Phone tables (620px and under) let
    the last column wrap.
  - **The banner's `fetchpriority` made no measurable difference** to LCP; its
    768x432 size is what makes it the LCP element. A smaller size from
    `roblox_api.py` is the untried lever.
- **`build_site.py` is split across `sitegen/`** (2 Dec 2026), so that two sessions
  or agents can work on different parts of the site at once without overwriting each
  other. Everywhere these notes say "in `build_site.py`", the function or constant now
  lives in one of the `sitegen/*.py` files - `grep -n "def name" sitegen/*.py` finds it.
  `build_site.py` keeps the imports, `main()` and the loader.
  - **The parts are not modules.** `build_site.py` runs each one, in the order of its
    `PARTS` list, into its own namespace, exactly as if the code were still written out
    in one file. So a part uses anything from another part with no import, and an
    editor's "undefined name" underline in a part is expected. A new part has to be
    added to `PARTS`. `settings.py` holds the constants these notes call "settings at
    the top" (`MIN_SAMPLES`, `NOINDEX`, `ADS`, `DOMAIN`, `POLICY_DATE`...).
  - Parts: `settings`, `style` (palettes + CSS), `head` (robots, canonical, JSON-LD,
    logo), `app_files` (icons, manifest, service worker), `layout` (header, footer, ad
    slots, `page()`), `helpers`, `stats` (`analyze()` and the maths), `game_sections`,
    `updates_events`, `scripts` (all browser JavaScript), `page_bodies`, `output`
    (`write()`, `prune()`, theme/stats for the worker), `list_pages`.
  - **The split was proved to change nothing**: the site was built before and after
    with the clock frozen and the same `data.db`, and all 980 files matched except two
    events pages, which also differed between two builds of the *unchanged* code -
    Roblox returns an event's `eventCategories` in no fixed order, so `event_kind()`
    can name a different first category from one build to the next.
  - `build.yml`'s `paths` includes `sitegen/**`, so a change there rebuilds the site.
- `build_site.py`: all page design (CSS, HTML, JS) lives here. Settings at the top: `SITE`, `MIN_SAMPLES`, `ADS`, `NOINDEX`, `OUT` (reads `SITE_OUT`), `DOMAIN`, `CONTACT`, `SPIKE`.
- `roblox_api.py`: every Roblox call made while building (icons, descriptions, game passes, events, and the colour each icon reads as). It reads PNGs itself, with the `zlib` that comes with Python, rather than pulling in Pillow: the build server installs nothing, so it must stay dependency-free. Icons are asked for as PNG only for the colour; the pages still use the WebP ones. Answers are cached in `.cache/` (gitignored) so a rebuild is instant; a cold build takes about 40 seconds for 51 games. If an endpoint dies, the function returns `None` and the page quietly leaves that section out.
- `collector.py`, `cloud/collector_cloud.py`, `cloud/build_cloud.py`: data pipeline. They import each other, so change them together.
  - **Roblox does not leave out an id it will not talk about: it sends a placeholder.**
    A deleted or newly-private game comes back as
    `{"id": 0, "name": "[TITLE UNAVAILABLE]", "rootPlaceId": 0, "created": "0001-01-01T00:00:00Z"}`.
    Both collectors used to take `g["id"]` from the answer rather than the id they
    asked about, so every dead game in `games.txt` was being collected into **one
    shared phantom game**. By 17 Nov 2026 it had 166 samples on the `data` branch and
    was gaining three every half hour, so it was about six hours from passing
    `MIN_SAMPLES` and being given a page and a sitemap entry; it had already built
    one in `preview/`. Both collectors now skip an entry with no id, and
    `build_site.py` drops a row with no id or no name as a net, **because the samples
    already on the `data` branch cannot be un-collected** - that guard is load-bearing
    for ever, not a transitional one.
  - **`0001-01-01` is .NET's `DateTime.MinValue`, and it is how Roblox says "no date".**
    Left alone `_iso` turned it into `-62135575740`, which is **truthy**, so every
    `if meta.get("updated")` guard passed it and the page claimed the creators last
    touched the game in the year 1. On Windows `datetime.fromtimestamp()` then raises
    `OverflowError` (the FILETIME floor is 1601) and takes the **whole build** down;
    on Linux it does not crash, so the build server would have published the year-1
    date quietly. `ROBLOX_EPOCH` in `roblox_api.py` is the floor: a date before 2003
    reads as no date. **Any new date Roblox hands us goes through `_iso`**, never
    `fromisoformat` directly.
- `seed_demo.py`: invents player counts for local previews, using the real IDs in `games.txt` so names, pictures, descriptions and events are real. It refuses to run if `SITE_OUT=docs`.
- `games.txt`: one universe ID per line (not place IDs), **and nothing else - no comments**. All four readers (`collector.py`, `cloud/collector_cloud.py`, `build_site.py`, `seed_demo.py`, and now `discover.py`) parse it as `open(...).read().split()` filtered by `isdigit()`, so *any* bare number in the file is read as a game ID: a line reading `# 140 games` would quietly become a request for universe 140. `discover.py` appends to it on a schedule (see "Finding new games"). **Every game in it is Roblox maturity "Minimal" or "Mild", and that is a rule, not a coincidence** - much of the audience is children. Before adding a game, read its label back from Roblox rather than judging it by the name: `POST https://apis.roblox.com/experience-guidelines-api/experience-guidelines/get-age-recommendation` with `{"universeId": N}` answers `contentMaturity`. Several of the biggest games on Roblox are "Moderate" (Murder Mystery 2, Dead Rails, BlockSpin, Da Hood, Deepwoken, Pressure), so the gap is not an oversight. To find a game's universe ID by name, `https://apis.roblox.com/search-api/omni-search?searchQuery=<name>&pageToken=&sessionId=<any uuid>&pageType=all` - it returns nothing at all without a `sessionId`.
- `check_seo.py`: reads a built site and reports search-engine mistakes. Changes nothing.
- `discover.py`: finds newly popular games and appends them to `games.txt`. See "Finding new games" below.
- `worker/theme.js`: the site's two palettes, written by `build_site.py` so the admin dashboard matches the public site. Do not edit by hand; change `LIGHT` or `DARK` in `build_site.py`.
- `worker/push.js`, `worker/schema_push.sql`, `worker/make_vapid_keys.mjs`: browser notifications. See "Browser notifications" above. `worker/ics.js` is **gone** (16 Nov 2026) along with the calendar files; `bestHour()` moved into `push.js`.
- `build_site.py` ends by pruning `docs/game/` and `docs/category/`: any page this build did not write is deleted, so a renamed game, an ID removed from `games.txt`, or a game dropping below `MIN_SAMPLES` cannot leave an orphan page live for ever. It runs last, so a build that fails part way deletes nothing, and it never touches top-level files you add by hand (`ads.txt`, a favicon, `CNAME`). The build job uses `git add -A docs` so those deletions are committed.
- Browser code lives in `build_site.py` as `SHARED_JS` (timezone shifting, busy-ness bands, "next good block", escaping) plus one block per page. Anything that puts a game name into HTML in the browser must pass it through `esc()`: names come from Roblox and can contain quotes and angle brackets.
- **Never write a backslash escape in those JavaScript blocks.** They are ordinary (non-raw) Python triple-quoted strings, so Python eats the backslash before the browser ever sees it: `'your device\'s '` reached the page as `'your device's '`, which ends the JavaScript string early and threw "missing ) after argument list" on every game page. Reword to avoid the apostrophe rather than doubling the backslash - `\\'` works but reads as a typo and the next person will "tidy" it. The escapes Python interprets are `\' \" \n \t \r \b \f \0 \x \u \U \N` and `\\`. **Checking this needs a browser, not a reading**: `PUSH_JS`'s *source* in the file looks correct, and extracting it with a regex also looks correct - only the built page has the value Python actually produced, which is why `notifui.js` loads real pages and collects `pageerror`. This is the same family of trap as the backtick and octal-escape rules in `worker/index.js`.

## Rules
- The Roblox endpoints are unofficial and can change. Use only public endpoints. Never ask for a Roblox password (sign-in happens on Roblox's own site), never add Robux generators or gambling.
- Local preview: `set SITE_OUT=preview`, `python seed_demo.py`, `python build_site.py`, then serve the `preview` folder with `python -m http.server`. Never overwrite `docs/` with demo data.
- `data` branch changes constantly. Do not merge it into `main`. Cloudflare must not build it.
- Before editing, pull the latest (the build job commits to `docs/` on `main`).
- The owner buys domains and creates Cloudflare/AdSense accounts and accepts terms themselves.
- Past mistake to avoid: pasting one file's contents into another (for example workflow text into `collector.py`). Check the first line of each file after any edit.
- **`build_site.py` was silently rewritten back to its committed state once** (16 Nov 2026), losing about an hour of edits that had already been built and checked. The cause was never proved - OneDrive was not running, and an editor saving a stale buffer is the likeliest explanation - but the lesson is cheap: **commit as soon as a change builds, before the long tail of testing**, and if a change seems to have vanished, check the file against `git show HEAD:<file>` before assuming the code is wrong. Writing each patch to a file in the scratchpad rather than piping a heredoc is what made it re-appliable in two minutes. **A second session editing the same folder is now the likeliest explanation** - see "Two sessions at once" below, where rule 2 describes exactly this failure.

### Two sessions at once
More than one Claude session works in this folder at the same time, and on
22-23 Nov 2026 three of the four ways that goes wrong happened in one evening:
HEAD moved three times inside a single task, a hand-run `npx wrangler deploy` put
pages **older** than `origin/main`'s committed `docs/` on the live site for about
fifteen minutes, and a test server could not start because something else already
held the port. These are conventions, not enforcement - nothing in the code can
catch a broken one, which is exactly why they are written where every session
reads them.

**The four that prevent lost work:**
1. **Pull before you start.** `git pull --rebase`. Otherwise an hour goes into a
   version of a file that stopped being current before it was opened.
2. **One file, one session.** Never edit a file the other session is in. An edit
   written from a stale read **overwrites the other's work silently** - no error,
   no conflict, nothing in git, because git never saw the version that was erased.
   This is the dangerous one, and it is the only rule here that destroys work that
   was already finished.
3. **Commit the moment something builds**, before the long tail of testing. An
   uncommitted change is the only thing that can vanish without trace; once it is
   committed, git will defend it.
4. **Never run a whole-tree git command** - `git reset --hard`,
   `git checkout -- .`, `git stash`, `git clean`. They act on every file in the
   folder, including the other session's half-finished work, which is then gone
   for good. Undo one file by name instead.

**The two about publishing:**
5. **Never run `npx wrangler deploy` by hand.** Cloudflare deploys `main` within
   seconds of every push. A manual deploy uploads the `docs/` folder **on this
   computer**, which may be older than what the build job has committed - and
   nothing anywhere reports that it happened. If one is truly needed, pull first.
   - **This was broken repeatedly on 22-23 Nov 2026** by the session building the
     admin dashboard, which deployed by hand after every worker change - about ten
     times - because the rule did not exist yet when it started. No harm came of it
     that anyone found, since that session had pulled recently each time and the
     worker code it was shipping was its own. It is recorded because the next session
     to be mid-task when this file changes under it should know the rule is new, and
     check what it has already done rather than assume it complied.
6. **The live site is not proof.** Before concluding a change failed, check
   `git show origin/main:docs/<file>`; that is the ground truth. The live site
   lags, and after a hand-run deploy it can serve files older than the repo.

**The three that prevent confusion:**
7. **Your own preview folder** (`SITE_OUT=preview2`). Two builds writing into one
   folder produce a jumble that reads convincingly as a code bug.
   - **`.gitignore` says `preview*/` now, not `preview/`** (1 Dec 2026). It had
     only ever covered the folder named in the old instructions, so the one this
     rule actually tells you to use was untracked-but-committable - 758 built
     pages one `git add -A` away from the repo.
8. **Your own port.** Do not assume 8000 or 8777 is free.
9. **Do not kill processes by name.** `taskkill /IM node.exe` and the like take
   down the other session's servers and background jobs too. Kill only the one
   process tree you started.

**`CLAUDE.md` is rule 2's permanent exception**, because every session wants to
append to it at the end of every task, so it is the one file guaranteed to
collide. Pull immediately before editing it, and edit it last, when nothing else
is in flight.

**Who owns what** (23 Nov 2026, owner's call). Rule 2 stops work being *lost*; it
does nothing about two sessions building the *same thing twice*, which is what
this divides. It was settled the moment both sessions turned out to be working on
Google Search Console within the same ten minutes.

- **The public site** - `build_site.py`, `roblox_api.py`, `check_seo.py`,
  `discover.py`, `collector.py`, `cloud/`: every page a visitor sees, the search
  engines' view of it, and the accuracy of the numbers printed on it.
- **The admin dashboard and the worker's insides** - `worker/index.js`,
  `worker/insights.js`, `worker/gsc.js`, `worker/export.js`, `worker/push.js`,
  `worker/auth.js`, and the `schema*.sql` files.

Three places the line blurs, and the answer for each:
- **`worker/theme.js` and `worker/stats.js` are written BY `build_site.py`** on
  every `docs` build, so they belong to the public-site side despite living in
  `worker/`. Neither side hand-edits them; change `LIGHT`/`DARK` in
  `build_site.py` instead.
- **Search Console falls on both sides.** Pulling its figures into the dashboard
  is the worker's half (`gsc.js`). What the site puts in front of Google -
  sitemap, canonical tags, structured data, titles, indexability - is the public
  site's half.
- **`wrangler.jsonc` and `.github/workflows/` are shared.** Say so before changing
  one; a wrong move in either takes the live site down rather than one feature.

## Current status
- Collecting data (140 games in `games.txt`, all Roblox maturity "Minimal" or "Mild"). **The domain is bought and live: `playtimestats.com`** (Nov 2026), on Cloudflare's own nameservers, answering on both the apex and `www`, with the `workers.dev` address still working too. `DOMAIN` and `CONTACT` are set, so `sitemap.xml` finally carries full web addresses. **`NOINDEX = False` since 13 Nov 2026**, so the site is open to Google: `robots.txt` allows everything but `/admin` and `/api/` and names the sitemap by its full address, and the only page still carrying `noindex` is `404.html`, deliberately.
- **`contact@playtimestats.com` is the site's contact address**, a Cloudflare Email Routing rule that forwards to the owner's own inbox; no mailbox is hosted. It prints at the **foot of every page** through `foot_contact()` (19 Nov 2026, owner's call: it had been a section inside the Terms of Service, which is the last place somebody with a question would think to look), and as a Contact heading on About and Privacy through `contact_html()`. **Terms no longer carries one** - the foot of the page is on that page too. Privacy keeps its own, because a privacy policy that cannot be replied to is not much of one. Setting the address in the first place moved `POLICY_DATE` to 13 Nov 2026; taking it out of Terms moved it again, to 19 Nov 2026. Email Routing only **receives**: replying from the forwarding inbox sends from the owner's personal address, which defeats the point of a non-personal contact, so set up Gmail "Send mail as" before replying to anyone.
- **Browser notifications are live and open to everybody** (16 Nov 2026): VAPID keys set in Cloudflare, the three push tables in D1, three switches per game, and `/notifications` to manage them. The Roblox review passed that morning, so the 10-user cap is gone. See "Browser notifications" above.
- **Sign in with Roblox works.** The domain unblocked it, the redirect URL is registered, and people have signed in and out for real since 14 Nov 2026 - which is how the sign-out bug above was found. The OAuth app is on the Roblox account `gp_isweird`, client id `5479373624062556036`, secret rotated 14 Nov 2026, and it **passed Roblox's review on 16 Nov 2026** - the 10-user cap is lifted. **Still to do:** delete the old app `5285601446665495033`.
- In Cloudflare, **Settings -> Builds -> Previews Base -> "Builds for Preview branches" is off**. It has to stay off: with it on, Cloudflare tried to deploy the `data` branch every ten minutes and failed every time, because that branch holds only the CSVs. The Production tab's deploy command is plain `npx wrangler deploy`; a `--assets ./docs` flag there would point at the right folder but create no `ASSETS` binding, and the 404 page would stop working.
- **`MIN_SAMPLES` is at its launch value of 200** (set 2 Nov 2026) and **all 140 games clear it now**, so the dip it caused is over: the site builds 140 game pages and every one also passes `index_ok()`, so all 140 are in the sitemap. There is no reason to touch it again - it has stopped being a brake on the existing games and is now only a gate on *new* ones added to `games.txt`, which simply have no page for about a day and a half. Lowering it to 2 is still the undo if design work ever needs every game present.
- Sitemap uses full URLs once `DOMAIN` is set in `build_site.py`.

### Done
- About + Privacy pages, game thumbnails, Save/favorites (browser localStorage only). The About page carries a **Reminders** section and a **"Which games are on here"** section saying we only list games Roblox labels Minimal or Mild and that we read that label back from Roblox rather than guessing - worded as a rule about the label, not a promise about the game, with the caveat kept below it. **Every count on the site is computed** (`len(cards)`, `total_samples`), so adding games to `games.txt` updates the wording on its own; nothing anywhere types a number of games in. **It will not match `games.txt`, and that is correct**: `cards` is games with enough readings to have a page, so a game `discover.py` added yesterday is in the file and not yet in the count. On 16 Nov 2026 the file held 160 and the site said 140, which is twenty games still collecting. Do not "fix" this by counting the file - the site would then claim pages it does not have. The collector runs every 30 minutes and takes three readings ten minutes apart inside each run, so the pages say **"about every 10 minutes"** - the old "every 30 minutes" on About and "every few minutes" on the homepage were both wrong and disagreed with each other.
- For-parents game-pass section, fetched from `apis.roblox.com/game-passes/v1/universes/{id}/game-passes` (the old `games.roblox.com` one is dead).
- Category pages from Roblox `genre_l1` (saved in the `genre` column; a category needs 2+ games).
- `TABS` in `build_site.py` is the site's section list (All games, Most popular, Trending, Growing, Shrinking, Event calendar, Compare games, Plan a session). **`sitemap.xml` is built from it**, so a section left out of `TABS` is a section we never ask Google to look at. The row of pills that used to sit across the top of every page was removed in Nov 2026. Genres are pills on the homepage.
  - **`PANEL_HIDE` is what the panel leaves out**, not `TABS` itself (17 Nov 2026,
    owner's call): **Most popular and Trending**. Growing and Shrinking went with
    them for a few hours the same day and were put back, so do not read the pair as
    a category - it is simply the two the owner did not want listed. `TABS` fills
    the panel's `<nav>` only: All games, Growing, Shrinking, Event calendar, Compare
    games, Plan a session, When is Roblox busiest?, About.
  - **The panel's order is one piece of markup that reads correctly at both widths**
    (17 Nov 2026). Top to bottom: `.dtop` (the account, Notifications and Search -
    all three phone-only - then **Get the app**), then the sections, then `.dbot`
    holding **Light mode** under its own rule. On a computer the first three
    collapse, so Get the app is the first thing in the panel and the theme the last,
    which is what was asked for at each width without writing two panels.
    **Get the app is a `.drow` in `.dtop`, not a row in `TABS`**: it is a thing to
    do rather than a part of the site to go and read, and `TABS` also feeds the
    sitemap. It uses `ICON_INSTALL`, which had been defined and unused since the old
    "Install app" row.
  - **The footer is what stops that becoming four orphan pages.** Growing and
    Shrinking were never in the footer, and the homepage card that linked them went
    at the same time, so for a moment nothing on the site linked to either while both
    stayed in the sitemap. They were added to the footer in the same change. **Before
    taking anything out of the panel, check the footer carries it** - that is the
    footer's whole job here, and it is why the pills could be deleted safely.
  - **On a phone the three ways in are buttons on the homepage** (`.homenav`,
    19 Nov 2026), directly under the search box: three in a row, Busy now / Quiet
    now / Popular. They are in the bar across the top on a computer and a phone's
    bar has no room for them, so on a phone they go back to the one page everybody
    starts on. `CHROME_JS` marks the one you are on in **every** copy - the
    selector is `[data-hn]`, not `.hnav a[data-hn]` - and it uses
    `classList.add('on')` rather than `className='on'`, because five of the links
    in the bar also carry `more`, the class that keeps them out of a narrow bar,
    and overwriting it put the one you were on back on screen at widths with no
    room for it.
    - **And they are out of the panel entirely** (19 Nov 2026, owner's call:
      "remove them from the side menu since it's on the home page"). The three
      `hnavrow` rows only ever showed below 900px - from 900 up the bar carries
      them - so the buttons had left the panel saying the same thing one swipe
      away on the page everybody starts on. The markup is deleted rather than
      hidden, which also cleared **three identical copies** of
      `.dtop .hnavrow{display:none}` sitting in the same 900px block.
    - **Nothing was orphaned, and that was checked before deleting.** Popular is
      in the footer; busy and quiet are not pages at all but the homepage asked a
      question (`/?for=busy`), so they are not in the sitemap and the homepage's
      own chips still offer them. The cost is one tap: on a phone, on a game
      page, Busy now is now reached through the homepage rather than the menu.
  - **All EIGHT links wear the mark, not the first three** (19 Nov 2026, owner's
    call). The stylesheet had treated them alike from the start - one `.hnav a.on`
    rule with the underline and its glow - but `hkey` in `CHROME_JS` could only
    ever come out `busy`, `quiet` or `popular`, so standing on Growing,
    Shrinking, Events, Compare or Plan the bar said nothing about where you were.
    Each of those five is a page of its own, so the file name is the answer
    (`hseg`); busy and quiet are the homepage asked a question, so they still come
    off the query string. **`hseg` is read once and the bottom bar's `tkey` uses
    the same value** - it had its own identical copy as `hseg2`. If a ninth
    section is ever added to `TABS`, its name goes in that list or it will be the
    one page in the bar that never lights up.
  - **The bar across the bottom of a phone is four now: Search, Saved, Events,
    Plan** (19 Nov 2026). Anything in that bar is hidden from the panel below
    900px (`.drawer nav a[data-sec=events]`, `[data-sec=plan]`), because the
    panel is not where somebody on a phone goes looking for them. On a computer
    there is no bottom bar, so the panel keeps both.
  - The labels in `TABS` are read by the panel and nowhere else (the footer's are
    written out), so renaming one is safe. Events and Compare became **Event
    calendar** and **Compare games** because one word each was doing too much work.
- Homepage: "What are you looking for?" (busy / quiet / browsing) narrows the list to the games that are quiet or busy at the visitor's current hour, off a 168-digit busy-ness string per game baked into the page, so there is no extra request. Order stays player-count descending whether filtered or not. **Every game follows roughly the same daily rhythm, so a fixed test ("quiet" = the bottom two of a game's own five levels) came up empty for 85 of the week's 168 hours, and 67 for "busy".** `strict()` is still what the words mean; `fits()` is what is filtered on, and it widens to the quietest (or busiest) level any game is actually at this hour, so there is always an answer. `band.relaxed` says the widening happened and the note then admits it ("No game is properly quiet right now... these are the quietest of them"). When some games really are quiet, nothing widens and the behaviour is unchanged. `nextGood()` must keep using `strict()`, not `fits()`: it answers "when will games really be quiet", about a different hour than the band describes. A third case, no readings at all for this hour, is a different message again. Search goes through the same `refresh()` so the two cannot fight over which tiles are hidden.
- Per-game pages: event calendar, recent updates and changes, game description, "Is X dead?" verdict with a 45-day chart, "Days the player count jumped" (any day `SPIKE`x busier than the week before, matched against the creators' events), and "Plan my session".
- **Live countdown**: "Quietest window starts in 2h 14m 07s", ticking every second, on each game page and on `/plan.html`. `plan()`/`draw()` works out the hour being aimed at and `tick()` only rewrites the clock, so the digits move every second without redoing the maths. The block is recomputed every 5 minutes, and straight away once the countdown reaches zero.
- **Update rhythm** (`update_pattern`): "Updates usually arrive on a Friday around 2 PM your time, about every 7 days." Worked out from the start times of the creators' past events, plus spike days for the weekday only (a spike is measured over a whole day, so its hour means nothing). Deliberately cautious: needs 8+ dates, a weekday holding 30%+ of them, a repeating hour before it names one, and 4+ gaps with a median under 32 days before it claims an interval. 34 of 51 games currently qualify. Stored in UTC and converted in the browser, like every other time on the site.
- **Search engines**: canonical addresses, Open Graph pictures, breadcrumbs, structured data, `sitemap.xml` with dates, a real 404 page, and every game's numbers written into the HTML rather than drawn only by the browser. Game addresses now come from the game's core name, so a holiday rename no longer breaks every link to it. See the "Search engines (SEO)" section above.
- **Redesign (Oct 2026)**: owner's palette, one game's page stripped back to a side menu plus search, hourly data drawn as line graphs with a draggable readout, a separate `/updates/<game>.html` page behind a "Game updates" button, and game passes shown with pictures and contents. See "Look and layout" above.
- **Tile glow**: hovering a game lights it up in a colour taken from its own icon. Worked out at build time, so the browser downloads nothing extra and does no work for it. 99 of 100 games get a colour; the spread is mostly reds and oranges, which is what Roblox icons actually are.
- **Admin dashboard redesign**: four tabs instead of one long page, the site's own black-and-purple palette fed in from `worker/theme.js`, a "Needs doing" list at the top worked out from real conditions, and the numbers drawn as graphs (a drag-to-read line for page views, rings for progress, bars for the days of the week and for pages and games). See "Admin dashboard" above.
- **Notifications**: three switches per game (Quiet, Busy, Events), managed on `/notifications` and reachable from the bell in the header. The calendar reminders they replaced are described under "Calendar reminders: removed".
- **Jump links in the game page's button row** (Nov 2026): Events and Questions sit beside Play, Game updates and Save, so the sections furthest down a long page are one tap away. Compare left that row to make space. See "Look and layout" above.
- **Similar games** row at the foot of each game page (`similar`): same category first, then closest in typical player count on a log scale, so 1K vs 2K counts like 100K vs 200K. The wording changes to "games with about as many players" when the category could not fill the row.
- `main()` runs in **two passes**: pass one works out every game's numbers, pass two writes the pages. It has to be this way round because the "Similar games" row on each page needs to know about all the others. The empty-site guard sits between them, so it fires before anything is written.
- `/events.html` site-wide calendar, `/compare.html` (two games overlaid, loads `/data.json`), `/plan.html`.
- Events and updates come from `apis.roblox.com/virtual-events/v1/universes/{id}/virtual-events`. Creators use these as a changelog, so past ones are the "recent updates" list and unfinished ones are the calendar. Unofficial endpoint: if it dies, both sections disappear on their own.
  - **Each update says what KIND it is, and the word is Roblox's own** (22 Nov
    2026). The same response already carried `eventCategories` and we were throwing
    it away. Measured across 388 public events before building anything: **every one
    carried a category** and only 4% carried a second, so `event_item` shows the
    first as a `.ptag` pill. `EVENT_KIND` turns Roblox's camelCase into words a
    nine-year-old can read (`systemUpdate` -> "Behind the scenes", `itemDrop` ->
    "New items"). **The classification must stay theirs** - a tag saying what *we*
    thought an update was would be a guess, which is the one thing this site does
    not do.
    - **An unknown category is un-camelled, not dropped**, and that is not
      theoretical: building the whole site turned up `earlyAccess`, which was not in
      the table, and it came out as "Early access" with nothing to fix. Roblox's
      labels are plain English words stuck together, so this reads properly. Add a
      name to `EVENT_KIND` only when the fallback reads badly.
  - **`createdUtc` gives "announced 3 days before"**, which is the one genuinely new
    fact in the pair of dates Roblox sends: how much warning the creators give.
    `event_notice()` shows whole days only, and only between 1 and 120 - an event
    created *after* it started says nothing worth printing. 79% of the 959 items on
    the built site qualify.
    - It is wrapped in `.nb` (`white-space:nowrap`) **with its leading dot inside
      the span**, so a phone breaks the line before the phrase instead of through
      it, and no line is left ending on a dangling separator. Checked at 320, 390,
      768 and 1440: one fragment at every width, nothing scrolls sideways.
  - **A description is cut at 900 characters, not 420.** Median is 177 and the
    longest of 388 was 975, so the old cap was trimming real text for no reason.
  - **The subtitle is `.esub` (`display:block`) because it used to jam into the
    date** - "BOSS FIGHT + WORLD 5Fri 30 Oct", with no space, on 869 items.
  - **What Roblox does NOT give**, so do not go looking: there is no public API for a
    developer's real patch notes - place version history is creator-only. The ceiling
    is whatever the creators chose to announce. Still unused and worth considering:
    the event **thumbnail** (94% have one, resolves through `thumbnails.roblox.com`
    like icons do) and the **badges** endpoint, where a newly created badge is
    usually new content. Group shouts were tested and rejected: often absent, one
    line, no history, and unmoderated text on a site read by children.
- Timezones: `tzOff()` in `SHARED_JS` rounds the visitor's offset to whole hours. Every page must use it. The homepage and the game pages convert between local and UTC in opposite directions, and they disagreed by an hour for half-hour timezones (India) until this was shared.

## To do
Launch checklist, in order:
1. ~~**Buy the domain**~~ **done Nov 2026** - `playtimestats.com`, with `DOMAIN` and `CONTACT` set and the sitemap carrying full addresses.
2. ~~**`MIN_SAMPLES = 200`**~~ **done 2 Nov 2026.** If it ever needs lowering again for design work, remember the trade: below 200 the site shows every game, at 200 it shows only the ones with enough readings to be worth believing, and `prune()` deletes the pages of any that drop out.
3. ~~**Finish Sign in with Roblox**~~ **done, and the app passed review on 16 Nov 2026**, so the 10-person cap is lifted and sign-in - and therefore notifications - is open to everybody. The only loose end is deleting the old OAuth app `5285601446665495033`.
4. ~~**`NOINDEX = False`**~~ **done 13 Nov 2026**, with all 140 games in the sitemap and `check_seo` clean. **Search Console is connected and `sitemap.xml` is submitted** - it sent a "Missing field license" warning on 14 Nov after crawling, which only happens for a verified property.
   - **But on 17 Nov 2026 it still showed 304 Discovered URLs, and that is the stale pre-14-Nov count** - the version where every entry ended in `.html`. So Google's list for this site was 304 addresses that each **307-redirect**, rather than the 671 real pages the live sitemap now holds. Nothing was broken on our side: both `sitemap.xml` and `sitemap.txt` serve 671 entries, none carrying `.html`, all on the live domain. Google simply had not re-read the file.
   - **Re-submitted on 17 Nov 2026**, which is what this needed; Discovered URLs should
     settle near the live count rather than the old 304.
   - **Re-submitting the same address in Search Console -> Sitemaps is what forces a fresh fetch.** Worth doing after any change that moves the page count a long way - the Nov 2026 split, which gave every game its own Events, Questions, What-costs-money and Updates pages, more than doubled the site and none of those were in the list Google held.
   - Still worth checking which property is being looked at. **`www` no longer serves a duplicate** - re-measured 20 Nov 2026, every `www` address 301s to the bare name - but a `www` property in Search Console would still be a separate property reporting on redirects.
5. **AdSense** - **everything on our side is done, 1 Dec 2026.** Publisher id in,
   loader on every page, `ads.txt` served, all three ad units live, and
   `data-tag-for-age-treatment="0"` on every slot by the owner's decision; see the
   Ads bullet under "Look and layout" for what rests on that.
   - **`ads.txt` reading "Not found" in AdSense on the day it ships is normal.**
     Checked on 1 Dec 2026 rather than assumed: it answers 200 as `text/plain` on
     the apex, `www` 301s to it, `robots.txt` does not block it, and
     Mediapartners-Google gets 200 on both it and a real page. AdSense's own "last
     updated" was **three minutes after the file first went live**. It re-crawls
     about daily. **Do not delete and re-add the site to force it** - that restarts
     the review clock, which is the slower of the two things being waited on.
   **What is left is Google's**: the site is at "Requires review" with ownership
   verified, and nothing in this repo can move that along. Until it passes, every
   unit comes back unfilled and the pages look exactly as they did before.
   **Search Console says which pages to care about**: the `/updates/` pages carry
   the traffic, so that is where advertising will actually be seen.
   If the review is refused, the likeliest reason for a site shaped like this one
   is "low value content" - 1,139 pages generated from four templates - and the
   answer to that is a reply naming what Google actually said, not a guess.
6. Check `POLICY_DATE` is right whenever the Privacy Policy or Terms change.

Waiting on data, nothing to do:
- Trending / Growing / Shrinking need ~2 weeks per game, the "Is X dead?" verdict needs 10 days, and "Days the player count jumped" needs about 2 weeks.
- As of 31 Oct 2026 collection had only just started (~600 player counts), so no game met `MIN_SAMPLES = 200` yet and the site showed only its section pages. This is expected and clears itself.
