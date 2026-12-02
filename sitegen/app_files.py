# Part of build_site.py: The app icons, the home-screen manifest and the service worker.
#
# build_site.py loads every file in sitegen/ into ONE shared namespace, in the
# order listed in its PARTS, so anything defined in another part can be used
# here without importing it. An editor may underline those names; that is
# expected. Run `python3 build_site.py` (or a preview build) to check.

# ----------------------------------------------------------------- app icons
# The same logo drawn as PNG, for the three jobs an SVG cannot do: the icon a phone
# shows when the site is added to its home screen, the one Android puts on a splash
# screen, and the one that rides along with a notification.
#
# Drawn here with zlib rather than by installing Pillow, for the same reason
# roblox_api.py reads PNGs by hand: the build server installs nothing. It is also
# why the icons are generated instead of being checked in as binaries - the logo is
# defined once, in logo_svg(), and these cannot drift away from it.
#
# A notification icon especially has to be a PNG. Android draws it at about 24px and
# ignores an SVG entirely, so without this a notification would carry a blank square.

def _png(width, height, pixels):
    """Writes a PNG. pixels is RGBA bytes, width*height*4 of them.

    Colour type 6 is RGBA at 8 bits. Each row is preceded by a zero byte, which is
    PNG's way of saying "this row is stored as-is" rather than as a difference from
    the row above; the pictures are small and simple enough that filtering them
    properly would save little and is one more thing to get wrong.
    """
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    rows = b"".join(b"\x00" + bytes(pixels[y * width * 4:(y + 1) * width * 4])
                    for y in range(height))
    return (b"\x89PNG\r\n\x1a\x0a" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows, 9)) +
            chunk(b"IEND", b""))


# The ring is an arc, not a full circle: logo_svg draws it with a dash of 52 over a
# circumference of about 69, starting at the top, which comes to roughly 271 degrees
# and is what makes it read as a timer running down.
_ARC = 360.0 * 52.0 / (2 * math.pi * 11.0)
_TRI = ((13.4, 11.2), (21.6, 16.0), (13.4, 20.8))


def _inside_triangle(x, y):
    (ax, ay), (bx, by), (cx, cy) = _TRI
    d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
    d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
    d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
    return (d1 <= 0 and d2 <= 0 and d3 <= 0) or (d1 >= 0 and d2 >= 0 and d3 >= 0)


def app_icon(size, supersample=3):
    """The logo as a square PNG. See _app_icon_pixels for the drawing."""
    return _png(size, size, _app_icon_pixels(size, supersample))


def _app_icon_pixels(size, supersample=3):
    """The logo as a square PNG of the given size.

    Full-bleed rather than a circle on transparency: both iOS and Android mask the
    icon to their own shape, and a transparent corner under that mask shows up as a
    grey notch. Edges are smoothed by sampling each pixel several times across,
    which is all the anti-aliasing a shape this simple needs.
    """
    scale = 32.0 / size
    step = 1.0 / (supersample + 1)
    offsets = [(i + 1) * step for i in range(supersample)]
    pixels = bytearray(size * size * 4)
    at = 0
    for py in range(size):
        for px in range(size):
            r = g = b = 0.0
            for oy in offsets:
                v = (py + oy) * scale
                dy = v - 16.0
                for ox in offsets:
                    u = (px + ox) * scale
                    dx = u - 16.0
                    # The background gradient, corner to corner, as in logo_svg.
                    t = (u + v) / 64.0
                    cr = 216 + (168 - 216) * t
                    cg = 180 + (85 - 180) * t
                    cb = 254 + (247 - 254) * t
                    if _inside_triangle(u, v):
                        cr = cg = 10.0
                        cb = 15.0
                    else:
                        dist = math.hypot(dx, dy)
                        if abs(dist - 11.0) <= 1.0:
                            ang = (math.degrees(math.atan2(dy, dx)) + 90.0) % 360.0
                            if ang <= _ARC:
                                # #0A0A0F at 45%, over whatever is behind it.
                                cr += (10 - cr) * 0.45
                                cg += (10 - cg) * 0.45
                                cb += (15 - cb) * 0.45
                    r += cr
                    g += cg
                    b += cb
            n = float(len(offsets) ** 2)
            pixels[at] = int(r / n + 0.5)
            pixels[at + 1] = int(g / n + 0.5)
            pixels[at + 2] = int(b / n + 0.5)
            pixels[at + 3] = 255
            at += 4
    return bytes(pixels)


