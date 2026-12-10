"""Q443: live room decisions re-checked on 3 independent ranking-draw sets (d0 = lab X['ss'], d1/d2 = track 3 q443 ss2/ss3, same ladders and copula).
Means: ss (draws rescaled to the lab SS mean) or props (rescaled per player to props mean: main X['props'], labx X['pp']). Pools: existing avg pools (only the k3 ranking changes).
Kinds: main (T3-75), sunmon, early (q400 labx). Plans top20 (distinct) vs t3x4+8 in $3 20-max rooms. argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7,11,13").split(",")]
I = np.arange(20); PL = {"top20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]]}
if os.environ.get("PLANS") == "depth": PL.update({"deep": np.r_[[0] * 4, np.tile(I[1:3], 2), np.tile(I[3:7], 2), I[7:11]], "t1x8+12": np.r_[[0] * 8, I[1:13]], "t5x2+10": np.r_[np.tile(I[:5], 2), I[5:15]], "t3x3+11": np.r_[np.tile(I[:3], 3), I[3:14]]})
SRC = [(f, "main") for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))] + [(f, "x") for f in sorted(glob.glob("/home/user/labx/lab_*.pkl"))] + [(f, "p") for f in sorted(glob.glob("/home/user/labp/lab_*.pkl"))]
def job(arg):
    f, src = arg; lab = pickle.load(open(f, "rb")); rows = []
    if src == "main": kind, pk, dd, pdir = "main", "props", "/mnt/project-files/research/t375/draws", "/home/user/t375p/pools"
    elif src == "p":
        if lab.get("q435") is None: return rows
        kind, pk, dd, pdir = "thumon", "pp", "/mnt/project-files/research/labp/draws", "/home/user/labp/gen/lab"
    else:
        if not lab.get("q400"): return rows
        kind = "early" if "Early" in lab.get("kind", "") else ("sunmon" if "Sun-Mon" in lab.get("kind", "") else None); pk, dd, pdir = "pp", "/mnt/project-files/research/labx/draws", "/home/user/labx/gen/lab"
        if kind is None: return rows
    if os.environ.get("KINDS") and kind not in os.environ["KINDS"].split(","): return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or (dd and not os.path.exists(f"{dd}/draws_{cid}.npz")): return rows
    z = np.load(f"{dd}/draws_{cid}.npz") if dd else None
    if z is not None: assert list(z["ids"]) == keys, cid
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); ssm = X0.mean(1); ppm = np.array([float(np.mean(lab["X"][k][pk])) for k in keys])
    D = {"d0": X0, "d1": z["ss2"].T.astype(np.float32), "d2": z["ss3"].T.astype(np.float32)} if z is not None else {"d0": X0}
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]
        if os.environ.get("NOTNF") and kind == "thumon":  # Q488: drop candidates holding a Thursday-game player, so the whole lineup stays swappable until Sunday
            import pandas as _pd; _g = _pd.read_csv("/home/user/ext_dl/games.csv"); _g = _g[_g.gameday == str(lab["date"])[:10]]; tnf = set(_g.home_team.replace("LA", "LAR")) | set(_g.away_team.replace("LA", "LAR"))
            L = [c for c in L if not any(P[i]["team"] in tnf for i in c)]
            if len(L) < 60: continue
        Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn, Xd in D.items():
            mu = np.maximum(Xd.mean(1), 1e-6)
            posv = np.array([P[k]["pos"] for k in keys]); hpv = np.array([bool(P[k].get("has_props")) for k in keys]) if kind == "main" else np.array([abs(float(np.mean(lab["X"][k]["pp"])) - float(np.mean(lab["X"][k]["sm"]))) > 1e-3 for k in keys])
            FC = {("DST", False): .734, ("QB", False): .894, ("QB", True): 1.108, ("RB", False): .801, ("RB", True): 1.161, ("TE", False): .777, ("TE", True): 1.161, ("WR", False): .853, ("WR", True): 1.225}  # Q447b: act/props by pos x has_props, fit 2024 main labs (proj >= 6)
            fcv = np.array([FC.get((q, h), 1.0) for q, h in zip(posv, hpv)]);
            LIN = {"QB": (.976, 2.135), "RB": (1.048, 1.406), "WR": (1.135, .716), "TE": (.819, 2.79)}; NPR = {"QB": .894, "RB": .869, "WR": .85, "TE": .726, "DST": .649}  # Q450: 2024 main labs, props players linear, no-props x ratio of SS
            plin = np.array([(LIN[q][1] + LIN[q][0] * v) if (h and q in LIN) else NPR.get(q, 1.0) * w for q, h, v, w in zip(posv, hpv, ppm, ssm)]); plin_nd = np.where(posv == "DST", ssm, plin); MO = [("ss", ssm), ("props", ppm), ("mx", (ssm + ppm) / 2)] + [(f"sw_{q}", np.where(posv == q, ssm, ppm)) for q in ("QB", "RB", "WR", "TE", "DST")] + [("pcal", ppm * fcv), ("pcal_hp", np.where(hpv, ppm * fcv, ppm)), ("plin", np.maximum(plin, .1)), ("plin_nd", np.maximum(plin_nd, .1))]
            if any(x.startswith(("night", "dayp")) for x in os.environ.get("MEANS", "").split(",")):  # also covers nightf / daypf
                NM = pickle.load(open("/home/user/q182/q470_map.pkl", "rb")).get(str(lab["date"])[:10], {}); off = np.isin(posv, ["QB", "RB", "WR", "TE"])
                tmv = np.array([P[k]["team"] for k in keys]); nightv = np.array([NM.get(t, (0, False))[1] for t in tmv]); Tv = np.array([max(NM.get(t, (22, False))[0], 10) for t in tmv])
                dayteams = sorted({t for t, (T_, nt) in NM.items() if not nt and t in set(tmv)}); rs = np.random.default_rng(int(cid) % 9973 + s); pl = set(rs.choice(dayteams, size=min(len(dayteams), max(1, int(nightv.any()) * len({t for t in tmv[nightv]}))), replace=False)) if dayteams else set()
                placv = np.isin(tmv, list(pl))
                for sh in (1, 2):
                    MO.append((f"night{sh}", np.where(off & nightv, ppm * (Tv - sh) / Tv, ppm))); MO.append((f"dayp{sh}", np.where(off & placv, ppm * (Tv - sh) / Tv, ppm)))
            if "ppfix" in os.environ.get("MEANS", ""):  # Q475 fix: unmatched (non-main) players carry SS means; put them on the props level with 2024 day-player props/SS ratios
                unm = np.array([np.array_equal(np.asarray(lab["X"][k]["sm"]), np.asarray(lab["X"][k]["ss"])) for k in keys]) if kind != "main" else np.zeros(len(keys), bool)
                PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}; MO.append(("ppfix", np.where(unm, ssm * np.array([PF.get(q, 1.0) for q in posv]), ppm)))
                if "nightf" in os.environ.get("MEANS", "") or "daypf" in os.environ.get("MEANS", ""):
                    base = MO[-1][1]
                    for sh in (1,): MO.append((f"nightf{sh}", np.where(off & nightv, base * (Tv - sh) / Tv, base))); MO.append((f"daypf{sh}", np.where(off & placv, base * (Tv - sh) / Tv, base)))
            if "dayb" in os.environ.get("MEANS", ""):  # Q478: day-game level shift: skill x1.02 with DST x0.96 (+1 total costs a DST ~0.3 pts), and the reverse as a control
                skill = np.isin(posv, ["QB", "RB", "WR", "TE"]); MO.append(("dayb", np.where(skill, ppm * 1.02, ppm * .96))); MO.append(("dayr", np.where(skill, ppm * .98, ppm * 1.04)))
            for mn, tgt in [(a, b) for a, b in MO if a in os.environ.get("MEANS", "ss,props").split(",")]:
                X = Xd * (tgt / mu)[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T; k50 = selc(L, T.mean(0) + 3 * T.std(0), 50)
                if len(k50) < 20: continue
                for pl, ix in PL.items():
                    a = A[np.array(k50[:20])][ix]
                    for pts, pay in bds: rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, draw=dn, means=mn, plan=pl, prize=prize(a, pts, pay).sum(), cost=60.0, mp=pct(a, pts).mean(), n=len(pts)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 1))) as p:
        for r in p.imap_unordered(job, SRC): rows += r
    df = pd.DataFrame(rows); df.to_pickle(os.environ.get("OUT", "/home/user/q182/q443.pkl")); df = df[df.yr.isin(["2024", "2025"])]
    def roi(q):
        t = q.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum")); return t.p.sum() / t.c.sum() - 1, (t.p.sum() - t.p.max()) / (t.c.sum() - t.c[t.p.idxmax()]) - 1
    for (k, mn), g in df.groupby(["kind", "means"]):
        for dn, h in g.groupby("draw"):
            s = f"{k:6} {mn:5} {dn}: "
            for y, q in h.groupby("yr"):
                r = {pl: roi(qq) for pl, qq in q.groupby("plan")}; s += f"{y} t3x4+8 {r['t3x4+8'][0]:+.0%} ({r['t3x4+8'][1]:+.0%}) distinct {r['top20'][0]:+.0%} | "
            r = {pl: roi(qq) for pl, qq in h.groupby("plan")}; s += f"pooled t3x4+8 {r['t3x4+8'][0]:+.0%} ({r['t3x4+8'][1]:+.0%}) distinct {r['top20'][0]:+.0%}"
            print(s)
