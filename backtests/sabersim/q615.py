"""Q615 (Alex 12/10): reverse-engineer every real top-10 lineup in the big main-slate rooms (DK $3 Play-Action 20-max and the
Millionaire, 50K+ entries, 2024-26 SaberSim lb archive). Pre-lock inputs: SS proj / p95 / pre-lock projected ownership / salary,
game ids; outcome: SS actuals. Per top-10 lineup: q150 attrs plus field percentile of each attr; boom players (actual >= SS p95),
the "smash game" (game with the most of its points) and its share; QB own rank; how many of its players were top-3 chalk at their
position; projection percentile in the field. Field reference = all lineups of the same board.
Writes /mnt/project-files/research/top10/top10_lineups.csv (one row per lineup, players listed) and prints the summary."""
import os, csv, gzip, json, collections
import numpy as np
import ssload, q150
LB = "/home/user/sslb/leaderboards/nfl"; OUT = "/mnt/project-files/research/top10"; os.makedirs(OUT, exist_ok=True)
ORD = {"QB": 0, "RB": 1, "WR": 2, "TE": 3, "DST": 5}
rows = [r for r in csv.DictReader(open("/home/user/sslb/contests_index.csv")) if r["game_type"] == "Classic" and r["slate_name"].endswith("Main")
        and int(r["entries"] or 0) >= 50000 and ("Play-Action" in r["name"] or "Millionaire" in r["name"]) and os.path.exists(f"{LB}/contest_{r['contest_id']}.json.gz")]
recs, zsum = [], collections.defaultdict(list)
for r in sorted(rows, key=lambda r: r["date"]):
    try: pl = ssload.players(r["slate_dir"])
    except FileNotFoundError: continue
    raw = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt"))); pid = {x["pid"]: j for j, x in enumerate(raw)}
    d = json.load(gzip.open(f"{LB}/contest_{r['contest_id']}.json.gz")); P, pts = [], []
    for l in d["lineups"]:
        ids = l.get("pids") or []
        if len(ids) != 9 or None in ids or any(x not in pid for x in ids): continue
        js = [pid[x] for x in ids]; js.sort(key=lambda j: (ORD.get(pl[j]["pos"], 4), -pl[j]["sal"]))
        if pl[js[0]]["pos"] != "QB" or pl[js[8]]["pos"] != "DST": continue
        P.append(js); pts.append(float(l["points"] or 0))
    if len(P) < 1000: continue
    P, pts = np.array(P), np.array(pts); o = np.argsort(-pts, kind="stable"); P, pts = P[o], pts[o]; n = len(pts)
    A = q150.attrs(dict(pl=pl, P=P))
    g = lambda k: np.array([np.nan_to_num(p[k]) for p in pl], float)
    proj, p95, own, act, sal = g("proj"), g("p95"), g("proj_own_mme"), g("actual"), g("sal")
    pos = np.array([p["pos"] for p in pl]); gid = np.array([p["gid"] for p in pl])
    # chalk rank by position (pre-lock projected ownership)
    crank = np.zeros(len(pl), int)
    for ps in set(pos):
        ix = np.where(pos == ps)[0]; rk = np.argsort(np.argsort(-own[ix])); crank[ix] = rk + 1
    boom = act >= np.maximum(p95, 1)
    Ab = {"booms": boom[P].sum(1).astype(float)}
    for k, a in list(A.items()) + list(Ab.items()):
        zsum[k].append((a[:10].mean() - a.mean()) / (a.std() or 1))
    fieldmean = {k: float(a.mean()) for k, a in list(A.items()) + list(Ab.items())}
    for t in range(10):
        js = P[t]; gp = collections.Counter(); [gp.__setitem__(gid[j], gp[gid[j]] + act[j] * (1.5 if False else 1)) for j in js]
        sg, sv = gp.most_common(1)[0]
        rec = dict(date=r["date"], contest=r["contest_id"], room="PA" if "Play-Action" in r["name"] else "Milly", entries=n, rank=t + 1, points=pts[t],
                   proj=A["proj"][t], proj_pct=float((A["proj"] < A["proj"][t]).mean()), own_sum=A["own_sum"][t], own_pct=float((A["own_sum"] < A["own_sum"][t]).mean()),
                   sal_left=A["sal_left"][t], n_own_lt5=A["n_own<5"][t], qb_wrte=A["qb_wrte"][t], bringback=A["bringback"][t], max_game=A["max_game"][t], n_games=A["n_games"][t],
                   booms=int(boom[js].sum()), field_booms=fieldmean["booms"], smash_game_share=sv / max(act[js].sum(), 1), qb_chalk_rank=int(crank[js[0]]),
                   n_top3_chalk=int((crank[js] <= 3).sum()), p95_sum=A["p95"][t],
                   players="; ".join(f"{pl[j]['pos']} {pl[j]['name']} ${pl[j]['sal']} proj {proj[j]:.1f} own {own[j]:.1f}% act {act[j]:.1f}{' BOOM' if boom[j] else ''}" for j in js))
        recs.append(rec)
    print(r["date"], r["contest_id"], rec["room"], n, flush=True)
with open(f"{OUT}/top10_lineups.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
import pandas as pd
D = pd.DataFrame(recs); D["yr"] = D.date.str[:4]
print(f"\nboards {D.contest.nunique()}, top-10 lineups {len(D)}")
print("\nmean top-10 minus field mean, in field SDs (avg over boards):")
for k, v in sorted(zsum.items(), key=lambda t: -abs(np.mean(t[1]))): print(f"  {k:12} {np.mean(v):+.2f}  (boards with + sign {np.mean(np.array(v) > 0):.2f})")
cols = ["proj_pct", "own_pct", "sal_left", "n_own_lt5", "qb_wrte", "bringback", "max_game", "n_games", "booms", "field_booms", "smash_game_share", "qb_chalk_rank", "n_top3_chalk"]
print("\nby year and room (means):"); print(D.groupby(["yr", "room"])[cols].mean().round(2).to_string())
for c in ("qb_wrte", "bringback", "max_game", "booms", "qb_chalk_rank"):
    print(f"\n{c} distribution (share of top-10 lineups):", D[c].value_counts(normalize=True).sort_index().round(3).to_dict())
D.to_pickle("/home/user/q615.pkl")