# ------------------------------------------------------- the home-screen manifest
# What lets a phone add the site to its home screen and open it without browser
# furniture. On an iPhone or iPad that is not a nicety: Apple only allows web
# notifications for a site that has been added to the home screen, so without this
# file notifications could never work on an Apple device at all.
def og_card(w=1200, h=630, logo=360, supersample=2):
    """The picture that shows when a link to the site is shared.

    Fourteen pages had none at all - About, Privacy, Terms, Plan, Compare,
    Busiest hours and the rest - so sharing one in Discord or WhatsApp produced a
    bare line of text with nothing beside it. This audience shares links in
    Discord constantly.

    The homepage DID have one and it was the biggest game's icon, which runs into
    the objection already recorded against giving the homepage a banner: choosing
    one game there reads as an endorsement. It uses this instead.

    Drawn rather than checked in, so it cannot drift from logo_svg() - the rule
    the app icons follow. The first attempt pasted app_icon() onto a dark field
    and looked like a square sticker stuck on a wall, because that icon is
    deliberately full-bleed for the mask iOS and Android put over it. So this
    draws the card itself: the brand gradient across the whole 1200x630, running
    corner to corner as in logo_svg, with the ring and the play button in the
    near-black the logo uses, centred.

    There is no text on it. Any would need a font, and the build server installs
    nothing - the same constraint that keeps roblox_api.py and app_icon() free of
    Pillow. About two seconds to draw, once per build.
    """
    scale = 32.0 / logo                 # card pixels -> the logo's 32-unit space
    cx, cy = w / 2.0, h / 2.0
    step = 1.0 / (supersample + 1)
    offsets = [(i + 1) * step for i in range(supersample)]
    pixels = bytearray(w * h * 4)
    at = 0
    for py in range(h):
        for px in range(w):
            r = g = b = 0.0
            for oy in offsets:
                for ox in offsets:
                    fx, fy = px + ox, py + oy
                    # The gradient runs across the whole card, not the logo box.
                    t = (fx / w + fy / h) / 2.0
                    cr = 216 + (168 - 216) * t
                    cg = 180 + (85 - 180) * t
                    cb = 254 + (247 - 254) * t
                    u = 16.0 + (fx - cx) * scale
                    v = 16.0 + (fy - cy) * scale
                    dx, dy = u - 16.0, v - 16.0
                    if _inside_triangle(u, v):
                        cr = cg = 10.0
                        cb = 15.0
                    else:
                        dist = math.hypot(dx, dy)
                        if abs(dist - 11.0) <= 1.0:
                            ang = (math.degrees(math.atan2(dy, dx)) + 90.0) % 360.0
                            if ang <= _ARC:
                                cr += (10 - cr) * 0.45
                                cg += (10 - cg) * 0.45
                                cb += (15 - cb) * 0.45
                    r += cr
                    g += cg
                    b += cb
            n = float(len(offsets) ** 2)
            pixels[at] = int(r / n + 0.5)
            pixels[at + 1] = int(g / n + 0.5)
            pixels[at + 2] = int(b / n + 0.5)
            pixels[at + 3] = 255
            at += 4
    return _png(w, h, bytes(pixels))


def manifest_json():
    return json.dumps({
        # What the installed app is called: its title bar, the Windows taskbar and
        # Start menu, and the box a browser shows when it offers to install. It is
        # NOT a search engine's business - nothing crawls a manifest - so this is
        # free to say whatever reads best, while the page titles keep "player count"
        # where Google can see it. It said "when Roblox games are busiest" until
        # 18 Nov 2026, which named only half of what the site is for: most people
        # come here for the quiet hours. This matches the homepage's own heading.
        "name": SITE + " - the best times to play Roblox games",
        "short_name": SITE,
        "description": "See when popular Roblox games are busiest and quietest.",
        "start_url": "/?from=app",
        "scope": "/",
        "display": "standalone",
        # Matches the dark palette, because that is what the splash screen uses and a
        # white flash before a near-black page is the one thing people notice.
        "background_color": "#0A0A0F",
        "theme_color": "#0A0A0F",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png",
             "purpose": "maskable"}
        ]
    }, indent=1)


# ---------------------------------------------------------------- service worker
# The small script a browser keeps even when the site is closed. It is the only way
# a notification can be shown at all: the page itself is long gone by the time one
# arrives.
#
# Deliberately NOT a cache or an offline mode. A service worker that serves pages
# from its own copy would hand people yesterday's player counts, which on this site
# is the one thing that must never happen. This one only listens for notifications.
PUSH_SW = """/* PlayTime notifications. Nothing is cached: a cached page here would
   mean stale player counts, which is worse than no page. */
self.addEventListener('install',function(e){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(self.clients.claim())});
self.addEventListener('push',function(e){
var d={};try{d=e.data.json()}catch(err){}
e.waitUntil(self.registration.showNotification(d.title||'PlayTime',{
body:d.body||'',icon:'/icon-192.png',badge:'/icon-192.png',
tag:d.tag||'playtime',data:{url:d.url||'/'}}))});
/* Tapping it should land on the game's page, and should re-use a tab that is
   already open on it rather than piling up windows. */
self.addEventListener('notificationclick',function(e){
e.notification.close();
var want=(e.notification.data&&e.notification.data.url)||'/';
e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true})
.then(function(list){
for(var i=0;i<list.length;i++){
if(list[i].url.indexOf(want)>-1&&'focus' in list[i])return list[i].focus()}
if(self.clients.openWindow)return self.clients.openWindow(want)}))});
"""
