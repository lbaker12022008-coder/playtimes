# Part of build_site.py: What goes in every page's <head> for search engines: robots, canonical
# addresses, structured data, breadcrumbs, and the logo.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ---------------------------------------------------------------- search engines
#
# Three separate things decide whether a page can show up in Google:
#   NOINDEX          a master switch for the whole site while we are still designing
#   noindex=True     set per page, for pages that do not yet have enough real data
#   sitemap.xml      the list of pages we actually want Google to look at
# A page left out of the sitemap is still on the site and still works; we are only
# saying it is not worth a search engine's time yet.

# One moment for the whole build, so every page and every calendar file agrees.
BUILT = int(time.time())


def robots_meta(noindex=False):
    """The <meta robots> tag for one page.

    "max-image-preview:large" asks Google to use the game's artwork in search results;
    "max-snippet:-1" lets it quote as much of the page as it likes. Neither has any
    effect while the whole site is on noindex.
    """
    # The whole site switched off is noindex,nofollow. A single page kept on the
    # site for visitors but left out of Google (a questions page, a thin events or
    # passes page) is noindex,FOLLOW: its links to the game and updates pages still
    # count, which is the point of keeping the page at all (8 Dec 2026).
    if NOINDEX:
        return '<meta name="robots" content="noindex,nofollow">'
    if noindex:
        return '<meta name="robots" content="noindex,follow">'
    return ('<meta name="robots" content="index,follow,max-image-preview:large,'
            'max-snippet:-1,max-video-preview:-1">')


def abs_url(path="/"):
    """A full web address for a page, e.g. "/game/doors" -> "https://.../game/doors".

    Until DOMAIN is filled in we have no way to know the site's real address, so the
    canonical tag falls back to the path on its own. That is allowed, just weaker.
    """
    if not path.startswith("/"):
        path = "/" + path
    return DOMAIN.rstrip("/") + path if DOMAIN else path


def jsonld(*blocks):
    """Structured data: the same facts the page shows, written out for machines.

    Google reads this to understand what a page is about and can show richer results
    from it. Every number in here must already be on the page: never invent anything,
    and never claim a rating or a review, because we do not have any.
    """
    items = [b for b in blocks if b]
    if not items:
        return ""
    # Every block needs "@context", including a lone one. Without it this is just a
    # JSON object that happens to use schema.org words, and Google ignores the whole
    # script - it parses as valid JSON, so nothing anywhere complains. A single block
    # used to be written out bare, which silently threw away the structured data on
    # 147 pages, the homepage among them. That is the page carrying the WebSite block
    # Google reads a site's NAME from, which is why results said "playtimestats.com"
    # where other sites show their name. check_seo.py now fails a page missing it.
    for b in items:
        b.pop("@context", None)
    data = ({"@context": "https://schema.org", **items[0]} if len(items) == 1
            else {"@context": "https://schema.org", "@graph": items})
    return ('<script type="application/ld+json">'
            + json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
            + "</script>")


def crumbs(trail):
    """The small "All games > Simulation > Doors" line, plus the same trail for Google.

    trail is [(label, address)] ending with the page you are on, whose address is
    only used by the structured data. Returns (html, json-ld dictionary).
    """
    if not trail:
        return "", None
    bits, items = [], []
    for i, (label, href) in enumerate(trail):
        last = i == len(trail) - 1
        if i:
            bits.append('<span aria-hidden="true">&rsaquo;</span>')
        bits.append(f'<span aria-current="page">{html.escape(label)}</span>' if last
                    else f'<a href="{href}">{html.escape(label)}</a>')
        items.append({"@type": "ListItem", "position": i + 1, "name": label,
                      "item": abs_url(href)})
    return (f'<nav class="crumbs" aria-label="Breadcrumb">{"".join(bits)}</nav>',
            {"@type": "BreadcrumbList", "itemListElement": items})

# The logo: a timer ring with a play button inside. Drawn in the page rather than
# loaded as a picture, so it is sharp at any size and needs no extra request.
# favicon.svg is the same drawing on its own.
def logo_svg(cls="mark", ident="lg"):
    return (f'<svg class="{cls}" viewBox="0 0 32 32" aria-hidden="true">'
            f'<defs><linearGradient id="{ident}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#D8B4FE"/><stop offset="1" stop-color="#A855F7"/>'
            f'</linearGradient></defs>'
            f'<circle cx="16" cy="16" r="15" fill="url(#{ident})"/>'
            f'<circle cx="16" cy="16" r="11" fill="none" stroke="#0A0A0F" stroke-opacity=".45" '
            f'stroke-width="2" stroke-linecap="round" stroke-dasharray="52 69" '
            f'transform="rotate(-90 16 16)"/>'
            f'<path d="M13.4 11.2 21.6 16l-8.2 4.8z" fill="#0A0A0F"/></svg>')


FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
           + logo_svg(cls="", ident="f").split(">", 1)[1])
