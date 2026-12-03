# Part of build_site.py: Writing files: write(), history, prune(), theme.js and stats.js for the worker.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- writing files

WRITTEN = set()            # every file this build wrote, so stale ones can be cleared at the end


def write(path, text):
    # newline="" turns off Python's line-ending translation, so a file holds exactly
    # what we put in it. Without it, building on Windows turns the CRLF that calendar
    # files are required to use into CR CR LF, and every calendar app rejects them.
    # It also means a build here and a build on the server produce identical files.
    os.makedirs(os.path.dirname(f"{OUT}/{path}") or OUT, exist_ok=True)
    with open(f"{OUT}/{path}", "w", encoding="utf-8", newline="") as f:
        f.write(text)
    WRITTEN.add(path.replace("\\", "/"))


# Addresses this site has published before, so a renamed game does not leave a dead
# one behind.
#
# clean_name() keeps a holiday tag out of the address, which is why
# /game/grand-piece-online survives "[HALLOWEEN PT 3] Grand Piece Online". It cannot
# help when the creators change the NAME: "Car Crushers 2 - Physics Simulation"
# became "Car Crushers 2 - Destruction" and "Vanguards: Trail of the Saint" became
# "Vanguards: Embers of Justice", so both addresses moved, prune() deleted the old
# pages, and Search Console listed them as Not found on 23 and 24 Nov 2026 - pages
# Google had indexed, gone, with nothing pointing anywhere.
#
# A universe id never changes, so the id is the thread. Each build writes down which
# address each id is published at; the next build compares, and any address an id
# used to have is remembered as pointing at the one it has now. The worker turns that
# into a 301, so every old address keeps its place in Google instead of dying.
#
# Chains are collapsed on the way in: if a game moves a to b and later b to c, both a
# and b point at c, and nothing has to follow a trail of hops.
#
# It lives in docs/ because that is the folder the build job commits, and it is read
# from docs/ even on a preview build - the published history is the real one, and a
# preview must not be able to rewrite it.
HISTORY = "history.json"


def read_history():
    try:
        with open(f"docs/{HISTORY}", encoding="utf-8") as f:
            was = json.load(f)
    except Exception:
        was = {}
    return {"slugs": was.get("slugs") or {}, "old": was.get("old") or {},
            "had_events": was.get("had_events") or []}


def update_history(was, cards, had_events):
    """The new history, given what this build is publishing."""
    now_slugs = {str(c["uid"]): c["slug"] for c in cards}
    old = dict(was["old"])
    for uid, before in was["slugs"].items():
        after = now_slugs.get(uid)
        if after and before and before != after:
            old[before] = after
            # Anything that already pointed at the old address now points at the new
            # one, so a game renamed twice never needs two hops.
            for k, v in list(old.items()):
                if v == before:
                    old[k] = after
    # An address that is live again is not an old address. A game can be renamed back.
    for live in now_slugs.values():
        old.pop(live, None)
    ever = set(was["had_events"]) | {str(u) for u in had_events}
    # A page we have ALREADY PUBLISHED is proof that game once had events, whatever
    # Roblox says today. Without this the memory only knows what it has watched
    # since it was written, so a game whose events had already aged out before then
    # - /events/durian-garden, /events/ragdoll-soccer - would be pruned on the very
    # next build and 404 on an address Google has indexed. Reading docs/ makes the
    # memory bootstrap itself from the live site instead of needing to be seeded by
    # hand, and it costs one directory listing a build.
    for c in cards:
        if os.path.exists(f"docs/events/{c['slug']}.html"):
            ever.add(str(c["uid"]))
    return {"slugs": now_slugs, "old": old, "had_events": sorted(ever)}


def write_bytes(path, data):
    """Same as write(), for a file that is not text (the PNG app icons)."""
    os.makedirs(os.path.dirname(f"{OUT}/{path}") or OUT, exist_ok=True)
    with open(f"{OUT}/{path}", "wb") as f:
        f.write(data)
    WRITTEN.add(path.replace("\\", "/"))


