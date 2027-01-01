"""Reads data.db and writes the whole PlayTime website into a folder (docs/ by default).

How the pages look and read lives in the sitegen/ folder, one file per topic.
The settings you are most likely to change are in sitegen/settings.py.

Preview your changes without touching the live site:
    set SITE_OUT=preview
    python seed_demo.py
    python build_site.py
    cd preview
    python -m http.server
Then open http://localhost:8000
"""
import html, json, math, os, re, sqlite3, statistics, struct, time, unicodedata, zlib
from datetime import datetime, timedelta, timezone

import roblox_api

# The site's code lives in sitegen/, split by topic so that work on one part
# (say the stylesheet) never has to touch the file someone else is editing (say
# the game pages). Each part is run here, in this order, into this module's own
# namespace - exactly as if it were still written out in this file - so every
# part can use anything defined in an earlier one, and functions can call
# anything defined anywhere. A new part goes into this list.
PARTS = ["settings", "style", "head", "app_files", "layout", "helpers", "stats",
         "game_sections", "updates_events", "scripts", "page_bodies", "output",
         "list_pages", "monthly", "versus", "badges", "share_image", "weekly",
         "records", "feat_graphs", "feat_compare", "feat_busy", "feat_calendar",
         "feat_menu", "feat_consent"]
_HERE = os.path.dirname(os.path.abspath(__file__))
for _part in PARTS:
    _path = os.path.join(_HERE, "sitegen", _part + ".py")
    with open(_path, encoding="utf-8") as _f:
        exec(compile(_f.read(), _path, "exec"), globals())
del _part, _path, _f


def upd_lede(name, started_ev, ahead_ev, nxt, n_upd):
    """The line under an updates page's heading, as a dated answer (1 Jan 2027).

    It was the same sentence on every one of these pages ("The X update log: the
    updates the creators have announced..."). ChatGPT sends many of the site's real
    visitors here, and an assistant quotes a plain dated fact - the latest update,
    when, and the next one - far more readily than a description of the page. Full
    dates with the year, because a quoted "Thu 17 Dec" is ambiguous a year later.
    Announced is stated as fact; the rhythm guess is called a guess, as the card
    below it does.
    """
    n = html.escape(name)
    day = lambda t: (lambda d: f"{d.day} {d.strftime('%B %Y')}")(
        datetime.fromtimestamp(t, timezone.utc))
    bits = []
    if started_ev:
        e = started_ev[0]
        bits.append(f'The latest {n} update is <b>{html.escape(e["title"])}</b>, '
                    f'released {day(e["start"])}.')
    if ahead_ev:
        e = ahead_ev[0]
        bits.append(f'The next one, <b>{html.escape(e["title"])}</b>, is on the Roblox '
                    f'calendar for {day(e["start"])}.')
    elif nxt:
        bits.append(f'Going by past updates, the next is likely around {day(nxt)}. '
                    f'The creators have not promised it.')
    if n_upd:
        bits.append(f'All {n_upd:,} of its announced updates are listed below, in order.')
    if not bits:
        bits.append(f'The {n} update log: the updates the creators have announced on '
                    f'Roblox, in order.')
    return f'<p class="mut">{" ".join(bits)}</p>'

