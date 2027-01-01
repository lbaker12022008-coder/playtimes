# Part of build_site.py: the picture a week page shows when its link is shared.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.
#
# WHAT IT IS (1 Jan 2027). A link to /this-week posted in Discord used to show the
# plain logo card every page shares. This draws a 1200x630 PNG per week - the top
# five games with their own icons, rank and typical player count - so the preview
# itself says what the link is about, which is what gets a link clicked.
#
# HOW, with nothing installed. The build server installs nothing (the rule
# roblox_api.py and app_icon() follow), so there is no Pillow and no font engine.
#   - Text comes from brand/font/glyphs.json: every glyph of Nunito (SIL Open Font
#     License, brand/font/OFL.txt; it is already in the site's own font stack)
#     rendered ONCE, at three sizes, as coverage masks. Only plain ASCII and a few
#     punctuation marks are in it; any other letter is folded to ASCII or dropped.
#     To change a size or weight, re-render the file - the script that made it
#     drew each glyph on a browser canvas and saved its alpha; it is not in the repo.
#   - Icons are Roblox's own 150x150 PNG icons, read with roblox_api's PNG reader.
#     A game whose icon cannot be read gets a plain card with its rank instead.
#   - Written with _png() from app_files.py.
#
# WHAT IT SAYS. "Typical players" - the same figure the page ranks by - and never
# "live" or "right now": a preview is cached by Discord for days. If a week has no
# ranking yet, the week before is shown and labelled as last week; with neither,
# the page keeps the plain logo card.

import base64

SHARE_W, SHARE_H = 1200, 630
SHARE_BG = (10, 10, 15)
SHARE_CARD = (23, 21, 33)
SHARE_INK = (245, 243, 255)
SHARE_MUT = (167, 160, 190)
SHARE_ACC = (192, 132, 252)
SHARE_ACC_SOLID = (168, 85, 247)

_FONTS = None


def _fonts():
    global _FONTS
    if _FONTS is None:
        # _HERE is build_site.py's own folder: this part runs in its namespace.
        path = os.path.join(_HERE, "brand", "font", "glyphs.json")
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        _FONTS = {}
        for k, fnt in raw.items():
            gl = {}
            for ch, (adv, ox, oy, w, h, data) in fnt["glyphs"].items():
                mask = zlib.decompress(base64.b64decode(data)) if data else b""
                gl[ch] = (adv, ox, oy, w, h, mask)
            _FONTS[k] = {"px": fnt["px"], "ascent": fnt["ascent"], "g": gl}
    return _FONTS


def _ascii(text):
    """Game names are Roblox creators' text: fold accents, keep what the font has."""
    text = html.unescape(text)
    text = unicodedata.normalize("NFKD", text)
    have = _fonts()["name"]["g"]
    out = "".join(ch for ch in text if ch in have)
    return " ".join(out.split())


