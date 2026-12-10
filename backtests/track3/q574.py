"""Q574: Odds API credit tracker (info only, no extra Odds API pulls). The live jobs already print the x-requests-remaining header
(odds.py "requests remaining this month: N", props.py / edges.py / props_nba "remaining N"). This reads those lines from the GitHub
Actions job logs of the workflows that call the API, orders the readings by time, and attributes each drop in "remaining" to the job
that saw it (a rise = the monthly reset). Writes research/live/odds_credits.csv (one row per reading) and odds_credits_summary.txt
(burn per ISO week by workflow, the last reading, average burn over the last 14 days and a projected run-out date; FLAG when under 2 weeks
of runway). argv: [since YYYY-MM-DD] [outdir]. Needs gh (read-only Actions API)."""
import json, re, subprocess, sys, datetime as dt, pandas as pd
REPO = "alexbfit/gridiron-sim"; WF = ["gameday-refresh.yml", "nightly-ingest.yml", "showdown.yml", "side-slate.yml", "nba-daily.yml", "props-restore.yml", "learn-loop.yml"]
SINCE = sys.argv[1] if len(sys.argv) > 1 else (dt.date.today() - dt.timedelta(days=45)).isoformat()
OUT = sys.argv[2] if len(sys.argv) > 2 else "/mnt/project-files/research/live"
gh = lambda p: subprocess.run(["gh", "api", p], capture_output=True, text=True).stdout
RX = re.compile(r"^(\S+Z) .*?remaining(?: this month)?:?\s*\(?(\d+)\)?", re.I)
rows = []
for w in WF:
    for page in range(1, 6):
        js = json.loads(gh(f"repos/{REPO}/actions/workflows/{w}/runs?per_page=100&page={page}&created=>={SINCE}") or "{}").get("workflow_runs", [])
        for run in js:
            for job in json.loads(gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs?per_page=100") or "{}").get("jobs", []):
                for line in gh(f"repos/{REPO}/actions/jobs/{job['id']}/logs").splitlines():
                    m = RX.search(line)
                    if m and "credits left" not in line: rows.append(dict(ts=m.group(1)[:19], workflow=w, job=job["name"], run_id=run["id"], remaining=int(m.group(2))))
        if len(js) < 100: break
R = pd.DataFrame(rows).sort_values("ts").drop_duplicates(["ts", "remaining"]).reset_index(drop=True)
R["ts"] = pd.to_datetime(R.ts, utc=True); R = R.sort_values(["ts", "remaining"], ascending=[True, False]).reset_index(drop=True)
# logs flush a job's lines in the same second out of order, so burn = drop in the running minimum within a billing period;
# a rise of 300+ is a reset or a new key (Nov: a fresh 500-credit key most Sundays; 11/28 a 20K plan; 12/1 its monthly reset)
mn, burn, reset = None, [], []
for v in R.remaining:
    if mn is None or v > mn + 300: burn.append(0); reset.append(mn is not None); mn = v
    else: burn.append(max(0, mn - v)); reset.append(False); mn = min(mn, v)
R["burn"] = burn; R["reset"] = reset
R.to_csv(f"{OUT}/odds_credits.csv", index=False)
now = R.ts.max(); last = int(R.remaining.iloc[-1]); r14 = R[R.ts > now - pd.Timedelta(days=14)]; perday = r14.burn.sum() / 14
runway = last / perday if perday > 0 else float("inf"); out = pd.Timestamp(now) + pd.Timedelta(days=min(runway, 3650))
R["week"] = R.ts.dt.strftime("%G-W%V"); W = R.pivot_table(index="week", columns="workflow", values="burn", aggfunc="sum", fill_value=0).astype(int)
txt = [f"Odds API credits (from job logs since {SINCE}): last reading {last} at {now:%Y-%m-%d %H:%MZ}",
       f"burn last 14 days: {r14.burn.sum():.0f} ({perday:.1f}/day); runway {runway:.1f} days -> projected run-out {out:%Y-%m-%d} (before any monthly reset)",
       ("FLAG: under 2 weeks of runway" if runway < 14 else "ok: 2+ weeks of runway"), f"resets seen: {', '.join(R.ts[R.reset].dt.strftime('%m-%d').tolist()) or 'none'}", "", "burn per ISO week by workflow:", W.to_string()]
open(f"{OUT}/odds_credits_summary.txt", "w").write("\n".join(txt) + "\n"); print("\n".join(txt))
