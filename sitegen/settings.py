# Part of build_site.py: The settings you are most likely to change: site name, ads, domain, contact,
# MIN_SAMPLES, NOINDEX, POLICY_DATE.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

SITE = "PlayTime"          # the site's name (don't put "Roblox" in your domain name)
MIN_SAMPLES = 200          # how many player counts a game needs before it gets a page
# Set to the launch value on 2 Nov 2026. A game below this keeps no page at all and
# prune() deletes any it had, so lowering it back to 2 is the undo and the pages
# come straight back on the next build - nothing is lost, the readings live on the
# data branch. Each game gains about 71 a day at the current collection rate.
# --- Advertising (Google AdSense) -------------------------------------------
# AD_CLIENT is the publisher id Google gave us. It is NOT a secret: it is written
# into every page of the site and into ads.txt, both of which anybody can read.
AD_CLIENT = "ca-pub-5612498722015958"
# The loader, in the head of every page exactly once. It is built from AD_CLIENT
# rather than pasted, so the id in the script and the id in ads.txt cannot drift.
ADS = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/'
       f'adsbygoogle.js?client={AD_CLIENT}" crossorigin="anonymous"></script>'
       if AD_CLIENT else "")
# The three ad units, filled in once AdSense has approved the site and the units
# have been made in the AdSense dashboard: {"left": "1234567890", ...}.
#
# Live since 1 Dec 2026. The names match the units in the AdSense dashboard.
AD_SLOTS = {
    "left":   "7173455884",
    "right":  "2225874822",
    "bottom": "8599711482",
}
NOINDEX = False            # True = ask Google NOT to list the site (set False when you launch)
OUT = os.environ.get("SITE_OUT") or "docs"   # which folder to write the site into
# True only on the test copy: .github/workflows/staging.yml sets PT_DEV=1 for its build.
# What it unlocks: the /embed page (owner's call, 3 Dec 2026 - the badge code is
# something to hand to partner sites, not a page for every visitor). The badge
# PICTURES are still built on the live site, because the code handed out points at
# playtimestats.com/badge/... and a partner's badge must keep loading.
DEV = os.environ.get("PT_DEV") == "1"
DOMAIN = "https://playtimestats.com"   # no slash on the end; this is what makes the sitemap real
# IndexNow (1 Jan 2027): after each live build, indexnow.py tells Bing (which
# ChatGPT's search leans on) which sitemap pages changed. The key is PUBLIC by design
# - the protocol proves we own the site by serving it at /<key>.txt - so it is not a
# secret and belongs in the repo. Changing it only means the next ping uses the new one.
INDEXNOW_KEY = "c3504995b91ef496a7f69458de3418bc"
ROBUX_USD = 0.0125         # rough dollars per Robux (800 Robux costs $9.99)
CONTACT = "contact@playtimestats.com"  # forwarded to the owner by Cloudflare Email Routing
POLICY_DATE = "December 10, 2026"  # change this whenever you edit the Privacy Policy

SPIKE = 1.5                # a day this much busier than normal is "likely an update or event"
