"""Q476: genlab_k with env ARM = bb0 (no bring-back) | qb1 (QB+1 allowed) | mnf (every 3rd candidate must use a Monday-night QB). Output _<ARM>.pkl. T3-75 helper: offline builder copy on the SaberSim Milly labs (lab_<cid>.pkl); W = contest id; argv: means (ss,props,avg) seeds.
T3-55 helper: roadmap/gen.py (offline builder generator, RM3) with the candidate randomness z as a 4th job field.
Offline copy of the builder's candidate generator (jobs/build_lineups.py build loop) for the roadmap track, since the
lab can't reach the database. Per candidate: score = (0.6*proj + 0.4*sim_p85) * (1 + 0.15*N(0,1)*sim_sd/proj), MILP with
the builder's GPP rules (QB + 2 WR/TE, bring-back 1, no QB+own RB, no DST vs own players, max TE from the week's opts,
<=8 per game), min-uniq from the week's opts vs all prior candidates, and usage block at round(0.35 * n_cand).
Usage: gen.py  -> roadmap/gen/gen_<W>_<seed>_<n>.pkl for the job list in JOBS."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
from multiprocessing import Pool
LABD = os.environ.get("LABD", "/home/user/labx"); C = paths.cache("weekly"); OUTD = LABD + "/gen"; os.makedirs(OUTD + "/lab", exist_ok=True); ARM = os.environ.get("ARM", "live")
import pandas as _pd, datetime as _dt
_G = _pd.read_csv("/home/user/nfv/games.csv")
def mnf_teams(date):
    d = (_dt.date.fromisoformat(str(date)[:10]) + _dt.timedelta(days=1)).isoformat(); g = _G[_G.gameday == d]
    al = {"LA": "LAR"}; return set(g.home_team) | set(g.away_team) | {al.get(t, t) for t in set(g.home_team) | set(g.away_team)}

def gen(arg):
    W, seed, n_cand = arg[:3]; meth = arg[3]; z = .15; f = f"{OUTD}/lab/genlab_{W}_{seed}_{n_cand}_{meth}_{ARM}.pkl"
    if os.path.exists(f): return f
    t0 = time.time(); lab = pickle.load(open(f"{LABD}/lab_{W}.pkl", "rb")); M = {i: lab["X"][i][meth] for i in lab["P"]}; P = {i: dict(lab["P"][i], proj=float(np.mean(M[i]))) for i in lab["P"]}; o = dict(max_te=1, no_qb_rb=True, no_dst_vs=True, min_uniq=3)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR", "D") and P[i]["salary"] and (P[i]["proj"] >= 3 or P[i]["pos"] == "DST")]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids])
    opp = np.array([P[i]["opp"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); proj = np.array([P[i]["proj"] for i in ids])
    p85 = np.percentile(X, 85, 0); sd = X.std(0); base = 0.6 * proj + 0.4 * p85
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, o.get("max_te", 2), 1]
    for g in set(game): R.append((game == g).astype(float)); rl.append(0); rh.append(8)
    for q in np.nonzero(pos == "QB")[0]:
        e = (np.arange(n) == q).astype(float)
        R.append((-1.0 if ARM == "qb1" else -2.0) * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if ARM != "bb0": R.append(-1.0 * e + ((team == opp[q]) & np.isin(pos, ["RB", "WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if o.get("no_qb_rb"): R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    if o.get("no_dst_vs"):
        for d in np.nonzero(pos == "DST")[0]:
            R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 8.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(8)
    A0 = csr_matrix(np.array(R)); rl, rh = np.array(rl, float), np.array(rh, float)
    MT = mnf_teams(lab["date"]); mrow = ((pos == "QB") & np.isin(team, list(MT))).astype(float)
    A0m = vstack([A0, csr_matrix(mrow[None, :])]); rlm = np.r_[rl, 1.0]; rhm = np.r_[rh, np.inf]
    rng = np.random.default_rng(seed); mu = 9 - int(o.get("min_uniq", 4)); ucap = max(1, round(0.35 * n_cand))
    prior, usage, ub = [], np.zeros(n), np.ones(n); out = []
    if os.path.exists(f + ".part"):   # resume from the checkpoint (new jitter stream from here on)
        pos = {i: k for k, i in enumerate(ids)}
        for c in pickle.load(open(f + ".part", "rb"))["cands"]:
            x = np.zeros(n); x[[pos[i] for i in c if i in pos]] = 1; prior.append(x); usage += x; out.append(c)
        ub[usage >= ucap] = 0; rng = np.random.default_rng(seed * 7919 + len(out)); print(f"  resume wk{W} seed {seed} n {n_cand} at {len(out)}", flush=True)
    for k in range(len(out), n_cand):
        sc = base * (1 + z * rng.standard_normal(n) * sd / np.maximum(proj, 1))
        act = []
        while True:   # lazy min-uniq: add only the prior candidates the current solution overlaps too much
            useM = ARM == "mnf" and k % 3 == 0 and mrow.sum() > 0 and not getattr(gen, "_nomnf", False)
            B0, l0, h0 = (A0m, rlm, rhm) if useM else (A0, rl, rh)
            A = vstack([B0] + ([csr_matrix(np.array([prior[j] for j in act]))] if act else [])); lo = np.concatenate([l0, np.full(len(act), -np.inf)]); hi = np.concatenate([h0, np.full(len(act), mu)])
            r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub))
            if r.x is None and useM:
                A = vstack([A0] + ([csr_matrix(np.array([prior[j] for j in act]))] if act else [])); lo = np.concatenate([rl, np.full(len(act), -np.inf)]); hi = np.concatenate([rh, np.full(len(act), mu)])
                r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub))
            if r.x is None: break
            xx = (r.x > .5).astype(float); bad = [j for j, pv in enumerate(prior) if pv @ xx > mu and j not in act]
            if not bad: break
            act += bad
        if r.x is None: break
        x = (r.x > .5).astype(float); prior.append(x); usage += x; ub[usage >= ucap] = 0
        out.append(tuple(ids[j] for j in np.nonzero(x)[0]))
        if (k + 1) % 250 == 0: print(f"  wk{W} seed {seed} n {n_cand}: {k+1} at {time.time()-t0:.0f}s", flush=True); pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, partial=True), open(f + ".part", "wb"))
    pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, secs=time.time() - t0), open(f, "wb"))
    print(f"gen wk{W} seed {seed} n {n_cand}: {len(out)} cands in {time.time()-t0:.0f}s", flush=True); return f

WEEKS = (3, 4, 5, 6, 8, 10, 11, 12)
JOBS = [(W, s, 400) for W in WEEKS for s in (7, 11, 13, 17, 19)] + [(W, 7, 2000) for W in WEEKS] + [(W, s, 2000) for W in WEEKS for s in (11, 13)]
if __name__ == "__main__":
    import glob
    K = os.environ.get("KIND", ""); labs = sorted(int(os.path.basename(f)[4:-4]) for f in glob.glob(f"{LABD}/lab_*.pkl") if not K or K in pickle.load(open(f, "rb")).get("kind", ""))
    meths = sys.argv[1].split(",") if len(sys.argv) > 1 else ["avg"]; seeds = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [7, 11, 13]
    NC = int(sys.argv[3]) if len(sys.argv) > 3 else 400; jobs = [(W, s_, NC, m) for m in meths for s_ in seeds for W in labs]
    with Pool(4) as pool: list(pool.imap_unordered(gen, jobs))
