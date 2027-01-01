/**
 * Google Analytics 4, read through the Google Analytics Data API (6 Dec 2026, owner's
 * request: "connect to my google analytics", then "just add the tab live when done").
 *
 * WHAT THIS IS, AND WHAT IT IS NOT. The site loads Google Analytics through Tag
 * Manager only after a visitor presses Allow on the cookie box (sitegen/feat_consent.py),
 * so every figure here describes the visitors who said yes and nobody else. It will
 * always be lower than the real traffic, and the panel says so. Nothing here is
 * collected by us: Google reports its own totals about the property, the same
 * relationship gsc.js has with Search Console.
 *
 * AUTHENTICATION reuses the Search Console service account (GSC_CLIENT_EMAIL and
 * GSC_PRIVATE_KEY) and gsc.js's JWT signer with a different scope, so there is no
 * second key to look after. The account has to be added as a Viewer on the GA
 * property, and the Google Analytics Data API has to be enabled in its Cloud project;
 * those are the two steps outside this repo, and a 403 names them.
 *
 * WHAT IS STORED AND WHY. Fetched by the ten-minute cron at most once an hour and
 * kept in admin_meta, so a dashboard load never waits on Google and a Google outage
 * leaves the last figures on screen. The realtime count is fetched in the same sync,
 * so it is "as of the last fetch" and the panel says when that was. Fetch again
 * refreshes both.
 */

import { accessToken, gscConfigured } from "./gsc.js";

const SCOPE = "https://www.googleapis.com/auth/analytics.readonly";
/* The GA4 property's numeric id (Admin, Property details). Not the G- measurement id,
   which is what the page sends to. Overridable without a code change. */
const PROPERTY = "567374318";
const API = "https://analyticsdata.googleapis.com/v1beta/properties/";

const now = () => Math.floor(Date.now() / 1000);
const prop = (env) => String(env.GA_PROPERTY || PROPERTY);

