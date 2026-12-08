"""T3-59 (Q128): lineup-level calibration. For every kept-150 lineup (weeks 3-6, 8-12, seeds 7/11/13, seed-7 matrix): the
actual score's PIT in its own sim distribution; share above p90 / p99 / p99.9 vs nominal, and by stack type (QB + 2 / 3+ own
pass-catchers, bring-back count). Plus the synthetic 2024-25 variance-aware sets (T3-37/41 c35 kept 150 from saved pools)."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def rep(nm, pit):
    pit = np.array(pit); print(f"{nm:28} n {len(pit):6} mean PIT {pit.mean():.3f} | >p50 {(pit > .5).mean():.3f} >p90 {(pit > .9).mean():.3f} (.100) >p99 {(pit > .99).mean():.4f} (.010) >p99.9 {(pit > .999).mean():.4f} (.001) | <p10 {(pit < .1).mean():.3f}", flush=True)
by = collections.defaultdict(list); allp = []; tops = []
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); kept = select(L, k3, 150)
        for r, j in enumerate(kept):
            p = float((T[:, j] < A[j]).mean()); allp.append(p)
            q = next(i for i in L[j] if P[i]["pos"] == "QB"); st = sum(P[i]["team"] == P[q]["team"] and P[i]["pos"] in ("WR", "TE") for i in L[j]); bb = sum(P[i]["team"] == P[q]["opp"] and P[i]["pos"] != "DST" for i in L[j])
            by[f"stack {min(st, 3)}"].append(p); by[f"bring-back {min(bb, 2)}"].append(p)
            if r < 20: tops.append(p)
rep("2026 kept 150 all", allp); rep("2026 kept top-20 by k3", tops)
for k in sorted(by): rep(f"2026 {k}", by[k])
for yr in (2024, 2025):
    data = pickle.load(open(f"{C}/synthv_{yr}.pkl", "rb")); po = pickle.load(open(f"{C}/t337synthv_pools_{yr}.pkl", "rb")); pp = []
    for (wk, s), v in po.items():
        P, M = data[wk]["P"], data[wk]["M"]; L = v["L"]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for j in select(L, k3, 150): pp.append(float((T[:, j] < A[j]).mean()))
    rep(f"synthv {yr} kept 150", pp)