class _Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes((bg[0], bg[1], bg[2], 255)) * (w * h))

    def blend(self, x, y, col, a):
        """Lay col over pixel (x, y) at coverage a (0..1)."""
        if a <= 0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 4
        p = self.px
        if a >= 1:
            p[i], p[i + 1], p[i + 2] = col
            return
        p[i] = int(p[i] + (col[0] - p[i]) * a + 0.5)
        p[i + 1] = int(p[i + 1] + (col[1] - p[i + 1]) * a + 0.5)
        p[i + 2] = int(p[i + 2] + (col[2] - p[i + 2]) * a + 0.5)

    def rrect_cover(self, x, y, w, h, r, px, py):
        """How much of pixel (px, py) a rounded rectangle covers, smoothed at the corners."""
        cx = min(max(px + 0.5, x + r), x + w - r)
        cy = min(max(py + 0.5, y + r), y + h - r)
        d = math.hypot(px + 0.5 - cx, py + 0.5 - cy)
        return max(0.0, min(1.0, r - d + 0.5))

    def rrect(self, x, y, w, h, r, col, alpha=1.0):
        for py in range(max(0, int(y)), min(self.h, int(y + h) + 1)):
            for px in range(max(0, int(x)), min(self.w, int(x + w) + 1)):
                c = self.rrect_cover(x, y, w, h, r, px, py)
                if c > 0:
                    self.blend(px, py, col, c * alpha)

    def circle(self, cx, cy, rad, col):
        for py in range(int(cy - rad) - 1, int(cy + rad) + 2):
            for px in range(int(cx - rad) - 1, int(cx + rad) + 2):
                d = math.hypot(px + 0.5 - cx, py + 0.5 - cy)
                self.blend(px, py, col, max(0.0, min(1.0, rad - d + 0.5)))

    def image(self, rgba, sw, sh, x, y, size, r):
        """A square picture scaled to size (bilinear), with rounded corners."""
        k = sw / float(size)
        for py in range(size):
            fy = min(max((py + 0.5) * k - 0.5, 0), sh - 1)
            y0 = int(fy); y1 = min(y0 + 1, sh - 1); ty = fy - y0
            for px in range(size):
                cov = self.rrect_cover(0, 0, size, size, r, px, py)
                if cov <= 0:
                    continue
                fx = min(max((px + 0.5) * k - 0.5, 0), sw - 1)
                x0 = int(fx); x1 = min(x0 + 1, sw - 1); tx = fx - x0
                a, b = rgba[y0 * sw + x0], rgba[y0 * sw + x1]
                c, d = rgba[y1 * sw + x0], rgba[y1 * sw + x1]
                col = []
                for ch in range(4):
                    top = a[ch] + (b[ch] - a[ch]) * tx
                    bot = c[ch] + (d[ch] - c[ch]) * tx
                    col.append(top + (bot - top) * ty)
                self.blend(x + px, y + py, (int(col[0]), int(col[1]), int(col[2])),
                           cov * col[3] / 255.0)

    def text_width(self, text, font):
        g = _fonts()[font]["g"]
        return sum(g[ch][0] for ch in text if ch in g)

    def fit(self, text, font, width):
        """text, cut with an ellipsis so it fits in width."""
        if self.text_width(text, font) <= width:
            return text
        while text and self.text_width(text.rstrip() + "\u2026", font) > width:
            text = text[:-1]
        return text.rstrip() + "\u2026"

    def wrap(self, text, font, width, most):
        """text broken into at most `most` lines that fit width, the last one cut."""
        words, lines = text.split(), []
        while words and len(lines) < most:
            line = words.pop(0)
            while words and self.text_width(line + " " + words[0], font) <= width:
                line += " " + words.pop(0)
            lines.append(line)
        if words:
            lines[-1] = lines[-1] + " " + " ".join(words)
        return [self.fit(l, font, width) for l in lines]

    def text(self, text, font, x, base, col, align="left"):
        """Draws text with its baseline at base. Returns the width drawn."""
        g = _fonts()[font]["g"]
        wdt = self.text_width(text, font)
        pen = x - wdt if align == "right" else x - wdt / 2.0 if align == "center" else x
        for ch in text:
            if ch not in g:
                continue
            adv, ox, oy, w, h, mask = g[ch]
            gx, gy = int(round(pen)) + ox, base + oy
            for yy in range(h):
                row = yy * w
                for xx in range(w):
                    a = mask[row + xx]
                    if a:
                        self.blend(gx + xx, gy + yy, col, a / 255.0)
            pen += adv
        return wdt

    def png(self):
        return _png(self.w, self.h, bytes(self.px))


def _glow(cv):
    """A soft purple light from the top-left corner, as on the site's dark theme."""
    for py in range(cv.h):
        for px in range(0, cv.w):
            d = math.hypot(px - 120, (py - 40) * 1.6) / 900.0
            a = max(0.0, 0.22 * (1 - d))
            if a > 0:
                cv.blend(px, py, SHARE_ACC_SOLID, a * a * 4.5)


