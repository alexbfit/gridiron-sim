"""RM10 (Q25 synthetic): market tilt on the synthetic Showdown games that have stored pre-lock lines (2026 7am props file
covers weeks 1-3 only, so week 3: one main slate). Implied share of team A = (total/2 + margin_A/2) / total (consensus
median over books). Tilt the 1,000-draw half so the mean fantasy-share of team A moves halfway / fully from the sim's to the
market's. near97 u1, 150. Counts optimum and best <= 10 over games x 2 maps x 2 halves."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from scipy.optimize import brentq
import replay
from synth import LADDER
from rm7 import pick
from rm8 import games_of
NM = {"Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI",
      "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL", "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
      "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC",
      "Los Angeles Rams": "LA", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
      "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB",
      "Tennessee Titans": "TEN", "Washington Commanders": "WAS"}
d = pd.read_csv(paths.REPO + "/data/props_hist/props_2026_7am_full.csv.gz" if hasattr(paths, "REPO") else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/data/props_hist/props_2026_7am_full.csv.gz",
                usecols=["week", "market", "label", "point", "home_team"])
d = d[d.week == 3]; sp = d[d.market == "spreads"].groupby("label").point.median(); tot = d[d.market == "totals"].groupby("home_team").point.median()
home_tot = {NM[h]: t for h, t in tot.items()}; spread = {NM[k]: v for k, v in sp.items()}
from scipy.special import softmax
def tilt(sh, tgt):
    g = lambda t: softmax(t * (sh - sh.mean())) @ sh - tgt
    lo, hi = -150, 150
    t = brentq(g, lo, hi) if g(lo) * g(hi) < 0 else (lo if abs(g(lo)) < abs(g(hi)) else hi)
    return softmax(t * (sh - sh.mean())) * len(sh)
P, M, games = games_of(3); out = collections.defaultdict(list); gaps = []
for g, ids in sorted(games.items()):
    ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]; pls = [P[i] for i in ids]; tms = sorted({p["team"] for p in pls})
    if len(tms) < 2: continue
    A = tms[0]; Tt = next((home_tot[t] for t in tms if t in home_tot), None)
    if Tt is None or A not in spread: print("no line", g); continue
    mshare = (Tt / 2 - spread[A] / 2) / Tt
    for MAP in ("proj", "classic"):
        order = sorted(range(len(pls)), key=(lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))) if MAP == "proj" else (lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L = L[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); Aa = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        ar = np.empty(len(L), int); ar[np.argsort(-Aa, kind="stable")] = np.arange(1, len(L) + 1); ar[Aa >= Aa.max() - .005] = 1
        team = np.array([p["team"] for p in pl])
        for H in (0, 1):
            X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)[H * 1000:(H + 1) * 1000]
            a = X[:, team == A].sum(1); sh = a / np.maximum(a + X[:, team != A].sum(1), 1); gaps.append(mshare - sh.mean())
            S = X.shape[0]; best = np.full(S, -1e9, np.float32)
            for c in range(0, len(L), 8000): best = np.maximum(best, replay.lscores(X, L[c:c + 8000]).max(1))
            for lab, f in (("none", 0), ("half", .5), ("full", 1)):
                tgt = sh.mean() + f * (mshare - sh.mean())
                w = np.ones(S) if f == 0 else tilt(sh, tgt)
                nr = np.zeros(len(L))
                for c in range(0, len(L), 8000): nr[c:c + 8000] = w @ (replay.lscores(X, L[c:c + 8000]) >= .97 * best[:, None])
                p = np.array(pick(np.lexsort((-mean, -nr)), L)); out[lab].append(int(ar[p].min()))
    print(g, "market share", round(mshare, 3), "sim", round(float(sh.mean()), 3), flush=True)
print("mean |market - sim| share gap", round(float(np.mean(np.abs(gaps))), 3))
for lab, v in out.items(): print(f"{lab}: optimum {sum(x == 1 for x in v)} best<=10 {sum(x <= 10 for x in v)} of {len(v)} | median best {int(np.median(v))}")
