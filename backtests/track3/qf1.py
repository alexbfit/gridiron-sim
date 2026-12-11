"""QF1 (12/11, Questionable/Doubtful fix): grade the new play chances on 2026 main wk 3-13, as-of 10k re-sims, seeds 7/11/13.
Every arm goes through the live pipeline in the same way: re-sim draws x (stored live mean / same-seed base re-sim mean) per player
(keeps each arm's own mean shifts: a Doubtful player sitting, his teammates' gain), then propped players -> props only (live
--ext-sim 1.0; "pfix" = props x the play chance the arm's sim used, i.e. props stay "if he plays"), then build_lineups.apply_corr.
Arms: base (live10k_asof = today's live sim), base_pfix, qnew (new chances, incl. the cleared rule), qnew_pfix (= the PR),
qrole_pfix (+93% role if he plays), oldq (seed 7: same-code reproduction of base).
Metrics: (1) tagged-player calibration (Brier on 'scored < 0.5', mean error), (2) separation of the real Milly top-0.1% lineups
(30K sample: share of draws clearing the field's 99.9th pct, hit vs non-hit ratio and AUC), (3) re-rank the stored live candidate
pool (seed 7) by k3 per arm -> kept 50 / t3x4+8 entered 20, graded on the real Milly (top-1% / top-0.1% counts, field pct).
Re-draw control: the same arm across seeds.
The re-sim matrices (arms qnew/qrole/oldq) and the qfix-resim workflow are at commit e4f5c5fb50f30aa6b023ff5f7bc53b8706181045 on branch claude/project-thread-xe83xi
(removed from the PR). Lab inputs: fields (branch ...f0tkmk), ssload.py (...hnk60b), pool pickles (claude/boom-board-1796922085),
live10k_asof seeds (...dc3taf). PASS2=1 runs the *_pr arms through the PR's build_lineups.apply_ext."""
import os, sys, gzip, json, csv, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.stats import mannwhitneyu
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
def tot(cands, M):
    return np.stack([sum(np.asarray(M[i], float) for i in c) for c in cands], 1)

def select(cands, score, N, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import build_lineups as bl  # noqa
C = B + "/cache/weekly"; RS = os.environ.get("RS", B + "/packed/resim"); OUT = os.environ.get("OUT", "/home/user/lab/qf1.pkl")
SEEDS = (("s7", ""), ("s11", "_s11"), ("s13", "_s13"))
TAGS = {}
for r in json.load(open("/home/user/lab/tags26.json")):
    TAGS[(int(r["week"]), str(r["site_player_id"]))] = r
OLD_A = {"OUT": 0.0, "IR": 0.0, "O": 0.0, "D": 0.5, "Q": 0.9}
OLD_P = {"Full Participation in Practice": 1.0, "Limited Participation in Practice": 0.85, "Did Not Participate In Practice": 0.55}
NEW_A = {"OUT": 0.0, "IR": 0.0, "O": 0.0, "D": 0.02, "Q": 0.70}
NEW_P = (("full", 0.91), ("limited", 0.68), ("did not", 0.53))
SEV = {"OUT": 3, "IR": 3, "O": 3, "D": 2, "Q": 1}; IMAP = {"Out": "OUT", "Doubtful": "D", "Questionable": "Q"}

def eff(site, rep):
    a = (site or "").upper(); b = IMAP.get(rep or "", "")
    if a == "IR" and b == "Q": return "Q"
    return a if SEV.get(a, 0) >= SEV.get(b, 0) else b

def p_old(t):
    st = eff(t["status"], t["injury_report"]); p = OLD_A.get(st, 1.0)
    if st == "Q" and t["practice_status"] in OLD_P: p = OLD_P[t["practice_status"]]
    return p

def p_new(t):
    st = eff(t["status"], t["injury_report"]); pr = (t["practice_status"] or "").strip().lower()
    if st == "Q" and (t["status"] or "").upper() == "Q" and not t["injury_report"] and (pr.startswith("full") or pr.startswith("limited")):
        return 1.0                                           # cleared: past weeks, the final report is out
    p = NEW_A.get(st, 1.0)
    if st == "Q" and pr: p = next((v for k, v in NEW_P if pr.startswith(k)), p)
    return p

def rz(arm, W):
    f = f"{RS}/{arm}/sim_DK-2026-{W:02d}-main.json.gz"
    if not os.path.exists(f): return None
    z = json.loads(gzip.decompress(open(f, "rb").read())); return {str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])}

ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r

def sep(M, R, ids, rp, top01):
    ok = np.array([all(ids[int(u)] in M for u in row) for row in R]); Ra, ra = R[ok], rp[ok]
    keys = sorted({ids[int(u)] for u in Ra.ravel()}); col = {k: j for j, k in enumerate(keys)}
    X = np.stack([M[k] for k in keys]); J = np.vectorize(lambda u: col[ids[int(u)]])(Ra)
    S = X[J[:, 0]].copy()
    for c in range(1, 9): S += X[J[:, c]]
    bar = np.quantile(S, .999, axis=0); p = (S >= bar[None, :]).mean(1); hit = ra >= top01
    return dict(sep=p[hit].mean() / max(p[~hit].mean(), 1e-9), auc=mannwhitneyu(p[hit], p[~hit]).statistic / (hit.sum() * (~hit).sum()))

