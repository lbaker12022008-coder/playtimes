"""Owner's Dec 2026 redesign, graphs part. New CSS for this feature goes in GRAPH_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides.

The two long-range charts on a game page (the player count graph and the 45-day
"Is it dead?" chart) get a proper frame: a scale down the left with faint grid
lines, the newest day picked out with a dotted line across to the axis and its
value written there, and the first and last dates along the bottom.

Everything in the frame is HTML laid over the SVG, positioned in percentages worked
out from the same numbers that drew the line. The SVG is stretched to fit
(preserveAspectRatio none), so text drawn inside it would be squashed on a phone;
HTML text keeps its size at every width, and the dotted line cannot drift off the
newest point because both come from one calculation here.
"""

# Space reserved under a chart for the dates, and to its left for the scale.
GRAPH_PAD_TOP = 10
GRAPH_PAD_BOT = 4


def compact_num(v, places=2):
    """1234 -> '1.23K', 5000000 -> '5M', 750 -> '750'. Trailing zeros dropped."""
    v = float(v)
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div:
            s = f"{v / div:.{places}f}".rstrip("0").rstrip(".")
            return s + suf
    return f"{v:.0f}"


def nice_scale(vals):
    """(lo, top, ticks) for a left-hand scale.

    It starts at zero, like most charts of a count, so the height of the line means
    something. The exception is a game whose quietest day is still more than half of
    its busiest: from zero that line is a flat stripe along the top and shows none of
    the movement the chart exists for, so the scale starts at a round number below
    the lowest day instead - and the caller says so in words under the chart.
    """
    vmin, vmax = min(vals), max(vals)
    if vmax <= 0:
        return 0, 1, [0, 1]
    zero = vmin <= vmax * 0.5
    base = 0 if zero else vmin
    raw = (vmax - base) / 4 or vmax / 4
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    if step < 10:
        # Player counts are whole numbers, so a scale of 2.5, 5, 7.5 would be
        # labelled with numbers nobody can have.
        step = max(1, math.ceil(step))
    if step == int(step):
        step = int(step)
    lo = 0 if zero else math.floor(vmin / step) * step
    top = math.ceil(vmax / step) * step
    if top <= lo:
        top = lo + step
    n = round((top - lo) / step)
    return lo, top, [lo + i * step for i in range(n + 1)]


def axis_day(ts):
    """'Oct 30, 2026' - the dates along the bottom always carry the year."""
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f"{d:%b} {d.day}, {d.year}"


def graph_frame(h, days, ticks, y, latest):
    """The HTML laid over a chart: (behind, in_front).

    h: the chart's height in px (the viewBox height, kept level with the CSS).
    days: the timestamps along the bottom. ticks: values for the scale.
    y: value -> viewBox y. latest: [(value, hue)] for the newest point of each line.
    """
    pc = lambda v: round(y(v) / h * 100, 2)
    # Where each newest-value label sits, in px, pushed apart if two would overlap.
    want = sorted(((y(v), v, c) for v, c in latest), key=lambda t: (t[0], -t[1]))
    placed = []
    for py, v, c in want:
        if placed and py - placed[-1][0] < 15:
            py = placed[-1][0] + 15
        placed.append((py, v, c))
    # Pushed down past the bottom of the chart they would run into the dates, so
    # the lowest stays on the axis and the others make room above it instead.
    if placed and placed[-1][0] > h - GRAPH_PAD_BOT:
        floor = h - GRAPH_PAD_BOT
        for k in range(len(placed) - 1, -1, -1):
            py, v, c = placed[k]
            placed[k] = (min(py, floor), v, c)
            floor = placed[k][0] - 15
    behind = "".join(f'<i class="gg" style="top:{pc(t)}%"></i>' for t in ticks)
    behind += "".join(
        f'<span class="gyl" style="top:{pc(t)}%">{compact_num(t)}</span>'
        for t in ticks if all(abs(y(t) - py) >= 14 for py, _, _ in placed))
    front = ""
    for py, v, c in placed:
        front += (f'<i class="glast" style="top:{pc(v)}%;border-color:var(--{c})"></i>'
                  f'<span class="gyl gnow" style="top:{round(py / h * 100, 2)}%;'
                  f'color:var(--{c})">{compact_num(v, 1)}</span>'
                  f'<b class="gend" style="top:{pc(v)}%;border-color:var(--{c})"></b>')
    mid = days[len(days) // 2]
    front += (f'<span class="gxl" style="left:0">{axis_day(days[0])}</span>'
              f'<span class="gxl gmid" style="left:50%">{axis_day(mid)}</span>'
              f'<span class="gxl gright" style="right:0">{axis_day(days[-1])}</span>')
    return behind, front


def wash(gid, hue, strength):
    """A wash under a line that fades out towards the bottom."""
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" style="stop-color:var(--{hue})" stop-opacity="{strength}"/>'
            f'<stop offset="1" style="stop-color:var(--{hue})" stop-opacity="0"/>'
            f'</linearGradient>')


def scale_note(lo):
    """Said in words whenever the scale does not start at zero."""
    return (f' The scale starts at {lo:,}, not zero, so the ups and downs show.'
            if lo else "")


GRAPH_CSS = """
.scrub.gax{margin:14px 0 30px 48px}
#dead .scrub.gax{margin:16px 0 30px 48px}
.scrub.gax>svg{position:relative}
.scrub.gax .gg{position:absolute;left:0;right:0;height:0;
border-top:1px solid var(--line);pointer-events:none}
.scrub.gax .gyl{position:absolute;right:calc(100% + 8px);transform:translateY(-50%);
font-size:.74rem;line-height:1;color:var(--mut);white-space:nowrap;pointer-events:none;
font-variant-numeric:tabular-nums}
.scrub.gax .gyl.gnow{font-weight:800;font-size:.78rem}
.scrub.gax .glast{position:absolute;left:0;right:0;height:0;border-top:2px dotted;
opacity:.8;pointer-events:none;transform:translateY(-1px)}
.scrub.gax .gend{position:absolute;left:100%;width:14px;height:14px;border-radius:50%;
background:var(--solid);border:3px solid;transform:translate(-50%,-50%);
pointer-events:none;box-shadow:0 0 8px hsl(var(--glowh) 92% 66%/.55)}
.scrub.gax .gxl{position:absolute;top:calc(100% + 9px);font-size:.74rem;line-height:1;
color:var(--mut);white-space:nowrap;pointer-events:none}
.scrub.gax .gxl.gmid{transform:translateX(-50%)}
.scrub.gax .pdot.gspk{width:11px;height:11px;z-index:1}
.hleg .k.spk{width:9px;height:9px;border-radius:50%;background:var(--alt);
border:1.5px solid var(--ink);margin-bottom:1px}
@media(max-width:420px){.scrub.gax .gxl.gmid{display:none}}
"""

# Every draggable graph (game pages, /compare, /busiest-hours) takes keyboard focus
# so the arrow keys work. Chrome then draws the focus ring after a plain mouse
# click too, which reads as a box stuck around the chart; keep it for the keyboard.
GRAPH_CSS += (".graph:focus:not(:focus-visible){outline:none}"
              ".graph:focus-visible{outline:2px solid var(--acc);outline-offset:3px}")
