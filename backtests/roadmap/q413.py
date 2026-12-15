"""Q413: Alex's realized 2026 ROI in the $500K Play-Action ($3, 20-max) from his standings exports (wk 10-13), payouts by rank from the lb archive board of the same contest. Also his top-1% hit rate. Username from jobs/pipeline.py default."""
import gzip, csv, json, numpy as np
ME = "ablakes524"; W = {10: "197645150", 11: "197882011", 12: "198107821", 13: "198386145"}; tot_p = tot_c = 0
for w, cid in W.items():
    rows = [r for r in csv.reader(gzip.open(f"DK-2026-{w}-main_playaction_standings.csv.gz", "rt", encoding="utf-8-sig")) if r and r[0].isdigit()]
    N = len(rows); mine = [r for r in rows if r[2].startswith(ME + " ") or r[2] == ME]
    L = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]; pay = np.sort(np.array([l["payout"] or 0 for l in L], float))[::-1]
    pts_all = np.array([float(r[4]) for r in rows]); prize = 0.0
    for r in mine:
        p = float(r[4]); above = (pts_all > p + .005).sum(); tie = ((pts_all >= p - .005) & (pts_all <= p + .005)).sum(); prize += pay[above:above + tie].sum() / tie
    hits = sum(int(r[0]) <= .01 * N for r in mine); best = min(int(r[0]) for r in mine)
    tot_p += prize; tot_c += 3 * len(mine)
    print(f"wk {w}: entries {len(mine)} prize ${prize:.0f} ROI {prize/(3*len(mine))-1:+.0%} best rank {best:,} of {N:,} top-1% {hits} (field rate {.01*len(mine):.2f})")
print(f"wk 10-13 total: ${tot_p:.0f} on ${tot_c:.0f}, ROI {tot_p/tot_c-1:+.0%}")