def main():
    started = time.time()
    now = int(time.time())
    db = sqlite3.connect("data.db")
    os.makedirs(OUT + "/game", exist_ok=True)

    games = db.execute("SELECT universe_id,name,genre,place_id FROM games").fetchall()
    # The net under the collectors. Roblox returns a placeholder with id 0 for a
    # game it will not talk about any more, and both collectors recorded it for a
    # while, so the data branch already holds a "[TITLE UNAVAILABLE]" with
    # hundreds of samples that cannot be un-collected. Without this it gets a page
    # of its own and a line in the sitemap as soon as it passes MIN_SAMPLES.
    games = [g for g in games if g[0] and (g[1] or "").strip()]
    # Worked out once for all games, because an address has to be unique across the
    # whole site and because it must not depend on the order the pages are built in.
    naming = name_slugs(games)
    print(f"Looking up pictures and details for {len(games)} games...")
    ids = [g[0] for g in games]
    icons = roblox_api.fetch_icons(ids)
    banners = roblox_api.fetch_banners(ids)
    metas = roblox_api.fetch_meta(ids)
    # One number per game: the hue its picture reads as, for the glow behind its
    # tile. Games whose picture is grey are left out and fall back to the accent.
    hues = roblox_api.fetch_icon_hues(ids)

    # Categories need at least 2 games to be worth a page ("All" is Roblox's "no genre").
    genre_count = {}
    for g in games:
        genre_count[g[2]] = genre_count.get(g[2], 0) + 1
    cats = {g for g, n in genre_count.items() if g and g != "All" and n >= 2}

    # First pass: work out every game's numbers. The pages are written afterwards,
    # because the "Similar games" row on each one needs to know about all the others.
    cards, waiting = [], []
    for uid, name, genre, place in games:
        rows = db.execute("SELECT ts,playing FROM samples WHERE universe_id=? ORDER BY ts",
                          (uid,)).fetchall()
        if len(rows) < MIN_SAMPLES:
            waiting.append({"id": str(uid), "name": name, "samples": len(rows)})
            continue
        a = analyze(rows)
        nice, key = naming[uid]
        cards.append({"name": nice, "full": name, "slug": key,
                      "icon": icons.get(uid), "genre": genre,
                      "avg": a["avg7"], "trend": a["trend"], "month": a["month"],
                      "samples": len(rows), "days": a["days"], "week": a["week"],
                      "levels": levels_string(a["week"]), "verdict": verdict(a)[0],
                      "uid": uid, "place": place, "a": a, "banner": banners.get(uid),
                      "hue": hues.get(uid)})

    cards.sort(key=lambda c: c["avg"], reverse=True)
    # Each game's place among the games WE TRACK, by typical players - never a
    # place on Roblox. Only games with a full week of readings take part, since
    # a newer game's avg7 is a part-week (measured 2 Dec 2026: 70 live games),
    # and they neither get a rank nor push anyone else's down. Ranks held steady
    # in the audit: a median move of 1.5 places a day. See rank_line().
    ranked = [c for c in cards if c["days"] >= 7 and index_ok(c)]
    for i, c in enumerate(ranked):
        c["rank"] = (i + 1, len(ranked))
    for g in cats:
        cg = [c for c in ranked if c["genre"] == g]
        if len(cg) >= 5:
            for i, c in enumerate(cg):
                c["cat_rank"] = (i + 1, len(cg))
    # The latest month ranking worth indexing, for "#3 in November's most played"
    # on a game's own page - the route from a game to /most-popular. Worked out
    # here as well as in write_month_pages() because the game pages are written
    # first; it is one indexed read of a month of samples, well under a second.
    # Only the top MONTH_LINK_TOP are told: "#140 of 150" is not a lead onward.
    MONTH_LINK_TOP = 25
    shown_month = next((m for m in reversed(months_to_build(db, cards, now))
                        if m["index"] and m["ranked"]), None)
    if shown_month:
        for i, g in enumerate(shown_month["ranked"][:MONTH_LINK_TOP]):
            g["c"]["month_pos"] = (i + 1, shown_month)

    # Safety net: a site with no games is never what we want, and publishing one
    # would wipe every page. Usually it means MIN_SAMPLES was raised too early.
    if not cards and games:
        most = max((w["samples"] for w in waiting), default=0)
        raise SystemExit(
            f"\nSTOPPED: no game reached MIN_SAMPLES ({MIN_SAMPLES}), so this build would have\n"
            f"published an empty site and deleted every game page.\n"
            f"The best-covered game has {most} player counts so far.\n"
            f"Lower MIN_SAMPLES in build_site.py, or wait until the games catch up.\n")

    # What this site has published before: which address each game had, and which
    # games have ever had an events page. See HISTORY.
    hist = read_history()
    had_events_now = []

    # When each game's creators last announced an update, worked out before the
    # loop because a game's updates page offers other games' updates pages and so
    # has to know about games it has not reached yet - the same reason "Similar
    # games" needs two passes. fetch_events() caches on disk, so this spends
    # nothing the loop below was not going to spend anyway.
    latest_update = {}
    for c in cards:
        done = [e["start"] for e in (roblox_api.fetch_events(c["uid"]) or [])
                if (e["end"] or e["start"] + 86400) < now]
        if done:
            latest_update[c["slug"]] = max(done)

    # Second pass: the game pages themselves.
    all_events = []
    week_items, week_expected = [], []
    all_upd_rows = []
    upd_cal = []
    last_update = {}
    for c in cards:
        uid, name, s, a = c["uid"], c["name"], c["slug"], c["a"]
        full = c["full"]
        meta = metas.get(uid)
        events = roblox_api.fetch_events(uid)
        passes = roblox_api.fetch_passes(uid)
        # None means Roblox did not answer; [] means the game really has none.
        # Only the first is a reason to keep yesterday's page.
        if events is None:
            KEEP.update({f"events/{s}.html", f"updates/{s}.html"})
        if passes is None:
            KEEP.add(f"passes/{s}.html")
        # Pictures for the passes, fetched in one go per game. All of them, not
        # just the first few: the card list shows the cheapest passes, which are
        # not the ones Roblox happens to return first.
        pass_icons = roblox_api.fetch_asset_icons(
            [p.get("icon_id") for p in (passes or [])])
        # When the creators last changed this game, for the Updates notification.
        # metas comes from Roblox's own games endpoint, so this is their timestamp
        # rather than anything we worked out.
        if meta and meta.get("updated"):
            last_update[s] = int(meta["updated"])
        upcoming = [e for e in (events or []) if (e["end"] or e["start"] + 86400) >= now]
        for e in upcoming:
            all_events.append(dict(e, game=name, slug=s, icon=c["icon"]))
        # The "Remind me" files. Written before the pages that link to them, and
        # for every upcoming event rather than the handful this game's own page
        # shows, because /events lists far more of them.
        c["events"], c["upcoming"] = len(events or []), len(upcoming)
        # When each of this game's sub-pages last really changed, for its lastmod
        # and its article:modified_time. See content_day(). An event that has
        # already started is what the updates page lists, so that page moves when
        # one starts as well as when the creators announce it; `created` is the
        # announcement and `start` is the update itself, and the later of the two
        # is when the page gained the row. Roblox not answering leaves `events` or
        # `passes` as None and yesterday's page in place, so the fallback stands.
        past_ev = [e for e in (events or []) if e["start"] <= now]
        fallback = iso_day(a["last"])
        # No sub-page can have changed before we had any data for the game, which
        # is when it was first built. See content_day() for why that matters.
        floor = iso_day(a["first"])
        c["mod"] = {
            "events": content_day([e["created"] for e in (events or [])],
                                  now, fallback, floor),
            "updates": content_day([e["created"] for e in past_ev]
                                   + [e["start"] for e in past_ev],
                                   now, fallback, floor),
            "passes": content_day([p.get("created") for p in (passes or [])],
                                  now, fallback, floor),
        }
        vlabel, vcol, vtext, _ = verdict(a)
        pattern = update_pattern(events, a["spikes"], now)
        # For the This week section of /game-updates: what this game announced in the last 7 days, and
        # whether its usual rhythm puts the next one inside the next three days.
        week_items += [dict(e, game=name, slug=s) for e in (events or [])
                       if now - 7 * 86400 <= e["start"] <= now]
        # For the updates calendar on /game-updates (sitegen/feat_calendar.py):
        # every update that has started; update_days_json() keeps the last year.
        upd_cal += [(s, name, c["icon"], e) for e in (events or []) if e["start"] <= now]
        nxt_week = next_update(pattern, now)
        if nxt_week and nxt_week - now <= 3 * 86400:
            week_expected.append((nxt_week, name, s, pattern.get("hour") is not None))
        facts = week_facts(a["week"])
        c["facts"] = facts
        best_txt, quiet_txt = short_answer(name, facts)
        swing = swing_text(name, facts)

        play = (f'<a class="btn" href="https://www.roblox.com/games/{c["place"]}">'
                f'Play {html.escape(name)}</a>' if c["place"] and c["place"] > 1 else "")
        in_cat = c["genre"] in cats
        # At the top with the game rather than in the small print of the short
        # answer, which is where it used to hide.
        cat = (f'<p class="gcat"><a href="/category/{slug(c["genre"])}">'
               f'{html.escape(c["genre"])} games</a></p>' if in_cat else "")

        # The opening paragraph. Every number in it comes from our own samples, and the
        # wording keeps "about"/"typical" on the averages and "seen"/"recorded" on the
        # things we really observed, so an estimate is never dressed up as a fact.
        alias = ALIASES.get(s)
        aka = f' ({html.escape(alias)})' if alias else ''
        lead = (f'At our last check ({stamp(a["latest"][0])}) <b>{a["latest"][1]:,} people</b> '
                f'were playing {html.escape(name)}{aka}. It has about <b>{a["avg7"]:,} players</b> '
                f'at a typical moment, and we have seen as many as <b>{a["peak"]:,}</b> at once. ')
        if c.get("rank"):
            lead += f'That makes it <b>{rank_text(c, cat=False)}</b>. '
        if c.get("month_pos"):
            mp, ms = c["month_pos"]
            lead += (f'{"So far in " + ms["name"] + " it is" if ms["current"] else "In " + ms["name"] + " it was"} '
                     f'<a href="{ms["url"]}">#{mp} of the month&rsquo;s most played</a>. ')
        # The busiest and quietest hours used to be repeated here, word for word the
        # same shape on every game page, when the answer card a few lines down gives
        # them anyway. The week-on-week change says something about THIS game instead
        # (8 Dec 2026: game pages were ~60% sentences shared by every game page).
        t = a.get("trend")
        if t is not None:
            lead += ('Over the last 7 days it had about the same number of players as the '
                     'week before. ' if abs(t) < 5 else
                     f'Over the last 7 days it had about <b>{abs(t):.0f}% '
                     f'{"more" if t > 0 else "fewer"} players</b> than the week before. ')
        lead += (f'Worked out from {c["samples"]:,} player counts taken since '
                 f'{when(a["first"])}.')
        # Creators rename their games for every holiday. We use the core name so the
        # address and the heading stay put, and say what Roblox is calling it today.
        if full != name:
            lead += (f'<br><span class="small">Listed on Roblox right now as '
                     f'&ldquo;{html.escape(full)}&rdquo;.</span>')

        # Back goes to this game's category when it has one, so the button lands
        # somewhere useful even for a visitor who arrived straight from Google.
        where = ((f'/category/{slug(c["genre"])}', f'{c["genre"]} games')
                 if in_cat else ("/", "All games"))
        trail = [("All games", "/")]
        if in_cat:
            trail.append((f'{c["genre"]} games', f'/category/{slug(c["genre"])}'))
        thin = not index_ok(c)

        faq, qa = faq_html(c, a, facts, meta, pattern)
        hist_b = anchor(span(history_html(name, a), 8), "history")

        # Everything about this game's updates gets its own page, reached from the
        # row of buttons at the top of the game page.
        upd = updates_html(name, events, meta, a["spikes"], now, pattern)
        if upd:
            # Right under that page's own heading, where somebody reading about this
            # game's updates is already looking.
            upd = upd.replace(
                "</h2>", "</h2>" + updates_bell() + next_update_line(), 1)

        # ---- the three sections that are now pages of their own.
        # Each is built first so the row of buttons on the game page can link only to
        # the ones that actually have something on them.
        cal_b = calendar_html(name, events, now)
        par_b = parents_html(passes, pass_icons)
        # "events" is whether this game has EVER had one, not whether it has one
        # now, and that is a fix rather than a looseness.
        #
        # The page used to exist only while something was upcoming, so when a
        # game's last event finished the page was deleted by prune() and its
        # address started answering 404 - an address that had been in the sitemap
        # and that Google had been asked to index. Measured 23 Nov 2026 against
        # the live sitemap: 122 events pages were listed and this build writes 83,
        # so **42 of them would have gone to 404**, and that has been happening on
        # every build since the pages were split out. A Roblox event runs about
        # six and a half days, so the churn is constant.
        #
        # The page stays now, showing the "nothing planned right now" state that
        # calendar_html already wrote for exactly this case, plus the habits card
        # saying how often this game's creators usually run one - which is a
        # better answer to "when is the next X event" than a 404 is. It carries
        # noindex and leaves the sitemap while it is empty, the same rule the
        # updates and passes pages follow, so nothing thin is offered to Google.
        #
        # A game that has never had an event still gets no page: there is no
        # address to protect and nothing to say on it.
        # bool(events) is whether Roblox is listing any today, which is not the same
        # question as whether this game has ever had an events page. Roblox's
        # virtual-events endpoint only reaches back so far, so a game whose events
        # have all aged out answers with an empty list and the page would vanish
        # again - which is exactly what /events/durian-garden did, on an address
        # Google had indexed. The history remembers, so the page stays.
        if events:
            had_events_now.append(uid)
        # Three ways to know this game should have an events page: Roblox is
        # listing some now, the history remembers it did, or we have already
        # published one. The third is what catches a game whose events aged out
        # before the history existed - see update_history.
        has = {"updates": bool(upd),
               "events": bool(events) or str(uid) in hist["had_events"]
                         or os.path.exists(f"docs/events/{s}.html"),
               "passes": bool(par_b), "questions": bool(faq)}
        # The sitemap only asks Google to look at a page that has something on it.
        for folder, yes in has.items():
            c["has_" + folder] = yes
        # An updates page for a game whose creators have announced no updates at all
        # is about 200 words: the date the game last changed, and perhaps a spike or
        # two. Google crawled several of those in Nov 2026 and declined to index them,
        # and a pile of near-empty pages counts against the whole site. So it stays
        # on the site and in the game's tabs, but is kept out of Google and out of
        # the sitemap until the first update arrives. One or two updates is enough
        # to keep it: /updates/anime-adventures had a single update and was already
        # being found for "when is anime adventures update".
        n_updates = sum(1 for e in (events or []) if (e["end"] or e["start"] + 86400) < now)
        c["no_updates"] = n_updates == 0
        # The same rule, for the same reason, applied to the page that lists what a
        # game sells. A game with no game passes gets a "What costs money" page of
        # three sentences - "This game sells no game passes right now", the note
        # about one-time items and the note about Roblox Parental Controls - and
        # those three sentences are IDENTICAL on every such page: measured on
        # 23 Nov 2026, 23 of the 148 passes pages, all 100 to 120 words, differing
        # only in the game's name. That is a near-duplicate page, which is worse
        # than a thin one. It stays on the site and in the game's tabs, because
        # "nothing to buy here" is a real answer for a parent, but it is not
        # something to ask Google to list 23 copies of.
        c["no_passes"] = not passes
        c["no_events"] = not upcoming
        # Which of the side pages are worth asking Google to index. One dict, read
        # both by the noindex= on each page and by the sitemap, so the two cannot
        # disagree. Search Console (28 days to 5 Dec 2026) was the evidence:
        # questions 538 impressions / 1 click over 112 pages, events 848 / 13 over
        # 50, passes 707 / 7 over 70, against updates 10,459 / 95.
        # - questions: never. ~90% template, and 96% of its numbers are already on
        #   the game page, so it was competing with that page for its own searches.
        #   The page stays, and so do the links to it.
        # - events: something upcoming AND enough of its own (EVENTS_MIN_OWN).
        # - passes: at least PASSES_MIN passes AND PASSES_MIN_OWN creator words.
        c["index_side"] = {
            "updates": not (thin or not upd or c["no_updates"]),
            "events": not (thin or c["no_events"])
                      and events_own_words(name, events, now) >= EVENTS_MIN_OWN,
            "passes": not (thin or c["no_passes"]) and len(passes) >= PASSES_MIN
                      and passes_own_words(passes) >= PASSES_MIN_OWN,
            "questions": False,
        }

        if has["events"]:
            write(f"events/{s}.html", side_page(
                c, "events",
                # A countdown is only promised when there is something to count
                # down to; with nothing planned the page is the past events and the
                # habits card, so the title says that instead.
                (seo_title(*([f"{name} Events: Next Event Date & Countdown",
                              f"{name} Events: Next Event & Countdown",
                              f"Next {name} Event & Countdown",
                              f"{name} Events & Countdown"] if upcoming else
                             [f"{name} Events: Calendar & Past Events",
                              f"{name} Events Calendar"])
                           + [f"{name} Events"]),
                 f"{name} events",
                 clip(f"Every event the creators of {name} have announced on Roblox, when "
                      f"each one starts in your own timezone, and how long it runs."),
                 "Events"),
                f"Every event the creators have put on Roblox&rsquo;s calendar for "
                f"{html.escape(name)}, with a live countdown to the next one.",
                checked_line(now, "events")
                # The site-wide calendar opened on just this game (feat_calendar.py).
                + (f'<p class="small calink"><a href="/events?game={s}">See '
                   f'{html.escape(name)}&rsquo;s events on the calendar</a></p>'
                   if upcoming else "")
                # The past ones are listed on the updates page; this page keeps
                # what is coming and the habits, and points at the rest.
                + cal_b + event_habits(name, events, now)
                + past_events_link(name, s, events, now),
                play, trail,
                extra_schema=event_schema(c, upcoming, now),
                # This page has the events bell on it and the countdown to the next
                # one, so it needs what drives both. The other two side pages have
                # neither and stay as plain documents.
                tail=(f'<script>window.PT_GAME='
                      f'{jsdata({"s": s, "n": name, "i": c["icon"] or ""})};</script>'
                      f'<script>{SHARED_JS}ptCountdowns();</script>'
                      f'<script>{PUSH_JS}</script>'),
                noindex=not c["index_side"]["events"], modified=c["mod"]["events"], have=has))

        # Every side page's button row holds a "Notify me" slot (data-bell="all"),
        # and only PUSH_JS fills it. Costs and Questions used to load no script, so
        # the slot sat empty - holding its reserved width open - and Save floated on
        # its own a button's width from Play. Loading it here makes the row the same
        # on all five tabs. PT_GAME tells it which game the page is about.
        bell_tail = (f'<script>window.PT_GAME='
                     f'{jsdata({"s": s, "n": name, "i": c["icon"] or ""})};</script>'
                     f'<script>{PUSH_JS}</script>')

        if has["passes"]:
            write(f"passes/{s}.html", side_page(
                c, "passes",
                (seo_title(*([f"{name} Game Passes and Prices in Robux",
                              f"{name} Game Pass Prices in Robux",
                              f"{name} Game Pass Prices (Robux)",
                              f"{name} Game Pass Prices"] if passes else
                             [f"{name} Game Passes: What Costs Money"])
                           + [f"{name} Game Passes"]),
                 f"What costs money in {name}",
                 clip(f"Every {name} game pass, what the creators say it contains, and the "
                      f"price in Robux and in dollars. Written for parents."),
                 "What costs money"),
                f"Every game pass the creators sell for {html.escape(name)}, what they say "
                f"each one contains, and the price in Robux and in dollars.",
                par_b, play, trail,
                extra_schema=[passes_schema(name, passes, s)],
                noindex=not c["index_side"]["passes"], modified=c["mod"]["passes"], have=has,
                tail=bell_tail))

        if has["questions"]:
            write(f"questions/{s}.html", side_page(
                c, "questions",
                # "Is X dead?" and nothing the game page's own title chases, and the
                # same every build - see questions_titles(). The page is noindex.
                (seo_title(*questions_titles(name)),
                 f"{name} questions",
                 clip(f"The questions people ask about {name}, answered with the player "
                      f"counts we have taken ourselves."),
                 "Questions"),
                f"The things people ask about {html.escape(name)}, answered from the "
                f"player counts we take ourselves.",
                faq, play, trail,
                extra_schema=faq_schema(qa),
                noindex=not c["index_side"]["questions"], modified=iso_day(a["last"]), have=has,
                tail=bell_tail))
        body = (GAME.replace("__ICON__", thumb(name, c["icon"], icon_alt(name), eager=True))
                .replace("__LEAD__", lead)
                .replace("__BEST__", best_txt)
                .replace("__QUIET__", quiet_txt)
                # Not inside #best or #quiet: the browser rewrites both of
                # those in the visitor's own timezone, and this sentence has
                # no clock in it to rewrite.
                .replace("__SWING__",
                         f'<p class="swing">{swing}</p>' if swing else "")
                .replace("__FACTS__", facts_html(c, a, facts, meta))
                .replace("__HOURS__", hours_table_html(name, a["week"]))
                .replace("__HISTORY__", hist_b)
                .replace("__SESSSPAN__", "sp4" if hist_b else "")
                .replace("__GTABS__", game_tabs(s, has))
                .replace("__CAT__", cat)
                .replace("__PLAY__", play)
                .replace("__SLUG__", s)
                .replace("__SITE__", html.escape(SITE))
                .replace("__VLABEL__", vlabel).replace("__VCOL__", vcol).replace("__VTEXT__", vtext)
                # Somebody asking "is it dead?" usually has the next question too -
                # how many play it, how many visits - and the questions page answers
                # those. Linked from here with the words they searched.
                .replace("__DEADMORE__",
                         f'<p class="small" style="margin:10px 0 0"><a href="/questions/{s}">'
                         f'More questions about {html.escape(name)} answered</a></p>'
                         if has["questions"] else "")
                .replace("__SPARK__", sparkline(a["daily"], a["spikes"]))
                .replace("__ABOUT__", about_game_html(name, meta))
                .replace("__SIMILAR__", similar_html(c, cards))
                .replace("__GAMEINFO__", jsdata({"s": s, "n": name, "i": c["icon"] or ""}))
                .replace("__SHARED__", SHARED_JS)
                .replace("__FAVJS__", FAV_GAME)
                .replace("__NOTIFY__", NOTIFY_HTML)
                .replace("__PUSHJS__", PUSH_JS)
                # ptCountdowns() drives the "Next event in ..." line on the event
                # calendar. The quiet-window countdown in GAME_JS keeps its own
                # ticker, because that one also re-decides which hour it is
                # aiming at every five minutes.
                .replace("__JS__",
                         GAME_JS.replace("__DATA__", jsdata(a["week"])) + "ptCountdowns();")
                # __NAME__ last: it appears inside several of the blocks above.
                .replace("__NAME__", html.escape(name)))

        # The description leads with what the searches ask: how many updates, the
        # latest one, and when the next is likely.
        past_ev = sorted((e for e in (events or []) if (e["end"] or e["start"] + 86400) < now),
                         key=lambda e: -e["start"])
        started_ev = sorted((e for e in (events or []) if e["start"] <= now),
                            key=lambda e: -e["start"])
        ahead_ev = sorted((e for e in (events or []) if e["start"] > now),
                          key=lambda e: e["start"])
        nxt = next_update(pattern, now)
        # What each past update did to the player count, measured from our own
        # readings (see update_impact). Read here rather than kept from the first
        # pass, which would hold every game's readings in memory at once.
        impact = update_impact(
            db.execute("SELECT ts,playing FROM samples WHERE universe_id=? ORDER BY ts",
                       (uid,)).fetchall(), events, now)
        upd_page = updates_html(name, events, meta, a["spikes"], now, pattern,
                                impact=impact, top=False)
        # Facts first, in the order the searches ask them (2 Dec and 8 Dec 2026):
        # how many updates are listed ("X updates in order", "X update log"), the
        # latest and its date, then when the next is announced or expected.
        # "Listed", never "all": Roblox's events endpoint only reaches back so far.
        # Never "patch notes": what we list is what the creators announced as
        # events, and we hold no patch notes to claim.
        n_upd = len(past_ev)
        upd_desc = fit_desc(
            (f"{n_upd} {name} updates listed in order." if n_upd > 1
             else f"{name} update log, in order."),
            [f"Latest: {started_ev[0]['title']} ({when(started_ev[0]['start'])})."
             if started_ev else "",
             (f"Next on the calendar: {when(ahead_ev[0]['start'])}." if ahead_ev else
              f"Next update expected {when(nxt)}." if nxt else ""),
             f"The first is from {when(past_ev[-1]['start'])}." if n_upd > 1 else ""],
            "Update log and changelog.")
        has_next = bool(nxt or ahead_ev)
        write(f"updates/{s}.html", page(
            # "Next Update" only when the page can say when that is likely, from an
            # announced event or the usual rhythm. "Update Log" leads because that
            # is how most of the searches arriving here are worded; "Updates in
            # Order" is the other half of them.
            seo_title(*([f"{name} Update Log: Updates in Order & Next Update",
                         f"{name} Update Log & Next Update"] if has_next else [])
                      + [f"{name} Update Log: Updates in Order",
                         f"{name} Updates in Order",
                         f"{name} Update Log",
                         f"{name} Updates"]),
            f'<div class="ghead rise">{thumb(name, c["icon"], icon_alt(name), eager=True)}<div>'
            f'<h1>{html.escape(name)} updates in order</h1>'
            + upd_lede(name, started_ev, ahead_ev, nxt, n_upd) +
            f'<div class="actions">{play}<span data-bell="all"></span>'
            f'<button class="fav" id="fav" data-s="{s}" aria-pressed="false">'
            f'&#9734; Save</button>{SHARE_BTN}</div>'
            f'{game_tabs(s, has, "updates")}</div></div>'
            + checked_line(now)
            # The answer first: what is announced, the latest one, the usual rhythm.
            + next_update_card(name, s, events, pattern, meta, now,
                               events_page=has["events"])
            # The updates calendar on /game-updates, opened on just this game. Only
            # when it has an update inside the calendar's year (feat_calendar.py).
            + (f'<p class="small calink"><a href="{ALL_UPDATES_URL}?game={s}">See '
               f'{html.escape(name)}&rsquo;s updates on the calendar</a></p>'
               if any(now - UPD_MONTHS * 30 * 86400 <= e["start"] <= now for e in (events or []))
               else "")
            + (upd_page or '<div class="card"><p class="none">The creators have not announced any '
                           'updates on Roblox for this game yet, and we have not been watching long '
                           'enough to spot a jump in players. Check back soon.</p></div>')
            # Upcoming events have their own page now; the answer card above names
            # the next one and links there, so the list is not repeated here.
            + similar_updates_html(c, cards, latest_update, now)
            + f'<p><a href="/game/{s}">&larr; Back to {html.escape(name)}</a> &middot; '
              f'<a href="{ALL_UPDATES_URL}">All Roblox game updates</a></p>'
            + f'<script>{SHARED_JS}</script>'
            + f'<script>var P={jsdata(pattern)};'
            + PATTERN_JS + LOCAL_TIME_JS + 'ptCountdowns();</script>'
            + f'<script>window.PT_GAME={jsdata({"s": s, "n": name, "i": c["icon"] or ""})};</script>'
            # The Updates bell lives on this page, so the notification code has to be
            # here too. PT_GAME above it is what tells it which game it is looking at.
            + f'<script>{PUSH_JS}</script>',
            upd_desc,
            wide=True, banner=c["banner"],
            canon=f"/updates/{s}", image=c["banner"] or c["icon"] or "",
            schema=[x for x in [updates_schema(name, past_ev, s)] if x],
            trail=trail + [(f"{name} player count", f"/game/{s}"),
                           ("Updates in order", f"/updates/{s}")],
            # An update page with nothing on it is a thin page, so we keep it on the
            # site (the button still works) but ask Google not to list it.
            noindex=thin or not upd or c["no_updates"], modified=c["mod"]["updates"]))
        # For /game-updates, the hub that links every updates page we ask Google to
        # index. Exactly the pages the line above leaves indexable, no more.
        if not (thin or not upd or c["no_updates"]) and past_ev:
            all_upd_rows.append({"slug": s, "name": name, "start": past_ev[0]["start"],
                                 "title": past_ev[0]["title"], "n": len(past_ev)})

        write(f"game/{s}.html", page(
            # The first choice is the ONE variable being tested for click-through
            # (2 Dec 2026): the best time to play is what no other player-count
            # site offers. Everything after it is the chain that was there before,
            # so a name too long for it falls back exactly as it used to. Judge it
            # on 28 days of Search Console CTR before changing anything else here.
            seo_title(*([f"{name} ({alias}) Player Count, Peak & Best Time to Play",
                         f"{name} ({alias}) Player Count Today, Peak & Graph",
                         f"{name} ({alias}) Player Count & Peak"] if alias else [])
                      + [f"{name} Player Count, Peak & Best Time to Play",
                         f"{name} Player Count Today, Peak & Graph",
                         f"{name} Player Count, Peak & Graph",
                         f"{name} Player Count & Peak",
                         f"{name} Player Count Today",
                         f"{name} Player Count"]), body,
            # Leads with the numbers people search for in their own words - how many
            # right now, the record, the lowest - so the snippet answers the search.
            fit_desc(f"{a['latest'][1]:,} people were playing {name}"
                     + (f" ({alias})" if alias else "") + " at our last check.",
                     [f"Peak: {a['peak']:,}.",
                      f"#{c['rank'][0]} of {c['rank'][1]} games we track."
                      if c.get("rank") else "",
                      f"Lowest this week: {a['low7'][1]:,}." if a["low7"] else "",
                      f"{short(meta['visits'])} visits."
                      if meta and meta.get("visits") else ""],
                     "Player count graph, busiest hours and best time to play."),
            wide=True, banner=c["banner"], back=where, canon=f"/game/{s}",
            image=c["banner"] or c["icon"] or "", trail=trail + [(name, f"/game/{s}")],
            # The questions and the events are written out on their own pages now,
            # so their structured data went with them: a FAQPage block on a page that
            # does not show the questions would be describing content that is not
            # there.
            schema=game_schema(c, a, meta, []),
            noindex=thin, modified=iso_day(a["last"])))

    print(f"Built {len(cards)} game pages.")

    # ---- the data file the Compare and Plan pages load
    write("data.json", json.dumps({
        "built": now,
        "games": [{"s": c["slug"], "n": c["name"], "i": c["icon"] or "", "a": c["avg"],
                   "t": c["trend"], "g": c["genre"], "m": c["week"]}
                  for c in sorted(cards, key=lambda c: c["name"].lower())]},
        separators=(",", ":")))

    # ---- category pages
    cat_pages = []
    cat_info = []          # (genre, address, games, thin) for the /genres hub
    cat_index = []         # the category addresses worth a place in the sitemap
    # Worked out once: every category page compares its own rhythm against it.
    all_share = share_week(cards)
    for g in sorted(cats):
        cg = [c for c in cards if c["genre"] == g]
        if not cg:
            continue
        cat_pages.append((g, f"/category/{slug(g)}"))
        count = f'{len(cg)} game{"s" if len(cg) != 1 else ""}'
        biggest = cg[0]
        cat_body = (
            f'<div class="hero"><h1>{html.escape(g)} Roblox games: player counts and '
            f'best times to play</h1><p class="lede">Live-tracked player counts for '
            f'{count} popular {html.escape(g.lower())} games on Roblox. '
            f'{html.escape(biggest["name"])} is the busiest, with about '
            f'{biggest["avg"]:,} players at a typical moment. '
            f'Pick a game to see its week, its events and its updates.</p></div>'
            + ask_html(f'Showing all {count}, most popular first.')
            + row_head("", f'<span class="mut small">{count}</span>')
            + grid(cg, "all")
            + table_of(cg)
            + category_rhythm(g, cg, all_share)
            + f'<p><a href="/">&larr; All Roblox player counts</a> &middot; '
              f'<a href="{GENRES_URL}">Every genre</a></p>')
        # Thin: too few games to be a list, or too few words to be a page. It stays
        # on the site and in /genres, but asks Google not to list it.
        thin = len(cg) < CAT_MIN_GAMES or page_words(cat_body) < CAT_MIN_WORDS
        cat_info.append((g, f"/category/{slug(g)}", cg, thin))
        if not thin:
            cat_index.append(f"/category/{slug(g)}")
        write(f"category/{slug(g)}.html", page(
            seo_title(f"{g} Roblox Games: Player Counts & Best Times",
                      f"{g} Roblox Games by Player Count"),
            cat_body + ask_js(cg),
            clip(f"Player counts for {len(cg)} {g.lower()} games on Roblox, and when each one "
                 f"is busiest and quietest. Updated four times a day."),
            wide=True, banner=biggest["banner"], canon=f"/category/{slug(g)}",
            image=biggest["banner"] or biggest["icon"] or "",
            trail=[("All games", "/"), ("Genres", GENRES_URL),
                   (f"{g} games", f"/category/{slug(g)}")],
            schema=[item_list(cg, f"{g} Roblox games by player count")],
            noindex=thin))
    if cat_info:
        write("genres.html", genres_page(cat_info, cards, now))
        print("Category pages kept out of the sitemap as thin: "
              + (", ".join(g for g, _, _, t in cat_info if t) or "none"))
    pills = "".join(f'<a href="{u}">{html.escape(g)}</a>' for g, u in cat_pages)
    # One more pill to the hub of all of them, which also says what each holds.
    if cat_info:
        pills += f'<a href="{GENRES_URL}">All genres</a>'


    # ---- homepage
    # The readings count used to print here as well, as the reason to believe the
    # rest of the site. The owner would rather the page opened on the thing itself,
    # and nothing a search engine ranks on goes with it: the games tracked is still
    # in the lede, and every game page writes its own sample count out in full,
    # which is where anybody checking our working would look.
    top = cards[0] if cards else None
    body = (
        # Led by updates since 2 Dec 2026 - see latest_updates_html() for the
        # measurement. "In order" is in it on purpose: it is the exact shape people
        # type ("dandys world updates in order", "all adopt me updates in order").
        '<div class="hero rise"><h1>Roblox game <em>updates</em> in order, plus player counts</h1>'
        # One line, then the numbers underneath in small type. It was a four-line
        # paragraph that said the same thing three ways; the two numbers are still
        # here because they are the reason to believe the rest of the site, but they
        # are not what somebody arriving needs to read first.
        # "Update lists", not "every update": a list is only as long as what the
        # creators chose to post, and some post almost nothing - Anime Adventures is
        # on update 21.5 by its own name and has one event on Roblox. Busy and quiet
        # stay in this sentence: nobody searches for them, but they are what this
        # site can tell you that nobody else can.
        f'<p class="lede">Update lists for {len(cards)} Roblox games, in order, and when '
        f'each one is busy or quiet.</p>'
        f'</div>'
        '<input id="s" type="search" placeholder="Search for a game" aria-label="Search for a game">'
        # Phone only. On a computer these three are in the bar at the top of every
        # page; a phone's bar has no room for them, so on a phone they sit here, on
        # the page everybody starts on, directly under the search box.
        '<nav class="homenav" aria-label="Find games">'
        '<a href="/?for=busy" data-hn="busy">Busy now</a>'
        '<a href="/?for=quiet" data-hn="quiet">Quiet now</a>'
        '<a href="/popular" data-hn="popular">Popular</a></nav>'
        # Under the search box rather than above it: somebody who came for one game
        # should still find the box first.
        + latest_updates_html(cards, latest_update, now)
        + ask_html()
        # The categories used to be a bare row of pills under the chooser, with nothing
        # saying what they were. On a phone they wrapped onto five lines, which read as
        # clutter rather than as a list you could use.
        + f'<h2 style="margin-top:22px">Browse by category</h2><div class="pills">{pills}</div>'
        '<section id="favs" hidden>' + row_head("Your saved games") +
        '<ul class="grid" id="favgrid"></ul></section>'
        + row_head("All games", f'<span class="mut small">{len(cards)} games</span>')
        + grid(cards, "all")
        # "What you can do here" was a list of the same links the panel holds, on the
        # page that needs them least: somebody on the homepage has the menu button a
        # thumb away. Taken out 17 Nov 2026 at the owner's request. The footer still
        # carries every one of them, so none of it is hidden from a search engine.
        + ('<h2 style="margin-top:30px">Where the numbers come from</h2>'
           '<div class="card"><p>Roblox shows how many people are in each game right now. '
           'We write that number down for every game on our list, about three times an hour, and '
           'we keep it. Roblox does not. It only ever shows you right now, never last Tuesday. '
           'Add our readings up by hour and by day and you can see each game\'s week. Compare '
           'one week with the next and you can see whether a game is growing or shrinking.</p>'
           # Said plainly, including the limit, because the lists are now the first
           # thing on the page and a short one should not read as us losing data.
           '<p>The update lists come from the game makers. Roblox lets them post events '
           'on their game, and most use those to say what changed. We put them in order. '
           'If the makers of a game never post them, its list will be short.</p>'
           '<p class="mut small">An average is our best guess, worked out from the readings we '
           'took. A highest player count is different: that is one real reading we saw. Nothing '
           'here says whether a game is good, fair or safe for a child.</p></div>')
        + ask_js(cards))
    write("index.html", page(
        # "Best Times to Play" left the title on 2 Dec 2026: it did not appear once in
        # the top 100 searches reaching the site, while updates were three quarters
        # of them. Player counts stay - "<game> player count" is the second thing
        # people genuinely type.
        f"Roblox Game Updates in Order & Player Counts | {SITE}", body,
        clip(f"Update lists for {len(cards)} Roblox games in the order they came out, "
             f"with what the creators wrote, plus player counts and when each game is "
             f"busy or quiet."),
        wide=True, nav="home", back=None, canon="/",
        # Deliberately NOT the biggest game's icon, which is what this used to be:
        # the same reasoning that keeps a game's artwork off the homepage banner.
        # The default brand card applies.
        schema=[{"@type": "WebSite", "name": SITE, "url": abs_url("/"),
                 "description": ("Update lists, player counts and the best times to play "
                                 "for popular Roblox games, updated four times a day."),
                 "inLanguage": "en",
                 "publisher": {"@type": "Organization", "name": SITE, "url": abs_url("/")}}],
        modified=iso_day(now)))   # nowhere to go back to

    # ---- the pages across the top
    up = sorted([c for c in cards if c["trend"] is not None and c["trend"] >= 5],
                key=lambda c: -c["trend"])
    down = sorted([c for c in cards if c["trend"] is not None and c["trend"] <= -5],
                  key=lambda c: c["trend"])
    none = ('<p class="none">None right now. We compare the last 7 days with the 7 days before, so games '
            'need two weeks of player counts first.</p>')

    list_page("popular", seo_title("Most Played Roblox Games by Player Count"),
              "Most played Roblox games right now",
              f"All {len(cards)} games we track, ranked by how many people are in the game at a "
              f"typical moment over the last 7 days.",
              cards,
              "Roblox game rankings by live player count: the most played games we track, "
              "with typical and peak players for each. Updated four times a day.",
              extra=f'<p class="mut small">Looking for a whole month? See the '
                    f'<a href="{MONTH_URL}">most popular Roblox games by month</a>. '
                    f'The highest counts we have ever seen are on '
                    f'<a href="/records">player count records</a>.</p>',
              listname="Most played Roblox games by typical player count")
    list_page("growing", seo_title("Roblox Games Growing Fastest This Week"),
              "Roblox games that are growing",
              "These games have more players than they did a week ago. We compare the last "
              "7 days of player counts with the 7 days before, four times a day.",
              up,
              "Which Roblox games are gaining players this week, measured from our own "
              "player count history.",
              extra=chart_bias(cards, up, down, falling=False),
              listname="Roblox games gaining players this week")
    list_page("shrinking", seo_title("Roblox Games Losing Players This Week"),
              "Roblox games that are shrinking",
              "These games have fewer players than they did a week ago. Losing players does "
              "not mean a game is bad, and most of them are still busy at peak times.",
              down,
              "Which Roblox games are losing players this week, measured from our own "
              "player count history.",
              extra=chart_bias(cards, up, down, falling=True),
              listname="Roblox games losing players this week", ask=True)

    rows = "".join(
        f'<tr><td><a href="/game/{c["slug"]}">{html.escape(c["name"])}</a></td>'
        f'<td>{c["avg"]:,}</td><td>{trend_short(c["trend"]) or "<span class=mut>steady</span>"}</td></tr>'
        for c in up[:10] + down[:10])
    write("trending.html", page(
        seo_title("Trending Roblox Games: Gainers and Losers"),
        '<div class="hero"><h1>Trending Roblox games this week</h1>'
        # "Every night" was true when the build ran once a night. It has run four
        # times a day since Nov 2026, and this page's own meta description already
        # said so - the visible lede was the last place that had not been moved.
        '<p class="lede">Four times a day we compare the last 7 days of player counts with the 7 days before. '
        'These are the games that moved the most.</p></div>'
        + row_head("Biggest gainers") + (grid(up[:12]) if up else none) +
        row_head("Biggest losers") + (grid(down[:12]) if down else none)
        + (f'<h2 style="margin-top:28px">The numbers</h2><div class="wrap"><table class="tbl">'
           f'<thead><tr><th>Game</th><th>Typical players</th><th>vs last week</th></tr></thead>'
           f'<tbody>{rows}</tbody></table></div>'
           if rows else "")
        + '<p><a href="/">&larr; All Roblox player counts</a></p>',
        "Which Roblox games gained and lost the most players this week, worked out from our "
        "own player count history and updated four times a day.",
        wide=True, nav="trending", canon="/trending",
        trail=[("All games", "/"), ("Trending", "/trending")],
        schema=[item_list(up[:12], "Roblox games trending up this week")] if up else None,
        noindex=not (up or down), modified=iso_day(now)))

    # ---- most popular games by month (sitegen/monthly.py): the hub, one page per
    # month at a permanent address, and the sitemap entries for the ones worth
    # indexing, which the sitemap below picks up.
    month_sitemap = write_month_pages(db, cards, now)

    # ---- site-wide event calendar
    all_events.sort(key=lambda e: e["start"])
    live = [e for e in all_events if e["start"] <= now]
    soon = [e for e in all_events if e["start"] > now]

    def ev_list(items):
        out = []
        # Every event, not the first 40: the calendar above the list is built
        # from these rows (sitegen/feat_calendar.py), and 40 upcoming ones only
        # reached a day and a half ahead. data-a/data-z/data-i are its inputs.
        for e in items:
            out.append(f'<li class="{"live" if e["start"] <= now else "soon"}" '
                       f'data-s="{e["slug"]}" data-a="{int(e["start"])}" '
                       f'data-z="{int(e["end"] or e["start"])}" '
                       f'data-i="{html.escape(e.get("icon") or "")}">'
                       f'<b><a href="/game/{e["slug"]}">{html.escape(e["game"])}</a>: ' 
                       f'{html.escape(e["title"])}</b>'
                       + (f'<span class="d esub">{html.escape(e["subtitle"])}</span>'
                          if says_something(e["subtitle"]) else "")
                       + f'<span class="d">'
                       + (f'Happening now, ends {when(e["end"] or e["start"])}' if e["start"] <= now
                          else f'Starts {when(e["start"])}')
                       # The game's own events page has every one of its events
                       # and a countdown to the next, which is where somebody
                       # reading this row goes next. Every game on this list has
                       # one, because an upcoming event is what makes it.
                       + f' &middot; <a href="/events/{e["slug"]}">All '
                         f'{html.escape(e["game"])} events</a>'
                       + '</span>'
                       # Filled in by PUSH_JS, and empty for anybody it cannot help.
                       # This is where somebody decides they want telling about a
                       # game: before this, the only bells on the site were on the
                       # game's own pages, which is a place they had to go and find.
                       + f'<span class="evbell" data-bell="events" '
                         f'data-s="{e["slug"]}" data-short></span>'
                       + '</li>')
        return f'<ul class="evt">{"".join(out)}</ul>' if out else ""

    # ---- the one updates hub: this week first, then every game's update log.
    # /roblox-updates was a page of its own until 3 Dec 2026 and is now the first
    # section here; worker/index.js 301s the old address to this one.
    wk_body, wk_n = week_updates_page(week_items, week_expected, cards, now)
    upd_json, upd_games = update_days_json(upd_cal, now)
    write(UPD_FILE, upd_json)
    au_body, au_n, au_schema = all_updates_page(all_upd_rows, now, wk_body, wk_n,
                                                cal_shell("updates") if upd_games else "",
                                                biggest_updated_html(week_items, cards, now))
    write("game-updates.html", page(
        seo_title("Roblox Game Updates This Week & Every Update Log",
                  "Roblox Game Updates This Week & Update Logs",
                  "Roblox Game Updates"),
        au_body,
        fit_desc(f"Every Roblox game update from the last 7 days, newest first, then "
                 f"update logs for {au_n} Roblox games.",
                 ["Each one lists every update in order.",
                  "Refreshed four times a day."], ""),
        canon=ALL_UPDATES_URL, noindex=not (au_n or wk_n), modified=iso_day(now),
        schema=[au_schema] if au_n else None,
        tail=(CAL_CORE + CAL_UPDATES_JS) if upd_games else "",
        trail=[("All games", "/"), ("Game updates", ALL_UPDATES_URL)]))
    # The old file is at the top level, which prune() never touches, and Cloudflare
    # serves a file before the worker runs - so while it existed the 301 could not.
    if os.path.exists(f"{OUT}/roblox-updates.html"):
        os.remove(f"{OUT}/roblox-updates.html")

    write("events.html", page(
        seo_title("Roblox Events Today & Next: Game Events Calendar",
                  "Roblox Events Today & Next"),
        '<div class="hero"><h1>Roblox events today and coming up</h1><p class="lede">Events and updates the game creators '
        'themselves have put on the Roblox calendar, for every game we track. Expect these hours to be busy.</p></div>'
        + biggest_events_html(live, cards, now)
        # The month calendar, then the day it has selected, then the full list it
        # is built from, folded (sitegen/feat_calendar.py says why each is so).
        + (cal_shell("events") if live or soon else "")
        + '<section id="myevts" class="myev" hidden><h2 style="margin-top:22px">Your saved games</h2>'
        '<ul class="evt"></ul>'
        '<p class="mut small">The bell on a row tells your browser about that '
        'game&rsquo;s events, about fifteen minutes before one starts. '
        '<a href="/notifications">All of yours are here</a>.</p></section>' 
        + ((f'<details class="evall" id="evall"><summary>Every event as a list '
            f'({len(live) + len(soon)})</summary>'
            + (f'<h2 style="margin-top:22px">Roblox events happening now</h2>{ev_list(live)}' if live else "")
            + (f'<h2 style="margin-top:26px">Next Roblox events</h2>{ev_list(soon)}' if soon else "")
            + '</details>' + CAL_CORE + CAL_EVENTS_JS) if live or soon else "")
        + ("" if live or soon else '<p class="none">No events are listed right now. Creators usually '
                                   'announce them a few days ahead, so check back soon.</p>')
        + '<p><a href="/">&larr; All Roblox player counts</a></p>',
        clip(f"Roblox events today: {len(live)} happening now and {len(soon)} coming up across "
             f"{len(cards)} games, with the dates they run. The next Roblox events, updated four "
             f"times a day."),
        nav="events", canon="/events",
        tail=MYEVTS_JS + f'<script>{PUSH_JS}</script>',
        trail=[("All games", "/"), ("Events", "/events")],
        schema=[events_hub_schema(soon, cards, now)],
        noindex=not (live or soon), modified=iso_day(now)))

    # ---- compare two games
    write("compare.html", page(
        seo_title("Roblox Game Comparison: Compare Player Counts"),
        '<div class="hero"><h1>Compare two Roblox games</h1><p class="lede">Put two games side by side, hour by hour, '
        'to answer things like &ldquo;which one is less crowded on Saturday?&rdquo;</p></div>'
        # NOT hidden, for the reason the /plan card is not: hiding the whole tool
        # until data.json arrived meant the page drew short, and the games table
        # under it then jumped down most of a screen when the data landed - a
        # measured layout shift of 0.58 on a phone in every run, nearly six times
        # Google's limit. The controls are plain markup and are drawn at once; the
        # day buttons are written out here rather than made by script, and the
        # boxes the script fills (#verdict, #nums, the legend) hold their height
        # from the start in the stylesheet. The loading line lives inside #verdict,
        # so taking it away moves nothing either.
        '<div class="card" id="cmp"><div class="two">'
        '<label>First game<br><select class="sel" id="ga"></select></label>'
        '<label>Second game<br><select class="sel" id="gb"></select></label></div>'
        '<div class="days" id="days">'
        + "".join(f'<button aria-label="{d}" aria-pressed="false">{d[:3]}</button>' for d in DAYS)
        + '</div><div class="legend"><i style="background:var(--acc)"></i><span id="alab"></span>'
        '<i style="background:var(--alt);margin-left:10px"></i><span id="blab"></span></div>'
        '<div class="bars" id="bars"></div>'
        '<div class="axis"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span></div>'
        '<p class="readout" id="readout" aria-live="polite"></p>'
        # The note under the answer never changes, so it is written here rather than by
        # the script. That keeps the one big block of text that IS written by the
        # script small: the whole answer arriving at once at about 2.6s made it the
        # largest thing on the page, and Google's paint timing (LCP) waited for it.
        '<div id="verdict"><div id="vsay"><span class="mut small" id="load">Loading the games&hellip;</span></div>'
        '<div><span class="mut small">Each line is a game against its own busiest hour of the week, '
        'which is 100%, so a higher line means "busy for that game", not "more players". '
        'Drag along the graph to see the real player counts.</span></div></div>'
        '<div class="stats" id="nums"></div></div>'
        # Your recent comparisons, from this browser's own storage. The script is
        # inline and right after its slot so the row exists before anything under
        # it is drawn - see CMPREC_JS.
        '<div class="card cmprec" id="cmprec" hidden></div>'
        f"<script>{CMPREC_JS}</script>"
        + table_of(cards[:20])
        + vs_list_html(cards)
        + '<p><a href="/">&larr; All Roblox player counts</a></p>',
        "Compare two Roblox games hour by hour and see which has more players, and which is "
        "quieter, on any day of the week.",
        nav="compare", canon="/compare",
        trail=[("All games", "/"), ("Compare", "/compare")],
        tail=f"<script>{SHARED_JS}</script><script>{COMPARE_JS}</script>"))

    # ---- "<A> vs <B>" pages: a short hand-picked list of rival games, see
    # sitegen/versus.py for which pairs and why. Self-contained: the sitemap
    # section below reads vs_sitemap and nothing else.
    vs_sitemap = []
    vs_built = vs_pairs(cards)
    for ca, cb in vs_built:
        vs_html, vs_mod = vs_page(ca, cb, vs_built)
        write(vs_url(ca, cb).lstrip("/") + ".html", vs_html)
        vs_sitemap.append((vs_url(ca, cb), "0.6", vs_mod))
    print(f"Built {len(vs_built)} vs page(s).")

    # ---- plan a session
    write("plan.html", page(
        seo_title("Best Time to Play: Next Quiet or Busy Hours"),
        '<div class="hero"><h1>Plan my Roblox session</h1><p class="lede">Pick a game and say whether you want it '
        'quiet or busy. We will count down to the next good stretch of time, on your own clock.</p></div>'
        # NOT hidden, and #out keeps its height from the start. Hiding the whole
        # card meant the page drew short, and everything under it then jumped
        # down a screen when the data arrived. That cost nothing while there was
        # nothing under it; the two cards added below made it a measured layout
        # shift of 0.70, seven times what Google calls acceptable, on a page
        # whose own numbers are the reason anybody links to it. The select and
        # the buttons are plain markup and can be drawn immediately; only the
        # answer has to wait.
        '<div class="card" id="plan">'
        '<label>Game<br><select class="sel" id="g"></select></label>'
        '<p class="mut small" style="margin-top:14px">What do you want?</p>'
        '<div class="days" id="planbtns"><button data-m="quiet" aria-pressed="true">Quiet</button>'
        '<button data-m="busy" aria-pressed="false">Busy</button></div>'
        # Outside #out, which draw() rewrites from scratch every five minutes: a bell
        # living in there would be torn down mid-press. PLAN_JS points it at whichever
        # game is chosen, and it follows the Quiet/Busy buttons it sits under, the
        # same way the one on a game page follows that card. It is above the countdown
        # rather than under the twelve-hour table, which is most of a screen further
        # down and nowhere near the choice it belongs to.
        '<div id="planbell"><span data-bell="plan"></span></div>'
        '<div id="out"><p class="mut small" id="load">Loading the games&hellip;</p></div></div>'
        + plan_help()
        + plan_table(cards)
        + '<p><a href="/busiest-hours">When is Roblox busiest overall?</a></p>'
        '<p><a href="/">&larr; All Roblox player counts</a></p>',
        "Find the next quiet or busy hours for any Roblox game, counted down in your own "
        "timezone from our hour-by-hour player count history.",
        nav="plan", canon="/plan",
        trail=[("All games", "/"), ("Plan a session", "/plan")],
        tail=f"<script>{SHARED_JS}</script><script>{PLAN_JS}</script>"
             f"<script>{PUSH_JS}</script>"))

    # ---- when is Roblox busiest, across everything we watch
    write("busiest-hours.html", busy_page(cards, now))

    # ---- RECORDS (sitegen/records.py): /records, the highest counts we have
    # recorded. Self-contained: the sitemap below reads rec_sitemap and nothing else.
    rec_sitemap = write_records_page(db, cards, now)
    # ---- end of RECORDS

    # ---- the plain pages
    write("about.html", page(
        seo_title(f"About {SITE}: How We Measure Player Counts"), about_body(),
        f"What {SITE} is, how it measures when Roblox games are busy, and what it does not "
        f"tell you.", canon="/about",
        trail=[("All games", "/"), ("About", "/about")]))
    if CONTACT:
        write("contact.html", page(
            seo_title(f"Contact {SITE}"), contact_body(),
            f"How to reach {SITE}: report a wrong number, ask for a game to be added, "
            f"or talk about working together.", canon="/contact",
            trail=[("All games", "/"), ("Contact us", "/contact")]))
    # noindex: it is a page about one person's own settings and is empty until the
    # browser fills it in, so there is nothing here for Google to list.
    write("notifications.html", page(
        seo_title(f"Your notifications - {SITE}"), notifications_body(),
        "Choose which games tell you when they are quiet, busy, or about to run an event.",
        canon="/notifications", noindex=True,
        trail=[("All games", "/"), ("Your notifications", "/notifications")],
        tail=f"<script>{PUSH_JS}</script>"))
    write("install.html", page(
        seo_title(f"Get {SITE} as an app on your phone"), install_body(),
        f"How to add {SITE} to your home screen on an iPhone, iPad, Android phone or "
        f"computer, and why notifications need it.", canon="/install",
        trail=[("All games", "/"), ("Get the app", "/install")]))
    write("privacy.html", page(
        seo_title(f"Privacy Policy - {SITE}"), privacy_body(),
        f"What {SITE} stores, what it never asks for, and how to delete your data.",
        canon="/privacy", trail=[("All games", "/"), ("Privacy Policy", "/privacy")],
        modified=policy_day()))
    write("terms.html", page(
        seo_title(f"Terms of Service - {SITE}"), terms_body(),
        f"The rules for using {SITE}, written in plain language: what the site is, what the "
        f"numbers mean, and why they are estimates rather than official Roblox figures.",
        canon="/terms",
        trail=[("All games", "/"), ("Terms of Service", "/terms")],
        modified=policy_day()))

    # A page for addresses that do not exist. The worker hands this back with a 404
    # status, so a search engine knows the page is really gone instead of guessing.
    write("404.html", page(
        f"Page not found - {SITE}",
        '<div class="hero"><h1>We could not find that page</h1>'
        '<p class="lede">The address may be old, or a game may have dropped off our list. '
        'Everything we track is one tap away.</p></div>'
        '<p><a class="btn" href="/">See every Roblox player count</a></p>'
        + row_head("Most popular right now") + grid(cards[:12]),
        "That page does not exist. Browse every Roblox game player count we track instead.",
        wide=True, back=None, canon="/404", noindex=True))

    # ---- WEEKLY RECAP (sitegen/weekly.py): /this-week and one permanent page per
    # ISO week at /roblox-week/<YYYY>-w<WW>. Self-contained: the sitemap below reads
    # week_sitemap and nothing else. (Other blocks placed here go AFTER this one.)
    week_sitemap = write_week_pages(db, cards, now)
    print(f"Built the weekly recap: {len(week_sitemap)} indexable address(es).")
    # ---- end of WEEKLY RECAP
    # ---- embeddable player-count badges (sitegen/badges.py)
    # A small picture per indexable game for other people's sites, linking back
    # here, and the /embed page that hands out the code for it.
    badged = write_badges(cards)
    if badged and DEV:
        write("embed.html", embed_page(badged))
    elif os.path.exists(os.path.join(OUT, "embed.html")):
        os.remove(os.path.join(OUT, "embed.html"))   # test copy only - see DEV

    # ---- sitemap and robots
    #
    # The sitemap is the list of pages we are asking Google to look at, so it holds
    # only pages that are worth looking at: a game still waiting for data is left out
    # until index_ok() says it has enough, and so is an empty list page. Addresses in
    # a sitemap have to be absolute, which is why DOMAIN has to be filled in before
    # this is any use at all.
    base = DOMAIN.rstrip("/")
    today = iso_day(now)
    pages = [("/", "1.0", today), ("/popular", "0.9", today)]
    for u in [u for _, _, u in TABS if u not in ("/", "/popular")]:
        pages.append((u, "0.7", today))
    pages.append(("/busiest-hours", "0.8", today))
    if au_n or wk_n:
        pages.append((ALL_UPDATES_URL, "0.8", today))
    # Only the category pages that are not thin (see CAT_MIN_GAMES), plus their hub.
    pages += [(u, "0.7", today) for u in cat_index]
    if cat_info:
        pages.append((GENRES_URL, "0.6", today))
    pages += rec_sitemap                   # /records
    pages += month_sitemap
    pages += vs_sitemap                    # the "<A> vs <B>" pages, all indexable
    pages += week_sitemap                  # /this-week and the finished weeks worth indexing
    if badged and DEV:
        pages.append(("/embed", "0.4", today))   # the badges themselves stay out
    for c in cards:
        if not index_ok(c):
            continue
        # The game page and the questions page are recomputed from new readings
        # every day, so the reading date is the honest one for those two. The other
        # three carry a date out of their own content - see content_day().
        last = iso_day(c["a"]["last"])
        mod = c.get("mod") or {}
        pages.append((f'/game/{c["slug"]}', "0.9", last))
        # index_side is the same dict each page's noindex= was written from.
        for folder in ("updates", "events", "passes", "questions"):
            if c.get("has_" + folder) and c.get("index_side", {}).get(folder):
                pages.append((f'/{folder}/{c["slug"]}', "0.5", mod.get(folder, last)))
    # The Privacy Policy and the Terms change when they are edited and never
    # otherwise, and POLICY_DATE is already the thing that has to be moved when
    # they are, so it is the real date for both. About and Install keep today:
    # About states counts that are computed from the data and so does move daily,
    # and Install is a single page not worth a mechanism of its own.
    policy_iso = policy_day() or today
    pages += [("/about", "0.3", today), ("/contact", "0.3", today), ("/install", "0.3", today),
              ("/privacy", "0.2", policy_iso), ("/terms", "0.2", policy_iso)]

    def entry(u, pri, mod):
        # No changefreq. It said "daily" on every page including the Terms of
        # Service, which was the same untruth lastmod was telling, and Google has
        # said for years that it ignores the field - so the honest move is to drop
        # it rather than to work out a fake value per page. priority stays: it is
        # also ignored, but it is at least not a claim about the world.
        return (f"<url><loc>{html.escape(base + u)}</loc><lastmod>{mod}</lastmod>"
                f"<priority>{pri}</priority></url>")

    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(entry(*p) for p in pages) + "\n</urlset>\n")
    # The old plain-text sitemap, kept so an address already given to Google still works.
    write("sitemap.txt", "\n".join(base + u for u, _, _ in pages) + "\n")
    if not base:
        print("  ! DOMAIN is empty in build_site.py, so sitemap.xml has no web addresses in it.\n"
              "    Google will reject it. Set DOMAIN once you have bought the domain.")
    skipped = [c["name"] for c in cards if not index_ok(c)]
    if skipped:
        print(f"  {len(skipped)} game page(s) kept out of the sitemap until they have more "
              f"data: " + ", ".join(skipped[:4]) + (" ..." if len(skipped) > 4 else ""))

    # Just enough for the search box. data.json carries every game's whole week
    # and is far too big to fetch just to answer "what is this game called".
    #
    # "p" is the site's own pages, so the box finds "updates" or "adopt me vs" as
    # well as games. It rides in this file rather than a second one because the box
    # needs both at once and a second request would be a second wait on a phone;
    # it adds about 3KB. "k" is what is matched (lower case, no apostrophes, the
    # same rule search_key() follows); "n" is what is shown. A hub is listed only
    # if THIS build wrote it (WRITTEN), so a page that another part of the build
    # skipped, or that does not exist yet on this branch, is never offered.
    def pkey(*words):
        return " ".join(words).lower().replace("'", "").replace("’", "")
    hubs = [("/", "All games", "home every game list"),
            ("/popular", "Most played right now", "most popular top played"),
            ("/most-popular", "Most popular by month", "most popular ranking top monthly"),
            ("/trending", "Trending games", "trending up down this week"),
            ("/growing", "Growing games", "growing rising new"),
            ("/shrinking", "Shrinking games", "shrinking falling dying dead"),
            ("/game-updates", "Game updates",
             "updates this week new update log patch notes changelog"),
            ("/this-week", "This week in numbers", "this week weekly recap numbers"),
            ("/events", "Event calendar", "events calendar upcoming"),
            ("/compare", "Compare games", "compare vs versus side by side"),
            ("/plan", "Plan a session", "plan quiet busy when to play"),
            ("/busiest-hours", "When is Roblox busiest?", "busiest hours quiet times best time"),
            ("/records", "Player count records", "records highest peak most players ever"),
            ("/genres", "Roblox games by genre", "genres categories genre category"),
            ("/install", "Get the app", "install app home screen notifications"),
            ("/embed", "Embed a player count", "embed badge widget player count"),
            ("/about", "About PlayTime", "about how it works"),
            ("/contact", "Contact us", "contact email help report problem")]
    plist = [{"u": u, "n": n, "k": pkey(n, k)} for u, n, k in hubs
             if ("index.html" if u == "/" else u.lstrip("/") + ".html") in WRITTEN]
    plist += [{"u": u, "n": f"Most popular Roblox games of {month_name(*map(int, u.rsplit('/', 1)[1].split('-')))}",
               "k": pkey(month_name(*map(int, u.rsplit('/', 1)[1].split('-'))), "most popular played month ranking")}
              for u, _, _ in month_sitemap if u.startswith(f"/{MONTH_DIR}/")]
    plist += [{"u": vs_url(a, b), "n": vs_title_words(a, b),
               "k": pkey(vs_title_words(a, b), search_key(a), search_key(b), "compare versus")}
              for a, b in vs_built]
    write("games.json", json.dumps(
        {"g": [{"s": c["slug"], "n": c["name"], "i": c["icon"] or "", "k": search_key(c)}
               for c in sorted(cards, key=lambda c: c["name"].lower())],
         "p": plist},
        separators=(",", ":")))
    # The events the worker needs to send event notifications. It cannot call Roblox
    # itself - that is a build-time job - and data.json holds a whole week of player
    # counts per game and is fetched by visitors on two pages, so this is its own
    # small file instead of being bolted onto that one. Only events that have not
    # started yet, since a notification about a finished event is noise.
    #
    # Freshness is a build apart (up to six hours). Creators announce events days
    # ahead, so that is comfortably enough; an event announced and starting inside
    # six hours is the one case this will miss.
    coming = {}
    for e in sorted(all_events, key=lambda e: e["start"]):
        if e["start"] <= now:
            continue
        coming.setdefault(e["slug"], [])
        if len(coming[e["slug"]]) < 12:
            coming[e["slug"]].append({"t": e["title"][:80], "s": int(e["start"])})
    # `updated` rides along in the same file: it is the same shape of thing (a per
    # game timestamp the worker cannot look up for itself) and a second request for a
    # few hundred numbers would be silly.
    write("events.json", json.dumps(
        {"built": int(now), "games": coming, "updated": last_update},
        separators=(",", ":")))
    write("favicon.svg", FAVICON)
    # The annotated screenshots for /install. Kept in brand/ and copied out as they
    # are: they were drawn on once, by hand, and nothing about them changes from
    # build to build, so the build needs no image library and the rule that the
    # build server installs nothing stays intact.
    shots = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand", "install")
    if os.path.isdir(shots):
        for name in sorted(os.listdir(shots)):
            if name.endswith(".webp"):
                with open(os.path.join(shots, name), "rb") as f:
                    write_bytes(f"img/install/{name}", f.read())
    write("manifest.webmanifest", manifest_json())
    write("sw.js", PUSH_SW)
    # The icons are the same drawing at three sizes: two for the manifest, one for
    # Apple, which ignores SVG. Deterministic, so a rebuild leaves git alone.
    write_bytes("og.png", og_card())
    write_bytes("icon-192.png", app_icon(192))
    write_bytes("icon-512.png", app_icon(512, supersample=2))
    write_bytes("apple-touch-icon.png", app_icon(180))
    # data.json and games.json are left crawlable on purpose: the Compare and Plan
    # pages fetch them, and a search engine that cannot read them sees those two
    # pages as empty.
    # /auth/ is shut out alongside /admin and /api/, because everything under it is
    # a door rather than a page. Search Console caught Googlebot crawling
    # /auth/login on 14 Nov 2026 and filing it under "Page with redirect", which is
    # exactly what it is: a 302 off to Roblox. Googlebot runs our JavaScript, so the
    # sign-in button ptPaint() draws is a real link to it and being absent from the
    # served HTML protects nothing. Nothing under /auth/ belongs in an index, and a
    # crawler walking in also starts OAuth handshakes that nobody ever finishes.
    write("robots.txt", "User-agent: *\nDisallow: /\n" if NOINDEX else
          "User-agent: *\nDisallow: /admin\nDisallow: /api/\nDisallow: /auth/\nAllow: /\n\n"
          + (f"Sitemap: {base}/sitemap.xml\n" if base else
             "# Sitemap: set DOMAIN in build_site.py and this line appears\n"))

    # ads.txt tells the ad exchanges which sellers are allowed to sell advertising
    # on this domain, so nobody can pass off fake inventory as ours. AdSense asks
    # for it and will nag in the dashboard until it is there.
    #
    # The id here is written "pub-..." with no "ca-" on the front. The script in
    # the page head uses "ca-pub-...". That difference is the IAB spec's and
    # Google's, not a typo, and getting it wrong is the usual reason AdSense goes
    # on reporting the file as missing - so it is derived here rather than typed.
    #
    # f08c47fec0942fa0 is Google's own certification-authority id, the same for
    # every AdSense publisher. prune() only ever deletes .html and .ics, so this
    # file is safe at the top level.
    if AD_CLIENT:
        seller = AD_CLIENT[3:] if AD_CLIENT.startswith("ca-") else AD_CLIENT
        write("ads.txt", f"google.com, {seller}, DIRECT, f08c47fec0942fa0" + "\n")
    # IndexNow's proof of ownership: the key, alone, at /<key>.txt (see indexnow.py).
    # Top level and .txt, so prune() never touches it.
    if INDEXNOW_KEY:
        write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)

    write_stats(db, games, cards, waiting)
    write_theme()
    # Written before prune() so a build that stops short leaves the old history in
    # place rather than a half-made one.
    nowhist = update_history(hist, cards, had_events_now)
    write(HISTORY, json.dumps(nowhist, separators=(",", ":"), sort_keys=True))
    if nowhist["old"]:
        print(f"{len(nowhist['old'])} old address(es) redirect to a renamed game.")

    prune()                        # last, so a build that fails never deletes anything
    db.close()
    print(f"Wrote {len(pages)} addresses into {OUT}/sitemap.xml in "
          f"{time.time() - started:.0f} seconds.")
    if waiting:
        print(f"{len(waiting)} games are still collecting data and have no page yet.")


if __name__ == "__main__":
    main()
