"""Q154: Q153 plus top-10 and 1st place, and top 10 vs the field's top-1% by projection. Q153: classic winner profile by contest size, on the SaberSim JSON boards (585 Main-slate DK classic GPPs, 1K to 300K+, 2024-26).
Per contest: top 1% (min 10 lineups) mean minus field mean, in field SDs, for pre-lock attributes (q150.attrs; flex attrs ignored).
argv: worker k of 4."""
import os, sys, csv, gzip, json, pickle, collections
import numpy as np
import ssload, q150
LB = "/home/user/sslb/leaderboards/nfl"; W = int(sys.argv[1])
rows = [r for r in csv.DictReader(open(os.path.join(ssload.ROOT, "contests_index.csv"))) if r["game_type"] == "Classic" and r["slate_name"].endswith("Main") and os.path.exists(os.path.join(LB, f"contest_{r['contest_id']}.json.gz"))]
out = {}; ORD = {"QB": 0, "RB": 1, "WR": 2, "TE": 3, "DST": 5}
for i, r in enumerate(sorted(rows, key=lambda r: r["contest_id"])):
    if i % 4 != W: continue
    pl = ssload.players(r["slate_dir"]); pix = {}
    for j, p in enumerate(pl): pix.setdefault(json.dumps(None), None)
    raw = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    pid = {x["pid"]: j for j, x in enumerate(raw)}
    d = json.load(gzip.open(os.path.join(LB, f"contest_{r['contest_id']}.json.gz"))); P, pts = [], []
    for l in d["lineups"]:
        ids = l.get("pids") or []
        if len(ids) != 9 or None in ids or any(x not in pid for x in ids): continue
        js = [pid[x] for x in ids]; js.sort(key=lambda j: (ORD.get(pl[j]["pos"], 4), -pl[j]["sal"]))
        if pl[js[0]]["pos"] != "QB" or pl[js[8]]["pos"] != "DST": continue
        P.append(js); pts.append(float(l["points"] or 0))
    if len(P) < 500: continue
    P, pts = np.array(P), np.array(pts); o = np.argsort(-pts, kind="stable"); P, pts = P[o], pts[o]
    A = q150.attrs(dict(pl=pl, P=P)); n = len(pts); q = max(10, int(.01 * n))
    out[r["contest_id"]] = dict(date=r["date"], n=n, entries=int(r["entries"]), maxu=r["max_per_user"], fee=float(r["entry_fee"]),
                                z={k: float((a[:q].mean() - a.mean()) / (a.std() or 1)) for k, a in A.items()}, z10={k: float((a[:10].mean() - a.mean()) / (a.std() or 1)) for k, a in A.items()}, z1={k: float((a[:1].mean() - a.mean()) / (a.std() or 1)) for k, a in A.items()}, zopt={k: float((a[:10].mean() - a[np.argsort(-A["proj"])[:max(10, int(.01 * n))]].mean()) / (a.std() or 1)) for k, a in A.items()}, sdupe=np.array([l.get("sim_dupes") or 0 for l in d["lineups"]][:0]))
    print(r["date"], r["contest_id"], n, flush=True)
pickle.dump(out, open(os.path.join(ssload.CACHE, f"q154_{W}.pkl"), "wb"))
