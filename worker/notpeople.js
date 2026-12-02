/**
 * Is a page view a robot rather than a person?
 *
 * WHY THIS EXISTS. `navigator.webdriver` in build_site.py's HIT keeps our own
 * test browsers out of the figures, and that worked - but it only catches a
 * browser being driven by Puppeteer, Selenium or Playwright. Googlebot and
 * Google's AdSense crawler both run JavaScript and set no such flag, so they ran
 * the beacon like anybody else. Measured on 1 Dec 2026: the site recorded 642
 * views across 487 different pages, 415 of them seen exactly once, which is a
 * sweep of the sitemap and not a person browsing, while only 100 reading-time
 * beacons arrived and Google sent zero clicks all week. The dashboard was
 * measuring crawlers.
 *
 * PRIVACY. The User-Agent is read and thrown away. Nothing about it is stored,
 * nothing is derived from it, and no row anywhere gains a column - exactly the
 * shape of the `navigator.webdriver` check. The Privacy Policy's promise is about
 * what the site RECORDS ("the page address, the date, and that number of seconds,
 * and nothing else"), and that stays true to the letter, so POLICY_DATE does not
 * move. Do not extend this into anything that keeps the string, counts browsers,
 * or splits mobile from desktop: those were asked for and refused on 22 Nov 2026
 * for this very reason.
 *
 * WHAT IT IS NOT. It is not proof against a robot that wants to hide. A crawler
 * can send any User-Agent it likes, and one that runs no JavaScript was never
 * counted in the first place. It is aimed at the honest ones, which identify
 * themselves by name and are what the numbers were actually full of.
 *
 * ON FALSE POSITIVES. A real person wrongly binned is worse here than a robot
 * wrongly counted, because the whole point is to find out how many real people
 * there are. So the list is names and unambiguous words, never a bare brand:
 *   - "google" on its own is NOT used, and that is deliberate. The Google app on
 *     iOS sends "GSA/" in its User-Agent and is a real person reading the site,
 *     so a bare "google" would throw away genuine visitors. Google's crawlers are
 *     named one by one instead.
 *   - "whatsapp" is NOT used either: WhatsApp's link-preview fetcher is a robot,
 *     but an in-app browser can carry the same word and that is a person. The
 *     fetcher runs no JavaScript, so it never reaches the beacon anyway.
 *   - "bot", "crawl" and "spider" ARE used as words, because no mainstream
 *     browser has ever carried one.
 */

/* Grouped so a name can be added to the right line later without re-reading all
   of it. Case-insensitive, so everything here is written in lower case. */
export const ROBOT_UA = new RegExp([
  /* The words that do most of the work. Googlebot, bingbot, AdsBot-Google,
     DotBot, Applebot, GPTBot, SemrushBot, AhrefsBot and hundreds more. */
  "bot", "crawl", "spider", "slurp",
  /* Named crawlers with no such word in them. mediapartners-google is the
     AdSense one, which is very likely what the 30 Nov - 1 Dec spike was. */
  "mediapartners", "google-inspectiontool", "googleother", "google-extended",
  "feedfetcher", "apis-google", "bingpreview", "yandex", "sogou", "baidu",
  "duckduck", "petal", "qwantify", "archive\\.org", "ia_archiver",
  /* Answer engines and model crawlers that do not say "bot". */
  "chatgpt-user", "oai-search", "claude-web", "anthropic-ai", "perplexity",
  "meta-externalagent", "ccbot", "bytespider", "amazonbot",
  /* Link-preview fetchers. Unambiguous names only - see the note above. */
  "facebookexternalhit", "facebot", "twitterbot", "linkedinbot", "discordbot",
  "slackbot", "telegrambot", "redditbot", "embedly", "skypeuripreview",
  /* Driven and headless browsers, which is what webdriver already catches on
     the page - this is the same thing from the server's side, for a run that
     switched the flag off. */
  "headless", "puppeteer", "playwright", "selenium", "webdriver", "phantomjs",
  "cypress", "jsdom", "electron/",
  /* Speed and uptime tooling. These load real pages and would be counted. */
  "lighthouse", "pagespeed", "gtmetrix", "pingdom", "uptime", "statuscake",
  "site24x7", "chrome-privacy-preserving-prefetch",
  /* Scripts and libraries. None of these run JavaScript, so none of them can
     reach the beacon by accident; they are here so that a hand-written POST
     straight at the endpoint does not land in the figures either. */
  "curl", "wget", "python-requests", "aiohttp", "httpx", "go-http-client",
  "okhttp", "java/", "libwww", "httpie", "postman", "axios", "node-fetch",
  "scrapy", "guzzle", "restsharp"
].join("|"), "i");

/**
 * True when this request should not be counted as a page view.
 *
 * An empty or missing User-Agent counts as a robot: every real browser sends
 * one, and the beacon only fires from a browser that has run our JavaScript.
 */
export function isRobot(ua) {
  const s = (ua || "").trim();
  if (!s) return true;
  return ROBOT_UA.test(s);
}

/**
 * Adds one to today's count of ignored views, so the dashboard can say how much
 * it threw away rather than just showing a number that dropped.
 *
 * A COUNT, and nothing else - no path, no User-Agent, no time of day. Knowing
 * "we ignored 540 robot views today" needs none of that, and a table that held
 * any of it would be the thing this file's privacy note refuses.
 *
 * It never throws. The table is created by its own schema file, so a deployment
 * that has not had that run yet must still count real views correctly: losing
 * the robot tally is a missing nicety, while a failed insert here would take the
 * whole beacon down.
 */
export async function countRobot(env, day) {
  try {
    await env.DB.prepare(
      "INSERT INTO robots (day, n) VALUES (?1, 1) " +
      "ON CONFLICT (day) DO UPDATE SET n = n + 1"
    ).bind(day).run();
  } catch (e) {
    /* deliberately ignored - see above */
  }
}
