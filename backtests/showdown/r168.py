"""Round 168 (Q359): questionable chalk in Showdown on the _sc set. Games with a Q-tagged (nflverse injury report) player whose modeled field ownership >= OWN (argv3, default .25): near97 with him at full mean vs P(play)=0.80 draws (zeroed in 20% of draws, fit 2024) vs excluded. nocap / cap5 at 1K/5K/12K. argv: season half [own]."""



import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from r88 import wnear
import stratlib as S
SEASON, HALF = int(sys.argv[1]), int(sys.argv[2]); CAL = False; OWN = float(sys.argv[3]) if len(sys.argv) > 3 else .25; PPLAY = 0.80
import csv, re
def norm(s): return re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv)\b\.?', '', s.lower()))
Q = {(int(r['week']), r['team'], norm(r['full_name'])) for r in csv.DictReader(open(f'/tmp/inj/inj_{SEASON}.csv')) if r['game_type'] == 'REG' and r['report_status'] == 'Questionable'}; NFS = (1000, 5000, 12000); CAPS = (0.5, 1, 2, 5)
T3 = __import__('json').load(open(os.path.join(paths.cache('showdown/2026-12-03'), 'payouts.json')))
def cum(NF, top=0.25):
    """Power-law payout over the top 23% with 1st = 25% of an $18.27/entry pool (the 12/3 table's 1st share and pool rate)."""
    m = int(0.23 * NF); r = np.arange(1, m + 1, dtype=float); lo, hi = 0.3, 3.0
    for _ in range(60):
        a = (lo + hi) / 2; w = r ** -a; w /= w.sum()
        lo, hi = (a, hi) if w[0] < top else (lo, a)
    PAY = np.zeros(int(NF * 1.2) + 10); PAY[:m] = w * 18.27 * NF
    return np.concatenate([[0], np.cumsum(PAY)])
CUMS = {NF: cum(NF) for NF in NFS}
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2{os.environ.get('SUF', '')}_{SEASON}.pkl"), "rb")); acc = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    X = v["X"].astype(np.float32).copy(); TR = {"RB": (1.15, 1.65), "WR": (1.025, 1.2), "TE": (1.075, 0.95), "QB": (1.0, 0.9)}
    if CAL:
        for j, p in enumerate(pl):
            if p["pos"] in TR: mm, sc = TR[p["pos"]]; m0 = X[:, j].mean(); X[:, j] = np.maximum(m0 * mm + sc * (X[:, j] - m0), 0)
        mu = X.mean(0); z["mean"] = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    pos = np.array([p["pos"] for p in pl]); nk = (pos[L] == "K").sum(1)
    own = np.array([(pf * (L == j).any(1)).sum() for j in range(len(pl))]); wk = int(g.split("_")[1])
    qj = [j for j, p in enumerate(pl) if (wk, p["team"], norm(p["name"])) in Q and own[j] >= OWN]
    if not qj: continue
    print("Q", g, [(pl[j]["name"], round(float(own[j]), 2), float(act[j])) for j in qj], flush=True)
    R = np.random.default_rng(zlib.crc32(g.encode()) + 9); D = X.shape[0]; sets0 = {}
    hasq = np.isin(L, qj).any(1)
    for mode in ("full", "pplay", "excl"):
        Y = X; zz = z; mask = None
        if mode == "pplay":
            Y = X.copy(); mu2 = mu.copy()
            for j in qj: Y[:, j] *= (R.random(D) < PPLAY); mu2[j] *= PPLAY
            zz = dict(z); zz["mean"] = 1.5 * mu2[L[:, 0]] + mu2[L[:, 1:]].sum(1)
        if mode == "excl": mask = ~hasq
        nr, _ = near_multi(Y, L, fracs=(.97,)); sets0[mode] = (np.lexsort((-zz["mean"], -nr[.97].astype(float))), zz, mask)
    for NF in NFS:
        sets = {}
        for mode, (o97, zz, mk) in sets0.items():
            sets[mode + " nocap"] = pick(o97, zz, None, 150, min_uniq=1, mask=mk); c5 = pf * NF <= 5; sets[mode + " cap5"] = pick(o97, zz, None, 150, min_uniq=1, mask=c5 if mk is None else (c5 & mk))
        for s in range(3):
            cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
            for k, p in sets.items():
                Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                C = CUMS[NF]; pr = (C[np.minimum(above + tie + 1, len(C) - 1)] - C[np.minimum(above, len(C) - 1)]) / (tie + 1)
                a = acc.setdefault((k, NF), [0, 0, 0, 0, 0, 0.0, 0]); a[6] += int((above < 0.01 * NF).sum()); a[5] += float(pr.sum()); a[0] += int((above < 3).any()); a[1] += int((above == 0).any()); a[2] += 1
                a[3] += int(((above < 3) & (tie == 0)).any()); a[4] += int(((above == 0) & (tie == 0)).any())
    print(g, flush=True)
for (k, NF), a in sorted(acc.items(), key=lambda t: (t[0][1], t[0][0])):
    print(f"RES {SEASON} h{HALF} field {NF:6} {k:12} top-3 {a[0]} 1st {a[1]} SOLO top-3 {a[3]} solo 1st {a[4]} n {a[2]} prize {a[5]:.1f} top1pct {a[6]}", flush=True)
