"""Round 7: which pre-lock signals predict a player beating his own simulated p90 (the "booms" winners are made of)?
The sim says 10% for everyone. Quintiles per signal, tune weeks 3-6 vs hold 8, 10-13. Players with projection >= 4."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
rows = []
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    gproj = collections.defaultdict(float); tproj = collections.defaultdict(float)
    for i, p in P.items():
        if i in M and p["pos"] != "DST": gproj[p["game"]] += p["proj"]; tproj[p["team"]] += p["proj"]
    for i, p in P.items():
        if i not in M or p.get("act") is None or p["proj"] < 4 or (p.get("status") or "").upper() in ("O", "OUT", "IR"): continue
        x = np.asarray(M[i]); p90 = np.quantile(x, .9)
        rows.append(dict(W=W, pos=p["pos"], boom=float(p["act"] > p90), proj=p["proj"], sal=float(p["salary"]), value=p["proj"] / float(p["salary"]) * 1000,
                         cv=x.std() / max(x.mean(), .1), own=p.get("own") or 0, own_per_proj=(p.get("own") or 0) / p["proj"],
                         props_gap=((p.get("props") or p["proj"]) - (p.get("sim_mean") or p["proj"])), game=gproj[p["game"]], team_share=p["proj"] / max(tproj[p["team"]], 1),
                         team=tproj[p["team"]], q=str(p.get("status") or "") in ("Q", "D")))
print(len(rows), "player-weeks; overall boom rate", np.mean([r["boom"] for r in rows]).round(3))
feats = ["proj", "sal", "value", "cv", "own", "own_per_proj", "props_gap", "game", "team", "team_share"]
for nm, ws in (("tune", {3, 4, 5, 6}), ("hold", {8, 10, 11, 12, 13})):
    R = [r for r in rows if r["W"] in ws]; print(f"\n{nm}: {len(R)} player-weeks, boom rate {np.mean([r['boom'] for r in R]):.3f}")
    for f in feats:
        v = np.array([r[f] for r in R]); y = np.array([r["boom"] for r in R])
        qs = np.quantile(v, [.2, .4, .6, .8]); bins = np.digitize(v, qs)
        rates = [y[bins == k].mean() for k in range(5)]
        print(f"  {f:13} quintile boom rates " + " ".join(f"{r:.3f}" for r in rates) + f"   top-vs-bottom {rates[4] - rates[0]:+.3f}")
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        y = [r["boom"] for r in R if r["pos"] == pos]; print(f"  {pos}: {np.mean(y):.3f} (n={len(y)})")
    y = [r["boom"] for r in R if r["q"]]; print(f"  questionable/doubtful tag: {np.mean(y) if y else float('nan'):.3f} (n={len(y)})")