async function call(env, token, method, body) {
  const r = await fetch(API + prop(env) + ":" + method, {
    method: "POST",
    headers: { authorization: "Bearer " + token, "content-type": "application/json" },
    body: JSON.stringify(body)
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = (j.error && j.error.message) || ("status " + r.status);
    throw new Error(r.status === 403
      ? "Google refused access to Analytics property " + prop(env) + ". Check two things: " +
        "the Google Analytics Data API is enabled in the Cloud project, and the service " +
        "account email is added as a Viewer under Admin, Property access management. (" +
        msg + ")"
      : msg);
  }
  return j;
}

/* GA answers every value as a string, and a date as 20261206. */
const n = (v) => Number(v) || 0;
const isoDay = (d) => String(d).replace(/^(\d{4})(\d{2})(\d{2})$/, "$1-$2-$3");

function rows(rep, names) {
  return (rep.rows || []).map((r) => {
    const o = {};
    (r.dimensionValues || []).forEach((d, i) => { o[names[i]] = d.value; });
    (rep.metricHeaders || []).forEach((m, i) => {
      o[m.name] = n(((r.metricValues || [])[i] || {}).value);
    });
    return o;
  });
}

const RANGE = [{ startDate: "29daysAgo", endDate: "today" }];

/* Countries left out of EVERY figure (1 Jan 2027, owner's call: "filter out the china
   bots"). Measured the same day with the source-by-country table: 157 visits from
   China arrived as (direct) plus 8 with no source, 4% engaged and 3 seconds on
   average, while ChatGPT visitors from two dozen other countries were about half
   engaged and stayed 30s-3m. That is a robot, not readers, and it was the top
   "country" and dragging every average down. A real visitor from China is lost
   too, which is the price, and the panel says the filter is on. */
export const EXCLUDE_COUNTRIES = ["China"];
const NOT_EXCLUDED = {
  notExpression: { filter: { fieldName: "country",
    inListFilter: { values: EXCLUDE_COUNTRIES } } }
};
const byDesc = (metric) => [{ metric: { metricName: metric }, desc: true }];

export async function syncGa(env) {
  if (!gscConfigured(env)) return { skipped: "not configured" };
  const token = await accessToken(env, SCOPE);
  const rep = (dims, metrics, extra) => call(env, token, "runReport", {
    dateRanges: RANGE,
    dimensions: dims.map((d) => ({ name: d })),
    metrics: metrics.map((m) => ({ name: m })),
    dimensionFilter: NOT_EXCLUDED,
    ...(extra || {})
  });

  /* Source crossed with country and with landing page (1 Jan 2027, owner's request):
     chatgpt.com was the top source while China was the top country, and the two
     lists alone could not say whether those were the same visitors, or whether they
     were people at all. Engaged sessions and average duration per row are what tell
     a reader from a robot passing through. */
  const detail = ["sessions", "engagedSessions", "averageSessionDuration"];
  const [totals, daily, pages, channels, sources, countries, devices, rt, srcCountry, srcLanding] = await Promise.all([
    rep([], ["activeUsers", "newUsers", "sessions", "screenPageViews",
      "averageSessionDuration", "engagementRate"]),
    rep(["date"], ["activeUsers", "sessions", "screenPageViews"],
      { orderBys: [{ dimension: { dimensionName: "date" } }], limit: 100 }),
    rep(["pagePath"], ["screenPageViews", "activeUsers"],
      { orderBys: byDesc("screenPageViews"), limit: 25 }),
    rep(["sessionDefaultChannelGroup"], ["sessions"],
      { orderBys: byDesc("sessions"), limit: 12 }),
    rep(["sessionSource"], ["sessions"], { orderBys: byDesc("sessions"), limit: 15 }),
    rep(["country"], ["activeUsers"], { orderBys: byDesc("activeUsers"), limit: 15 }),
    rep(["deviceCategory"], ["activeUsers"], { orderBys: byDesc("activeUsers"), limit: 5 }),
    /* Realtime is its own endpoint and covers the last 30 minutes. A failure here
       must not throw the whole sync away. */
    call(env, token, "runRealtimeReport",
      { metrics: [{ name: "activeUsers" }], dimensionFilter: NOT_EXCLUDED })
      .catch(() => null),
    rep(["sessionSource", "country"], detail, { orderBys: byDesc("sessions"), limit: 40 })
      .catch(() => null),
    rep(["sessionSource", "landingPage"], detail, { orderBys: byDesc("sessions"), limit: 40 })
      .catch(() => null)
  ]);
  const cross = (rep, second) => rep ? rows(rep, ["source", second]).map((r) => ({
    source: r.source, [second]: r[second], sessions: r.sessions,
    engaged: r.engagedSessions, avg: r.averageSessionDuration
  })) : [];

  const t = rows(totals, [])[0] || {};
  const payload = {
    property: prop(env), fetched: now(), excluded: EXCLUDE_COUNTRIES,
    totals: {
      users: t.activeUsers || 0, newUsers: t.newUsers || 0, sessions: t.sessions || 0,
      views: t.screenPageViews || 0, avgSession: t.averageSessionDuration || 0,
      engagement: t.engagementRate || 0
    },
    daily: rows(daily, ["date"]).map((r) => ({
      date: isoDay(r.date), users: r.activeUsers, sessions: r.sessions, views: r.screenPageViews
    })),
    pages: rows(pages, ["path"]).map((r) => ({ path: r.path, views: r.screenPageViews, users: r.activeUsers })),
    channels: rows(channels, ["channel"]).map((r) => ({ label: r.channel, n: r.sessions })),
    sources: rows(sources, ["source"]).map((r) => ({ label: r.source, n: r.sessions })),
    countries: rows(countries, ["country"]).map((r) => ({ label: r.country, n: r.activeUsers })),
    devices: rows(devices, ["device"]).map((r) => ({ label: r.device, n: r.activeUsers })),
    bySourceCountry: cross(srcCountry, "country"),
    bySourceLanding: cross(srcLanding, "landing"),
    realtime: rt ? n((((rt.rows || [])[0] || {}).metricValues || [{}])[0].value) : null
  };
  await put(env, "ga_data", JSON.stringify(payload));
  await put(env, "ga_error", "");
  return { ok: true, days: payload.daily.length, pages: payload.pages.length };
}

async function put(env, k, v) {
  try {
    await env.DB.prepare(
      "INSERT INTO admin_meta (k, v, at) VALUES (?1,?2,?3) " +
      "ON CONFLICT (k) DO UPDATE SET v = ?2, at = ?3"
    ).bind(k, v, now()).run();
  } catch (e) { /* the dashboard copes; the cron must not die of it */ }
}

async function meta(env, k) {
  try {
    return await env.DB.prepare("SELECT v, at FROM admin_meta WHERE k = ?1").bind(k).first();
  } catch (e) { return null; }
}

/** What the dashboard shows. Same four states as readGsc, for the same reasons. */
export async function readGa(env) {
  if (!gscConfigured(env)) return { state: "not_configured", property: prop(env) };
  const row = await meta(env, "ga_data");
  const e = await meta(env, "ga_error");
  const err = e && e.v ? e.v : null;
  if (!row || !row.v) return { state: err ? "error" : "never_fetched", property: prop(env), error: err };
  try {
    return { state: "ok", error: err, ...JSON.parse(row.v) };
  } catch (x) {
    return { state: "error", property: prop(env), error: "stored data unreadable" };
  }
}

/** From the ten-minute cron; fetches at most once an hour. */
export async function maybeSyncGa(env) {
  if (!gscConfigured(env)) return { skipped: "not configured" };
  const row = await meta(env, "ga_data");
  const age = row && row.at ? now() - Number(row.at) : Infinity;
  /* After a failure ga_data is not rewritten, so its age keeps growing and this
     retries every tick. Throttle on the error's own timestamp too. */
  const e = await meta(env, "ga_error");
  const errAge = e && e.v && e.at ? now() - Number(e.at) : Infinity;
  if (age < 3600 || errAge < 3600) return { skipped: "fetched recently" };
  return await refreshGa(env);
}

/** Admin-pressed refresh. Records Google's reason on failure so the panel can show it. */
export async function refreshGa(env) {
  if (!gscConfigured(env)) return { ok: false, error: "not configured" };
  try {
    return { ok: true, ...(await syncGa(env)) };
  } catch (err) {
    const msg = (err && err.message) || "that did not work";
    await put(env, "ga_error", msg);
    return { ok: false, error: msg };
  }
}
