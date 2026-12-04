/**
 * A player-count badge that is actually live: /badge/live/<slug>.svg
 *
 * WHY THIS IS A WORKER ROUTE AND NOT A BUILT FILE
 *
 * sitegen/badges.py already writes /badge/<slug>.svg, and that one deliberately
 * says "18.7K typical" - the average over seven days - rather than a count. Its
 * reasoning is sound and is written out in that file: a BUILT badge is a picture
 * drawn up to six hours ago and then cached in a reader's browser for longer, so a
 * single reading pasted on somebody else's site reads as live when it cannot be.
 *
 * That objection is about files. It does not apply to a picture generated when it
 * is asked for. This route reads the count when the badge is loaded, caches it for
 * a minute, and so can honestly say "now". The two badges are offered side by side
 * rather than one replacing the other: "typical" is the better number for a README
 * that nobody reloads, and "now" is the better one for a page people sit on.
 *
 * It is a SEPARATE PATH, /badge/live/..., and that is load-bearing. Cloudflare's
 * asset layer serves anything matching a file in docs/ before the worker runs, so
 * /badge/<slug>.svg can never reach this code. A path with no file behind it falls
 * through to the worker, which is why this one works and why it must not be
 * renamed to collide with the built one.
 *
 * WHAT IT DOES NOT DO: no script, no cookie, no tracking. It is a picture, and
 * nothing counts who loads it - the page-view beacon lives in the pages' own
 * JavaScript, which a picture does not run. Nothing about the viewer is read,
 * stored or passed on, so a partner embedding this learns nothing about their
 * visitors from us and we learn nothing about them either.
 */
import STATS from "./stats.js";

/* The same public endpoint collector.py uses, so the badge and the recorded
   history can never be reading two different things. */
const ROBLOX = "https://games.roblox.com/v1/games?universeIds=";

/* One minute. Long enough that a page with the badge on it cannot turn into a
   stream of calls to Roblox, short enough that "now" is honest. Cloudflare caches
   the Roblox answer across requests, so a popular partner costs us one call a
   minute however many people are looking. */
const TTL = 60;

const FONT = "Verdana,DejaVu Sans,Geneva,sans-serif";
const NARROW = new Set("iljtfI.,:;!|' ");
const WIDE = new Set("mwMW@%");
const CAPS = new Set("ABCDEFGHJKLNOPQRSTUVXYZ");

/* Ported from text_width() in sitegen/badges.py, and it has to stay in step with
   it or the two badges will not line up beside each other. Verdana is the widest
   common fallback, so a width worked out from it leaves room for any narrower font
   that stands in; each label is also pinned with textLength so it cannot overflow
   whatever the browser actually has. */
function textWidth(s, size) {
  let w = 0;
  for (const ch of s) {
    if (ch.codePointAt(0) >= 0x2e80) w += 1.0;
    else if (WIDE.has(ch)) w += 0.92;
    else if (NARROW.has(ch)) w += 0.36;
    else if (CAPS.has(ch)) w += 0.7;
    else if (ch >= "0" && ch <= "9") w += 0.64;
    else w += 0.6;
  }
  return w * size;
}

/** 9400 -> "9.4K". Matches short() in sitegen/helpers.py. */
function short(n) {
  n = n || 0;
  for (const [div, unit] of [[1e9, "B"], [1e6, "M"], [1e3, "K"]]) {
    if (n >= div) {
      return (n / div).toFixed(1).replace(/\.0$/, "") + unit;
    }
  }
  return String(Math.round(n));
}

const esc = (s) =>
  String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

