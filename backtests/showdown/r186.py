"""Round 186 (Q631 hold-out): win share / (1 + copies) ranking vs live near97 on the REAL 2026 DK Showdown boards (TNF 12/10 MIN@NE
79K + 44scorcher room; MNF 12/14 PIT@JAX 59K + SE 9.5K), with the live pre-lock 10k matrices (backtests/live/sd_export.py).
Copies: trained = PR 47 production (fit on 2024 only, so out of sample here), soft = live T4 softmax, oracle = real count.
Prize: DK standings have no payouts, so each board gets the payout shape of the nearest-size 2024 real board, scaled to
pool = 0.85 x entries x $1 (results in entry-fee units). Merge-and-pay with tie splits; re-draw control = 3 bootstrap re-draws of
the 10k draws (s, s+1). argv: fm_dir npz_dir. Prints per board and pooled."""
import os, sys, re, csv, glob, collections, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabersim"))
sys.path.insert(0, os.path.join(sys.argv[1], "jobs"))
import json, numpy as np, pandas as pd
import replay, field_model, sdload
from select_lab import pick
from near28 import near_multi
NPZ = sys.argv[2]
BOARDS = [("DK-2026-14-sdpitjax", "198706634", 20), ("DK-2026-14-sdpitjax", "198706651", 1),
          ("DK-2026-14-sdminne", "198629236", 20), ("DK-2026-14-sdminne", "198629234", 150)]
Z24 = sdload.load()


def lkey(l): return set(int(x) for x in l[1:]) | {(-1, int(l[0]))}


def uniq(order, L, n, u):
    keep, sets = [], []
    for j in order:
        s = lkey(L[j])
        if any(len(s - t) < u for t in sets): continue
        keep.append(int(j)); sets.append(s)
        if len(keep) == n: break
    return keep


def ladder(NF):
    z = min(Z24, key=lambda z: abs(np.log(z["NF"] / NF))); pay = np.asarray(z["pay"], float); frac = pay / pay.sum()
    x = (np.arange(len(frac)) + .5) / z["NF"]; xs = (np.arange(NF) + .5) / NF
    p = np.interp(xs, x, frac, right=0) * (NF / z["NF"]); p[xs > x.max()] = 0
    p = p / p.sum() * .85 * NF; p[0] = max(p[0], frac[0] * .85 * NF); return np.sort(p)[::-1]


rows = []
for key, cid, ME in BOARDS:
    d = np.load(f"{NPZ}/{key}.npz"); X0 = d["X"]; meta = json.loads(str(d["meta"]))
    pl = [dict(name=m["name"], pos=m["pos"], team=m["team"], sal=m["sal"], csal=m["csal"], proj=m["proj"]) for m in meta]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); zz = dict(L=L, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1))
    std = pd.read_csv(f"/home/user/mnf/contest-standings-{cid}.csv", usecols=["Points", "Lineup", "Player", "Roster Position", "FPTS"], low_memory=False)
    act = {}
    for r in std.dropna(subset=["Player"]).itertuples():
        v = float(r.FPTS) / (1.5 if r[4] == "CPT" else 1.0)
        nm_ = r.Player.strip()
        if r[4] == "FLEX" or nm_ not in act: act[nm_] = v
    print("missing actuals:", [p["name"] for p in pl if p["name"] not in act])
    ac = np.array([act.get(p["name"], 0.0) for p in pl], np.float32); A = 1.5 * ac[L[:, 0]] + ac[L[:, 1:]].sum(1)
    std = std.dropna(subset=["Lineup"]); NF = len(std); fA = np.sort(std.Points.values.astype(float))[::-1]; pay = ladder(NF)
    idx = {p["name"]: i for i, p in enumerate(pl)}; kmap = {(int(l[0]), tuple(sorted(int(x) for x in l[1:]))): j for j, l in enumerate(L)}
    rc = np.zeros(len(L))
    for s in std.Lineup:
        parts = re.split(r" (CPT|FLEX) ", " " + s)[1:]; nm = [parts[i + 1].strip() for i in range(0, len(parts), 2)]; ro = parts[0::2]
        try: j = kmap.get((idx[nm[ro.index("CPT")]], tuple(sorted(idx[n] for n, r in zip(nm, ro) if r == "FLEX"))))
        except (KeyError, ValueError): j = None
        if j is not None: rc[j] += 1
    pft = field_model.lineup_pf(pl, L, zz["mean"], sal, field=NF, max_entries=ME)
    lg = (zz["mean"] - zz["mean"].max()) / 4.0 - (50000 - sal) / 1000 * .25; pfs = np.exp(lg - lg.max()); pfs /= pfs.sum()
    COP = dict(oracle=rc, trained=pft * (NF - 1), soft=pfs * (NF - 1))

    def mp(ours):
        allp = np.sort(np.concatenate([fA, ours]))[::-1]; pp = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pp)])
        above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
        return (cp[above + tie] - cp[above]) / tie
    t1 = fA[max(0, int(.01 * NF) - 1)]
    for si in range(3):
        X = X0 if si == 0 else X0[np.random.default_rng(si).integers(0, len(X0), len(X0))]
        nr, _ = near_multi(X, L, fracs=(.97,)); o = np.lexsort((-zz["mean"], -nr[.97].astype(float)))
        cand = o[:4000]; T = replay.lscores(X, L[cand]); W = T >= T.max(1, keepdims=True) - 1e-6; ws = (W / W.sum(1, keepdims=True)).mean(0)
        for n in (20, 150):
            pk = {"base": pick(o, zz, None, n, min_uniq=1), "base_u2": pick(o, zz, None, n, min_uniq=2)}
            for nm, sc in (("ws", ws),) + tuple((f"ws_{c}", ws / (1 + COP[c][cand])) for c in ("oracle", "trained", "soft")):
                pk[nm] = uniq(cand[np.lexsort((-zz["mean"][cand], -sc))], L, n, 2)
            for arm, ix in pk.items():
                a = A[np.asarray(ix)]; pz = mp(a)
                rows.append(dict(cid=cid, NF=NF, draw=si, n=n, arm=arm, top1=int((a >= t1).sum()), win=float(a.max() >= fA[0]), prize=float(pz.sum()),
                                 roi=float(pz.sum() / n - 1), bp=float((fA < a.max()).mean()), best=float(a.max()), rcop=float(rc[np.asarray(ix)].sum())))
    print(cid, NF, len(L), "real best", fA[0], "our best possible", A.max(), flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/r186_rows.pkl")
pd.set_option("display.width", 250)
for n in (20, 150):
    print(f"\n--- n{n}: mean over 3 draw sets (0 = live matrix, 1-2 = bootstrap re-draws)")
    print(D[D.n == n].groupby(["cid", "arm"])[["top1", "win", "roi", "bp", "best", "rcop"]].mean().round(3).to_string())
    p = D[D.n == n].pivot_table(index=["cid", "draw"], columns="arm", values="roi")
    print("ROI minus base, per board (mean of draws):"); print((p.sub(p["base"], axis=0)).groupby("cid").mean().round(3).to_string())
    print("re-draw control (base ROI sd across draws per board):", p["base"].groupby("cid").std().round(3).to_dict())