# Pages this build could not write because ROBLOX did not answer, rather than
# because there is nothing to put on them. prune() leaves these alone.
#
# Every section page is written only if its data arrived: no passes, no passes
# page. roblox_api returns None when a call fails and [] when the game genuinely
# has none, and the two were being treated the same - so one timeout on one game
# deleted a page that Google had indexed, and it stayed deleted until the next
# build six hours later. Nothing reported it; the build succeeded.
#
# Keeping yesterday's page is the better of the two wrong answers. Its content is
# what the creators announced, which changes slowly, and a stale page costs a
# reader nothing next to a 404. A page that SHOULD go still goes: an empty list
# is not a failure, and a game that leaves games.txt or is renamed is not in
# KEEP at all.
KEEP = set()


def prune(folders=("game", "category", "updates", "ics",
                   "events", "passes", "questions", "vs", "badge", "badge/card")):
    """Deletes pages from an earlier build that this build did not write.

    Pages in these folders are named after the game or category, so without this a
    renamed game, an ID removed from games.txt, or a game dropping below MIN_SAMPLES
    would leave its old page on the live site for ever: unlinked and never updated,
    but still there if you knew the address.

    Deliberately runs last and only in these two generated folders, so a build that
    stops half way never deletes anything, and files you added by hand at the top
    level (ads.txt, a favicon, CNAME) are never touched.

    Anything in KEEP is spared - see the note above it.
    """
    gone = []
    for folder in folders:
        d = f"{OUT}/{folder}"
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            path = f"{folder}/{name}"
            if name.endswith((".html", ".ics", ".svg")) and path not in WRITTEN and path not in KEEP:
                os.remove(f"{d}/{name}")
                gone.append(path)
    if KEEP:
        print(f"Kept {len(KEEP)} page(s) Roblox did not answer for this build: "
              + ", ".join(sorted(KEEP)[:4]) + (" ..." if len(KEEP) > 4 else ""))
    if gone:
        print(f"Removed {len(gone)} page(s) left over from an earlier build: "
              + ", ".join(gone[:4]) + (" ..." if len(gone) > 4 else ""))
    return gone


def write_theme():
    """Saves the site's two palettes where the worker can read them.

    The admin dashboard lives in worker/index.js, not here, so it cannot share this
    file's stylesheet. Writing the palettes out means a colour changed in LIGHT or
    DARK above reaches the dashboard on the next build, instead of the two slowly
    drifting apart. Only the colours travel: the dashboard has its own layout.
    """
    if OUT != "docs":
        return                      # previews must not touch the real worker
    os.makedirs("worker", exist_ok=True)
    with open("worker/theme.js", "w", encoding="utf-8") as f:
        f.write("// Written by build_site.py on every build. Do not edit by hand:\n"
                "// change LIGHT or DARK in build_site.py instead.\n"
                "export const LIGHT = " + json.dumps(LIGHT) + ";\n"
                "export const DARK = " + json.dumps(DARK) + ";\n")


def write_stats(db, games, cards, waiting):
    """Saves the numbers the admin dashboard shows. Baked into the worker, not a public file."""
    if OUT != "docs":
        return                      # previews must not touch the real worker
    try:
        wanted = [x for x in open("games.txt").read().split() if x.strip().isdigit()]
    except OSError:
        wanted = []
    have = {str(g[0]) for g in games}
    stats = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "site": {"noindex": NOINDEX, "min_samples": MIN_SAMPLES, "domain": DOMAIN,
                 "contact": CONTACT, "ads": bool(ADS)},
        "totals": {"games_tracked": len(games), "pages_built": len(cards),
                   "samples": db.execute("SELECT COUNT(*) FROM samples").fetchone()[0],
                   "trend_ready": sum(1 for c in cards if c["days"] >= 14),
                   "with_events": sum(1 for c in cards if c["events"]),
                   "upcoming_events": sum(c["upcoming"] for c in cards)},
        # "id" lets the dashboard match these against the collector's live counts.
        "games": [{"id": str(c["uid"]), "name": c["name"], "genre": c["genre"],
                   "slug": c["slug"],          # so the dashboard can match page addresses
                   "samples": c["samples"], "days": c["days"],
                   "avg7": c["avg"], "trend": c["trend"], "verdict": c["verdict"],
                   "events": c["events"], "upcoming": c["upcoming"]} for c in cards],
        "waiting": waiting,
        "missing_ids": [i for i in wanted if i not in have],
    }
    os.makedirs("worker", exist_ok=True)
    with open("worker/stats.js", "w", encoding="utf-8") as f:
        f.write("// Written by build_site.py on every build. Do not edit by hand.\n"
                "export default " + json.dumps(stats, indent=1) + ";\n")