/** The flat two-part badge, drawn exactly like the built one so they match. */
function svg(left, right, title) {
  const lw = Math.round(textWidth(left, 11)) + 12;
  const rw = Math.round(textWidth(right, 11)) + 12;
  const w = lw + rw;
  const lt = Math.round(textWidth(left, 11));
  const rt = Math.round(textWidth(right, 11));
  const t = esc(title);
  const label = (x, s, tl) => {
    const e = esc(s);
    return '<text x="' + x + '" y="15" fill="#000" fill-opacity=".3" textLength="' + tl +
      '" lengthAdjust="spacingAndGlyphs">' + e + "</text>" +
      '<text x="' + x + '" y="14" textLength="' + tl +
      '" lengthAdjust="spacingAndGlyphs">' + e + "</text>";
  };
  return '<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="20" ' +
    'viewBox="0 0 ' + w + ' 20" role="img" aria-label="' + t + '"><title>' + t + "</title>" +
    '<clipPath id="r"><rect width="' + w + '" height="20" rx="4"/></clipPath>' +
    '<g clip-path="url(#r)"><rect width="' + lw + '" height="20" fill="#2A2733"/>' +
    '<rect x="' + lw + '" width="' + rw + '" height="20" fill="#7E22CE"/></g>' +
    '<g fill="#fff" text-anchor="middle" font-family="' + FONT + '" font-size="11">' +
    label(lw / 2, left, lt) + label(lw + rw / 2, right, rt) + "</g></svg>";
}

function picture(body, seconds) {
  return new Response(body, {
    headers: {
      "content-type": "image/svg+xml; charset=utf-8",
      /* s-maxage lets Cloudflare hold one copy for everybody while each browser
         re-asks after a minute, which is what keeps "now" true on a page somebody
         leaves open. stale-while-revalidate means a slow Roblox never shows a
         reader a broken picture. */
      "cache-control": "public, max-age=" + seconds +
        ", s-maxage=" + seconds + ", stale-while-revalidate=300",
      /* A badge is meant to be hotlinked - that is the entire point - so it is
         explicitly readable from anywhere. */
      "access-control-allow-origin": "*"
    }
  });
}

/** The live count for one universe id, or null. Never a guess. */
async function playingNow(id) {
  try {
    const res = await fetch(ROBLOX + encodeURIComponent(id), {
      cf: { cacheTtl: TTL, cacheEverything: true },
      headers: { accept: "application/json" }
    });
    if (!res.ok) return null;
    const data = await res.json();
    const row = (data && data.data && data.data[0]) || null;
    /* Roblox does not leave out an id it will not talk about: it sends a
       placeholder with id 0 and "[TITLE UNAVAILABLE]". The same trap that once
       collected every dead game into one phantom - see the collector notes. */
    if (!row || !row.id || typeof row.playing !== "number") return null;
    return row.playing;
  } catch (err) {
    return null;
  }
}

/**
 * Answers /badge/live/<slug>.svg, or null if this is not that path so the router
 * can carry on.
 */
export async function handleLiveBadge(request, url) {
  const m = url.pathname.match(/^\/badge\/live\/([a-z0-9-]{1,80})\.svg$/);
  if (!m) return null;

  const slug = m[1];
  const game = (STATS.games || []).find((g) => g.slug === slug);
  if (!game) {
    return new Response("No game with that name", { status: 404 });
  }

  const n = await playingNow(game.id);

  /* Roblox did not answer. The badge says so rather than showing a number we do
     not have, and rather than 404ing into a broken-image icon on somebody else's
     page - a partner's site should never look broken because our source blinked.
     Cached for a few seconds only, so it recovers as soon as Roblox does. */
  if (n === null) {
    return picture(
      svg("Current players", "unavailable",
        game.name + ": we could not reach Roblox just now, so there is no count " +
        "to show. From PlayTime (playtimestats.com)."),
      15);
  }

  /* "Current players", not "Roblox players ... now". The left half names what the
     number IS, which leaves the right half to be only the number - and the word
     "now" then stops being needed twice. It is also the one wording a partner can
     drop beside their own figures without explaining it. */
  return picture(
    svg("Current players", short(n),
      game.name + ": " + n.toLocaleString("en-GB") + " people playing right now, " +
      "read from Roblox when this picture loaded. A live count from PlayTime " +
      "(playtimestats.com), never more than a minute old."),
    TTL);
}
