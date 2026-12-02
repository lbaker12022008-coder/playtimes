/**
 * Starts the GitHub Actions jobs on time, because GitHub's own timer stopped doing it.
 *
 * Collecting, building and discovering are GitHub Actions workflows with a `schedule`
 * in their files. GitHub treats a schedule as best effort, and on this repo it got
 * steadily worse: `collect` asks for 48 runs a day and was getting about 20 through
 * late November, and from 30 Nov 2026 - the day after a GitHub Actions incident -
 * it fired once or twice a day, with the site build down to one. Every run that did
 * start succeeded, so nothing here was broken; the clock simply was not ticking.
 *
 * Cloudflare's cron is reliable and this worker already wakes every ten minutes for
 * notifications, so it now starts the jobs itself through GitHub's
 * `workflow_dispatch`, which runs when asked rather than when GitHub gets round to it.
 *
 * - Needs `GH_DISPATCH_TOKEN`, a fine-grained GitHub token for this one repository
 *   with "Actions: Read and write" and nothing else. Without it this does nothing,
 *   and the schedules in the workflow files are still there as a backstop - they are
 *   deliberately left in, so a lost or expired token degrades to the old behaviour
 *   rather than to no collection at all.
 * - A job started twice (ours and a late GitHub one) is harmless: every workflow has
 *   a `concurrency` group, so the second waits for the first and a collect run just
 *   adds three more readings.
 * - Times are UTC and must stay level with the crons in .github/workflows and with
 *   `WORKFLOWS[].every` in ops.js. The wrangler cron fires every ten minutes, so each
 *   job is "due" for the one ten-minute slot that contains its time.
 * - It never throws. A failed start is logged and the next slot tries again.
 */

const REPO = "lbaker12022008-coder/playtimes";
const SLOT = 10;   // minutes between cron runs - keep level with wrangler.jsonc

/* Each job and the minutes of the UTC day it should start at. `inputs` are passed
   through workflow_dispatch: discover.yml defaults a hand-started run to a dry run,
   so the clock has to say plainly that this one is for real. */
export const JOBS = [
  { file: "collect.yml", at: range(0, 1440, 30) },
  { file: "build.yml", at: [4 * 60 + 30, 10 * 60 + 30, 16 * 60 + 30, 22 * 60 + 30] },
  /* PAUSED 1 Dec 2026, together with the schedule in .github/workflows/discover.yml
     - see the long comment there for why. This is the line that actually starts it;
     the workflow's own cron is only the backstop. Both have to go back for the
     daily adding to resume.
  { file: "discover.yml", at: [4 * 60], inputs: { dry_run: "false" } } */
];

function range(from, to, step) {
  const out = [];
  for (let m = from; m < to; m += step) out.push(m);
  return out;
}

/* The jobs whose start time falls in the ten-minute slot this moment is in. */
export function dueJobs(date) {
  const now = date.getUTCHours() * 60 + date.getUTCMinutes();
  const slot = now - (now % SLOT);
  return JOBS.filter(j => j.at.some(m => m >= slot && m < slot + SLOT));
}

/* Asks GitHub to start whatever is due. Returns what happened, for the log. */
export async function kickJobs(env, date = new Date(), fetcher = fetch) {
  const token = env.GH_DISPATCH_TOKEN;
  const due = dueJobs(date);
  if (!due.length) return { due: [] };
  if (!token) return { due: due.map(j => j.file), skipped: "no GH_DISPATCH_TOKEN" };
  const results = [];
  for (const job of due) {
    try {
      const res = await fetcher(
        `https://api.github.com/repos/${REPO}/actions/workflows/${job.file}/dispatches`, {
          method: "POST",
          headers: {
            "authorization": `Bearer ${token}`,
            "accept": "application/vnd.github+json",
            "x-github-api-version": "2022-11-28",
            "content-type": "application/json",
            // GitHub refuses a request with no User-Agent. It names the site, never the owner.
            "user-agent": "PlayTime-Clock/1.0 (+https://playtimestats.com)"
          },
          body: JSON.stringify(job.inputs ? { ref: "main", inputs: job.inputs } : { ref: "main" })
        });
      // 204 is GitHub's "started". Anything else is worth seeing in the log.
      results.push({ file: job.file, status: res.status });
    } catch (err) {
      results.push({ file: job.file, status: -1, error: String(err && err.message || err) });
    }
  }
  return { due: due.map(j => j.file), results };
}