def week(arg):
    date, r = arg; W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P = {str(k): v for k, v in b["players"].items()}
    Mlive = {str(k): np.asarray(v, np.float32) for k, v in b["matrix"].items()}
    cands = [tuple(str(i) for i in c) for c in b["cands"] if len(c) == 9]
    sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    z = ssload.field(r); pl = z["pl"]; dk = {}
    for p in sp: dk.setdefault((p["name"], p["team"]), p)
    ids = [str(dk[(p["name"], p["team"])]["dk_id"]) if (p["name"], p["team"]) in dk else None for p in pl]
    ra = {}
    for p, i in zip(pl, ids):
        if i and p.get("actual") is not None and p["actual"] == p["actual"]: ra[i] = float(p["actual"])
    pts = np.asarray(z["pts"]); N = len(pts); asc = np.sort(pts); t01 = np.sort(pts)[::-1][max(0, int(N * .001) - 1)]; t1 = np.sort(pts)[::-1][max(0, int(N * .01) - 1)]
    s = np.random.default_rng(W).choice(N, min(N, 30000), replace=False); R, rp = z["P"][s], pts[s]
    tg = {i: TAGS[(W, i)] for i in P if (W, i) in TAGS}
    po = {i: p_old(t) for i, t in tg.items()}; pn = {i: p_new(t) for i, t in tg.items()}
    tagged = [i for i in tg if (po[i] < 1 or pn[i] < 1) and 0 < po[i] + pn[i]]
    prm = {i: float(v["props"]) for i, v in P.items() if v.get("props") not in (None, "", 0) and v.get("props") == v.get("props")}
    rows = [dict(site_player_id=i, game_id=p["game"], team=p["team"], position=p["pos"], salary=p["salary"], mean=p.get("proj") or 0, status=p.get("status") or "") for i, p in P.items()]
    out = []
    for sd, suf in SEEDS:
        Xb = rz(f"live10k_asof{suf}", W)
        if Xb is None: continue
        fac = {i: (float(Mlive[i].mean()) / float(x.mean())) if i in Mlive and x.mean() > 0.05 else 1.0 for i, x in Xb.items()}
        src = {"base": ("live10k_asof" + suf, po, False), "base_pfix": ("live10k_asof" + suf, po, True),
               "qnew": ("qnew" + suf, pn, False), "qnew_pfix": ("qnew" + suf, pn, True), "qrole_pfix": ("qrole" + suf, pn, True)}
        if sd == "s7": src["oldq"] = ("oldq", po, False)
        if os.environ.get("PASS2"):
            src = {"qnew_pr": ("qnew" + suf, pn, "pr"), "qrole_pr": ("qrole" + suf, pn, "pr"), "base_pr": ("live10k_asof" + suf, po, "pr")}
        for arm, (d, pp, pfix) in src.items():
            X = Xb if d.startswith("live10k") else rz(d, W)
            if X is None: continue
            X = {i: (x * np.float32(fac.get(i, 1.0))).astype(np.float64) for i, x in X.items() if i in P}
            if pfix == "pr":                                  # the PR's builder code: components.play + book lift + if-he-plays rescale
                rr = [dict(site_player_id=i, mean=float(X[i].mean()), components=({"play": pp[i]} if pp.get(i, 1.0) < 1 else {})) for i in prm if i in X]
                bl.apply_ext(rr, X, {i: {"mean": prm[i]} for i in prm}, 1.0)
            else:
              for i in prm:
                if i in X and X[i].mean() > 0.3:
                    X[i] = X[i] * ((prm[i] * (pp.get(i, 1.0) if pfix else 1.0)) / X[i].mean())
            bl.apply_corr([q for q in rows if q["site_player_id"] in X], X, bl.CORR_DELTA)
            row = dict(W=W, seed=sd, arm=arm)
            # (1) tagged players: calibration vs real actuals
            tk = [i for i in tagged if i in X and i in ra]
            if tk:
                row["n_tag"] = len(tk); row["brier0"] = float(np.mean([((X[i] < .5).mean() - (ra[i] < .5)) ** 2 for i in tk]))
                row["merr"] = float(np.mean([X[i].mean() - ra[i] for i in tk])); row["mae"] = float(np.mean([abs(X[i].mean() - ra[i]) for i in tk]))
            row.update(sep(X, R, ids, rp, t01))
            # (3) re-rank the stored live candidate pool
            L = [c for c in cands if all(i in X for i in c)]
            T = tot(L, X); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50)
            av = np.array([sum(ra.get(i, P[i].get("act") or 0) for i in c) for c in L])
            e50 = av[np.asarray(kk)]; ent = np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])]; e20 = av[ent]
            row.update(k50_01=int((e50 >= t01).sum()), k50_1=int((e50 >= t1).sum()), e20_01=int((e20 >= t01).sum()), e20_1=int((e20 >= t1).sum()),
                       e20_pct=float(np.mean(np.searchsorted(asc, e20) / N)), k50_pct=float(np.mean(np.searchsorted(asc, e50) / N)),
                       tag_in20=float(np.mean([sum(i in tagged and pn.get(i, 1) < 0.6 for i in L[j]) for j in ent])),
                       d_in50=int(sum(any(pn.get(i, 1) <= 0.02 for i in L[j]) for j in kk)))
            out.append(row); print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    return out

if __name__ == "__main__":
    jobs = [(d, r) for d, r in sorted(big.items()) if 3 <= (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1 <= 13]
    WD = os.environ.get("WD", "/home/user/lab/qf1w"); os.makedirs(WD, exist_ok=True)
    def done(j): return os.path.exists(f"{WD}/{j[0]}.pkl")
    todo = [j for j in jobs if not done(j)]
    with Pool(int(os.environ.get("NP", 2)), maxtasksperchild=1) as pool:
        for j, r in zip(todo, pool.imap(week, todo, chunksize=1)): pickle.dump(r, open(f"{WD}/{j[0]}.pkl", "wb"))
    D = pd.DataFrame([x for j in jobs for x in pickle.load(open(f"{WD}/{j[0]}.pkl", "rb"))]); D.to_pickle(OUT)
