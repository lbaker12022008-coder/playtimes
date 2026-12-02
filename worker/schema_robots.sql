-- How many page views were ignored because they came from a robot. Run once:
--   npx wrangler d1 execute playtime-admin --remote --file worker/schema_robots.sql
--
-- A COUNT PER DAY AND NOTHING ELSE. No path, no User-Agent, no time of day. The
-- only question it has to answer is "how much did the dashboard throw away
-- today", and that needs none of those - see the privacy note at the top of
-- worker/notpeople.js, which this table must not outgrow.
--
-- It exists so that the view count dropping from 642 to a few dozen reads as the
-- filter working rather than as the counter breaking.
CREATE TABLE IF NOT EXISTS robots (
  day TEXT    NOT NULL PRIMARY KEY,   -- YYYY-MM-DD (UTC), like views and dwell
  n   INTEGER NOT NULL DEFAULT 0
);
