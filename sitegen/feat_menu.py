"""Owner's Dec 2026 redesign, menu part. New CSS for this feature goes in MENU_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides.

The panel behind the three-line button (3 Dec 2026, owner: "is there a way to make
the drop down more appealing or easier to read, not just a bunch of words"). It was
one column of a dozen bold words; it is now the same links under three small group
labels, each with a line icon in a little tile, so it can be scanned by shape and by
group rather than read top to bottom. About and the theme switch share the last row.

What did NOT change, because the rules in CLAUDE.md hang off it: every row is still
a plain <a> inside the panel's <nav>, the TABS rows still carry data-sec (the rules
that hide Events and Plan below 900px, and every section from 1200px, key off it),
PANEL_HIDE still leaves Most popular and Trending out, .dtop and .dbot are where
they were, and the panel is still the one .drawer that drop() places under the
button.
"""


def _mi(paths):
    """One menu icon: 16x16 line drawing in the current colour, the stroke style
    ICON_CAL and ICON_CLOCK already use, so the old and new icons sit together.
    fill="none" sits on each path, not only on the <svg>: style.py's
    .drow svg{fill:currentColor} beats an attribute on the svg itself and the
    paths would inherit it, which filled the About circle in solid."""
    return ('<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" '
            'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(f'<path fill="none" d="{d}"/>' for d in paths) + '</svg>')


MENU_ICONS = {
    "home": _mi(["M2 2h4.6v4.6H2zM9.4 2H14v4.6H9.4zM2 9.4h4.6V14H2zM9.4 9.4H14V14H9.4z"]),
    "growing": _mi(["M1.8 11.8l4.2-4.2 3 3 5.2-5.2", "M10.2 5.4h4v4"]),
    "shrinking": _mi(["M1.8 4.2l4.2 4.2 3-3 5.2 5.2", "M10.2 10.6h4v-4"]),
    "/most-popular": _mi(["M4.6 2h6.8v3.6a3.4 3.4 0 0 1-6.8 0z",
                          "M4.6 3.4H2.4v.6a2.6 2.6 0 0 0 2.4 2.6",
                          "M11.4 3.4h2.2v.6a2.6 2.6 0 0 1-2.4 2.6",
                          "M8 9v3.2M5.4 14h5.2"]),
    "/game-updates": _mi(["M7 1.8l1.4 3.8 3.8 1.4-3.8 1.4L7 12.2 5.6 8.4 1.8 7l3.8-1.4z",
                          "M12.6 10.6v3.6M10.8 12.4h3.6"]),
    "/this-week": _mi(["M2.6 14V9.4M6.2 14V5.6M9.8 14V7.8M13.4 14V2.6"]),
    "events": _mi(["M1.8 3.2h12.4v11H1.8z", "M1.8 6.6h12.4M5 1.6v3M11 1.6v3"]),
    "compare": _mi(["M1.8 12.6l3.8-4.4 2.8 2 5.8-7.4", "M1.8 14.2h12.4"]),
    "plan": _mi(["M8 1.6a6.4 6.4 0 1 0 0 12.8A6.4 6.4 0 1 0 8 1.6z", "M8 4.4V8l2.6 1.6"]),
    "/busiest-hours": _mi(["M1.4 8.6h3l2-5.2 3 9.4 2-4.2h3.2"]),
    "/about": _mi(["M8 1.6a6.4 6.4 0 1 0 0 12.8A6.4 6.4 0 1 0 8 1.6z", "M8 7.4v3.8",
                   "M8 4.8v.1"]),
}

# The groups, in order: (label, [row]). A row is either a TABS key (so it keeps
# TABS's label and address, and its data-sec) or (address, label, hint). Every
# link the panel had on 3 Dec 2026 is here, with the two updates hubs merged into
# one, and none of the groups can come out empty at any width: Events and Plan
# leave below 900px and the TABS rows leave from 1200px, and each group keeps at
# least one non-TABS row or one row that stays.
# The hints are shown from 1200px only, where the panel is at its shortest; on a
# phone it already scrolls inside its card, so they are left out there.
MENU_GROUPS = [
    ("Games", ["home", "growing", "shrinking",
               ("/most-popular", "Most popular by month", "The top games each month")]),
    ("Updates", [("/game-updates", "Game updates", "This week, then every game"),
                 ("/this-week", "This week in numbers", "Climbers, fallers and records"),
                 "events"]),
    ("Tools", ["compare", "plan",
               ("/busiest-hours", "When is Roblox busiest?", "Busy hours across Roblox")]),
]


def menu_nav(nav, canon):
    """The panel's <nav>: grouped rows with icons, the page you are on marked."""
    tabs = {k: (t, u) for k, t, u in TABS}
    out = []
    for label, rows in MENU_GROUPS:
        items = []
        for r in rows:
            if isinstance(r, str):
                if r in PANEL_HIDE:
                    continue
                t, u = tabs[r]
                key, hint, sec = r, "", f' data-sec="{r}"'
                cur = r == nav or u == canon
            else:
                u, t, hint = r
                key, sec, cur = u, "", u == canon
            items.append(
                f'<a class="mrow" href="{u}"{sec}{" aria-current=page" if cur else ""}>'
                f'{MENU_ICONS[key]}<span class="mt">{html.escape(t)}'
                + (f'<small>{html.escape(hint)}</small>' if hint else "")
                + '</span></a>')
        if items:
            out.append(f'<div class="mg"><p class="mgh">{html.escape(label)}</p>'
                       + "".join(items) + '</div>')
    return "".join(out)


def menu_about(canon):
    """About, which shares the bottom row with the theme switch."""
    cur = " aria-current=page" if canon == "/about" else ""
    return (f'<a class="drow mabout" href="/about"{cur}>{MENU_ICONS["/about"]}'
            f'<span>About</span></a>')


# Specificity, because this sheet is written after style.py's: .drawer a is
# (0,1,1) and .drawer a[aria-current=page] is (0,2,1), so every rule here names
# two classes or more. The hiding rules (.drawer nav a[data-sec=events] and
# friends) are (0,2,2) and must keep winning over .drawer .mrow's display, which
# is (0,2,0) - so do not raise that one.
MENU_CSS = (
    ".drawer{width:286px}"
    ".drawer .mnav{display:flex;flex-direction:column;gap:6px}"
    ".drawer .mg{display:flex;flex-direction:column;gap:1px}"
    ".drawer .mgh{margin:2px 0 1px;padding:0 12px;font-size:.68rem;font-weight:800;"
    "letter-spacing:.09em;text-transform:uppercase;color:var(--mut)}"
    # The rows: the icon in a small tile, the words beside it.
    ".drawer .mrow,.drawer .drow{display:flex;align-items:center;gap:11px;"
    "padding:6px 10px;border-radius:11px;font-size:.93rem;line-height:1.25;"
    "transition:background .12s}"
    ".drawer .mrow>svg,.drawer .drow>svg,.drawer .drow>.pfp{width:30px;height:30px;"
    "flex:none;padding:7px;border-radius:9px;background:var(--shade);color:var(--acc);"
    "transition:background .12s,color .12s}"
    ".drawer .drow>.pfp{padding:0;object-fit:cover}"
    ".drawer .mt{display:flex;flex-direction:column;min-width:0}"
    ".drawer .mt small{display:none;font-size:.74rem;font-weight:500;color:var(--mut);"
    "line-height:1.3}"
    "@media(min-width:1200px){.drawer .mrow .mt small{display:block}}"
    # Pointed at: the tile lights up as well as the row.
    ".drawer .mrow:hover,.drawer .mrow:focus-visible,.drawer .drow:hover,"
    ".drawer .drow:focus-visible{background:var(--shade)}"
    ".drawer .mrow:hover>svg,.drawer .mrow:focus-visible>svg,.drawer .drow:hover>svg,"
    ".drawer .drow:focus-visible>svg{background:var(--soft)}"
    # The page you are on: a filled tile and the accent on the words.
    ".drawer .mrow[aria-current=page],.drawer .drow[aria-current=page]{"
    "background:var(--soft);color:var(--acc)}"
    ".drawer .mrow[aria-current=page]>svg,.drawer .drow[aria-current=page]>svg{"
    "background:var(--acc);color:var(--btnink)}"
    ".drawer .mrow[aria-current=page] small{color:var(--acc)}"
    # The two rules above and below the groups, a little tighter than before.
    ".drawer .dtop{margin-bottom:6px;padding-bottom:6px}"
    ".drawer .dbot{margin-top:6px;padding-top:6px;display:grid;"
    "grid-template-columns:1fr 1fr;gap:2px}"
    ".drawer .dbot .drow{padding:6px 8px;gap:9px;font-size:.88rem}"
    ".drawer .dbot .drow>svg{width:28px;height:28px;padding:6px}"
    # The account block on a phone, a little tighter to match.
    ".drawer .acct{margin-bottom:4px;padding-bottom:4px}"
    # /game-updates#this-week is where "every update this week" links now land, and
    # the header is sticky: without this the heading arrives underneath it.
    "#this-week,#every-game{scroll-margin-top:78px}"
)
