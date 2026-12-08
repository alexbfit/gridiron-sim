"""T3-69: SaberSim means on the 2024-25 synthetic slates (synthv, props-based means). Re-rank the saved pools (seeds 7/11/13)
on draws rescaled to SaberSim means (ss) or the 50/50 average (avg); also projection accuracy props vs SaberSim. Gap to the
hindsight optimum. argv: season."""
import os, sys, pickle, csv, gzip, io, re, unicodedata, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
SEASON = int(sys.argv[1]); CAP = 46600
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t337.py")).read(); exec(src[src.index("def ok8"):src.index("def gen")])
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fields", "sabersim", "nfl")
def nk(s): s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower(); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s); return " ".join(s.split())
idx = [r for r in csv.DictReader(open(f"{R}/millionaire_index.csv")) if "Main" in r["slate_dir"]]
wk1 = datetime.date(2024, 9, 8) if SEASON == 2024 else datetime.date(2025, 9, 7)
data = pickle.load(open(f"{C}/synthv_{SEASON}.pkl", "rb")); po = pickle.load(open(f"{C}/t337synthv_pools_{SEASON}.pkl", "rb")); out = {}; acc = []
for wk, d in sorted(data.items()):
    day = str(wk1 + datetime.timedelta(days=7 * (wk - 1))); cand = [r for r in idx if r["date"] == day]
    if not cand: print("no SS main slate", wk, day); continue
    ss = {}
    for p in csv.DictReader(io.TextIOWrapper(gzip.open(f"{R}/players/{os.path.basename(cand[0]['slate_dir'])}.csv.gz"), encoding="utf-8")):
        if p["proj"]: ss[(nk(p["name"]), p["team"])] = float(p["proj"])
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    sm = {i: ss.get((nk(P[i]["name"]), P[i]["team"])) for i in ids}; hit = [i for i in ids if sm[i] is not None]
    acc += [(P[i]["proj"], sm[i], P[i]["act"]) for i in hit if P[i]["proj"] >= 3]
    Ms = {m: {i: np.asarray(M[i], float) * (((sm[i] if m == "ss" else (sm[i] + P[i]["proj"]) / 2) / max(np.mean(M[i]), .1)) if sm[i] is not None else 1) for i in ids} for m in ("ss", "avg")}
    for s in SEEDS:
        if (wk, s) not in po: continue
        L = po[(wk, s)]["L"]; A = act(L, P)
        for V, MM in (("base", M), ("ss", Ms["ss"]), ("avg", Ms["avg"])):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(wk, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(wk, s, 20, V)] = A[kept[0:40:2]].max() - opt
    print(SEASON, wk, f"matched {len(hit)}/{len(ids)}", flush=True)
a = np.array(acc); print(f"{SEASON} proj accuracy (n {len(a)}): corr props {np.corrcoef(a[:,2], a[:,0])[0,1]:.3f} SS {np.corrcoef(a[:,2], a[:,1])[0,1]:.3f} avg {np.corrcoef(a[:,2], (a[:,0]+a[:,1])/2)[0,1]:.3f}")
pickle.dump(out, open(f"{C}/t369_{SEASON}.pkl", "wb"))
for V in ("ss", "avg"):
    for N in (150, 50, 20):
        dd = np.array([out[(w, s, N, V)] - out[(w, s, N, "base")] for (w, s, n_, v) in out if n_ == N and v == "base"])
        print(f"{SEASON} {V} n {N}: {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} (n {len(dd)})")