def share_image_png(title, sub, games, icons):
    """The picture. games is [(rank, name, typical)], up to five; icons is
    {rank: (rgba, w, h)} for the ones whose icon could be read."""
    cv = _Canvas(SHARE_W, SHARE_H, SHARE_BG)
    _glow(cv)
    # The brand, top left, and the address top right.
    logo = 52
    pix = _app_icon_pixels(logo, 2)
    cv.image([tuple(pix[i:i + 4]) for i in range(0, len(pix), 4)], logo, logo,
             48, 34, logo, 12)
    cv.text(SITE, "name", 114, 71, SHARE_INK)
    cv.text("playtimestats.com", "small", SHARE_W - 48, 69, SHARE_MUT, align="right")
    # The heading.
    cv.text(cv.fit(_ascii(title), "title", SHARE_W - 96), "title", 48, 168, SHARE_INK)
    cv.text(cv.fit(_ascii(sub), "name", SHARE_W - 96), "name", 50, 214, SHARE_MUT)
    # Five cards.
    n = max(1, len(games))
    cw, gap = 204, 25
    x0 = (SHARE_W - (5 * cw + 4 * gap)) // 2
    top, ch, isz = 246, 330, 168
    for i, (rank, name, typ) in enumerate(games[:5]):
        x = x0 + i * (cw + gap)
        cv.rrect(x, top, cw, ch, 22, SHARE_CARD)
        ix, iy = x + (cw - isz) // 2, top + 16
        if rank in icons:
            rgba, w, h = icons[rank]
            cv.image(rgba, w, h, ix, iy, isz, 16)
        else:
            cv.rrect(ix, iy, isz, isz, 16, (40, 36, 56))
        # The rank, in a badge over the icon's corner.
        cv.circle(ix + 24, iy + 24, 21, SHARE_ACC_SOLID)
        cv.text(str(rank), "name", ix + 24, iy + 35, SHARE_BG, align="center")
        lines = cv.wrap(_ascii(name) or "Roblox game", "small", cw - 20, 2)
        base = iy + isz + (36 if len(lines) == 2 else 50)
        for k, line in enumerate(lines):
            cv.text(line, "small", x + cw // 2, base + 30 * k, SHARE_INK, align="center")
        cv.text(f"{short(typ)} players", "small", x + cw // 2, iy + isz + 104,
                SHARE_ACC, align="center")
    cv.text("Typical players each day, from our own counts. Not made by Roblox.",
            "small", 48, SHARE_H - 26, SHARE_MUT)
    return cv.png()


def week_share_image(s, fallback=None):
    """The PNG for one week's page, or None to keep the plain logo card.

    s is week_stats(); fallback is the last finished, ranked week, used when s has
    no ranking yet, and then labelled as last week rather than passed off as this.
    """
    src, label = s, None
    if not s["ranked"]:
        if not fallback or not fallback["ranked"]:
            return None
        src, label = fallback, f"Last week ({fallback['title']})"
    top = src["ranked"][:5]
    if len(top) < 3:
        return None
    games = [(i + 1, g["c"]["name"], g["typ"]) for i, g in enumerate(top)]
    if label:
        title = "Roblox last week"
        sub = f"Most played games, {src['title']}: {src['dates']}"
    elif s["current"]:
        title = "Roblox this week"
        sub = f"Most played games, {s['title']}: {s['dates']}, so far"
    else:
        # A finished week's picture is kept for good, so it must not say "this week".
        title = f"Roblox in {s['title']}"
        sub = f"Most played games, {s['dates']}"
    icons = {}
    got = roblox_api.fetch_png_icons([g["c"]["uid"] for g in top])
    for i, g in enumerate(top):
        pic = got.get(g["c"]["uid"])
        if pic:
            icons[i + 1] = pic
    return share_image_png(title, sub, games, icons)
