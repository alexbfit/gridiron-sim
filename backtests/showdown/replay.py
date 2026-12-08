"""Showdown replay lab: every legal lineup, the pre-lock sim, and the REAL contest field.

  python backtests/showdown/replay.py prep 2026-12-07      # enumerate, score, write cache/showdown/<tag>/lab.npz
  (then rules.py runs selection rules on the saved arrays)

Inputs per contest (pre-lock only):
  2026-12-07  packed/showdown/2026-12-07/inputs.json + X.npy  (full pipeline run 23:53Z, lock 01:20Z)
  2026-12-03  cache/showdown/2026-12-03/pool.json + X.npy + sal.csv  (Kalshi + copula build, before kickoff)
The real field (standings) is used only to grade, and, labelled "oracle", to bound what perfect field knowledge is worth.
"""
import os, sys, csv, json, re, gzip, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np

CAP = 50000
CONTESTS = {
    "2026-12-03": dict(field="showdown/2026-12-03_KC-LAR_standings_198416490.csv.gz", max_entries=150, fee=10),
    "2026-12-07": dict(field="showdown/2026-12-07_DAL-SEA_standings_198502097.csv.gz", max_entries=150, fee=20),
}


def load_inputs(tag):
    d = paths.cache(f"showdown/{tag}")
    if tag == "2026-12-03":
        pj = json.load(open(f"{d}/pool.json")); X = np.load(f"{d}/X.npy")[:10000]
        rows = list(csv.DictReader(open(f"{d}/sal.csv", encoding="utf-8-sig")))
        csal = {r["Name"]: int(r["Salary"]) for r in rows if r["Roster Position"] == "CPT"}
        names = pj["names"]; P = pj["P"]
        pl = [dict(name=n, pos=P[n]["pos"], team=P[n]["team"], sal=int(P[n]["sal"]), csal=csal[n], proj=float(P[n]["proj"])) for n in names]
    else:
        js = json.load(open(f"{d}/inputs.json")); X = np.load(f"{d}/X.npy")
        names = js["names"]; P = js["players"]
        pl = [dict(name=n, pos=P[n]["pos"], team=P[n]["team"], sal=int(P[n]["sal"]), csal=int(P[n]["csal"]), proj=float(P[n]["proj"])) for n in names]
    assert X.shape[1] == len(pl), (X.shape, len(pl))
    return pl, X.astype(np.float32)


def parse(lu):
    parts = re.split(r'\s*\b(CPT|FLEX)\s+', ' ' + lu)[1:]
    cpt = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] == 'CPT']
    fl = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] == 'FLEX']
    return (cpt[0] if cpt else None, tuple(sorted(fl)))


def load_field(tag):
    rows = list(csv.reader(paths.opentext(paths.field(CONTESTS[tag]["field"]))))[1:]
    ents = [(float(r[4]), parse(r[5]), r[2]) for r in rows if r[0] and r[5]]
    flex_pts, cpt_pts, own = {}, {}, {}
    for r in rows:
        if len(r) > 10 and r[7]:
            nm, slot = r[7].strip(), r[8]
            own[(nm, slot)] = float(r[9].rstrip('%')) / 100
            (flex_pts if slot == "FLEX" else cpt_pts)[nm] = float(r[10] or 0)
    # FPTS on CPT rows: some exports show base points, some 1.5x. Pick the reading that reproduces the winner's score.
    win_pts, (wc, wf), _ = max(ents, key=lambda e: e[0])
    base = dict(cpt_pts); base.update(flex_pts)
    def tot(pts, cdiv): return 1.5 * (pts.get(wc, 0) if wc in flex_pts else cpt_pts.get(wc, 0) / cdiv) + sum(pts.get(x, 0) for x in wf)
    cdiv = 1.0 if abs(tot(base, 1.0) - win_pts) < abs(tot(base, 1.5) - win_pts) else 1.5
    pts = {n: v / cdiv for n, v in cpt_pts.items()}; pts.update(flex_pts)
    return ents, pts, own


def enumerate_lineups(pl, min_sal=0):
    n = len(pl); team = np.array([p["team"] for p in pl]); sal = np.array([p["sal"] for p in pl]); csal = np.array([p["csal"] for p in pl])
    t0 = team[0]; combos = np.array(list(itertools.combinations(range(n), 5)), dtype=np.int16)
    fs = sal[combos].sum(1); fa = (team[combos] == t0).sum(1)
    out = []
    for c in range(n):
        tot = fs + csal[c]; nt = fa + (team[c] == t0)
        ok = ~(combos == c).any(1) & (tot <= CAP) & (tot >= min_sal) & (nt >= 1) & (nt <= 5)
        k = np.nonzero(ok)[0]
        out.append(np.column_stack([np.full(len(k), c, np.int16), combos[k]]))
    L = np.concatenate(out).astype(np.int16)
    return L, csal[L[:, 0]] + sal[L[:, 1:]].sum(1)


def lscores(X, L):
    return 1.5 * X[:, L[:, 0]] + X[:, L[:, 1]] + X[:, L[:, 2]] + X[:, L[:, 3]] + X[:, L[:, 4]] + X[:, L[:, 5]]


def prep(tag, sims=10000, temp=4.0, seed=7, chunk=4000, min_sal=42000):
    pl, X = load_inputs(tag); X = X[:sims]; S = X.shape[0]
    names = [p["name"] for p in pl]; idx = {n: i for i, n in enumerate(names)}
    ents, pts, own = load_field(tag)
    L, sal = enumerate_lineups(pl, min_sal)
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([pts.get(n, 0.0) for n in names], np.float32)
    mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
    actual = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    fpts = np.sort(np.array([e[0] for e in ents]))
    # real field as lineups of our players (oracle field); entries with an unknown player are kept for grading only
    key = {}
    for j, row in enumerate(L):
        key[(int(row[0]), tuple(sorted(int(x) for x in row[1:])))] = j
    fcnt = collections.Counter()
    miss = 0
    for p_, (c, fl), _ in ents:
        if c in idx and all(x in idx for x in fl):
            k = key.get((idx[c], tuple(sorted(idx[x] for x in fl))))
            if k is not None: fcnt[k] += 1; continue
        miss += 1
    real_copies = np.zeros(len(L), np.float32)
    for k, v in fcnt.items(): real_copies[k] = v
    # model field (pre-lock): softmax on mean with an unspent-salary penalty, as jobs/showdown.py
    rng = np.random.default_rng(seed)
    logit = (mean - mean.max()) / temp - (CAP - sal) / 1000 * 0.25
    pf = np.exp(logit - logit.max()); pf /= pf.sum()
    N = len(ents)
    model_copies = (pf * N).astype(np.float32)
    def field_stats(cnt):
        ks = np.nonzero(cnt)[0]; w = cnt[ks]
        FS = lscores(X, L[ks])                         # S x distinct
        fmax = FS.max(1); ntop = (FS * 1 == fmax[:, None]) @ w
        order = np.argsort(-FS, axis=1)
        cw = np.cumsum(w[order], axis=1)
        def q(frac):
            pos = (cw >= frac * w.sum()).argmax(1)
            return FS[np.arange(S), order[np.arange(S), pos]]
        return fmax, ntop, q(0.001), q(0.01)
    samp = np.bincount(rng.choice(len(L), size=N, p=pf), minlength=len(L)).astype(np.float32)
    F = {"model": field_stats(samp), "oracle": field_stats(real_copies)}
    st = {k: np.zeros(len(L), np.float32) for k in ("sd", "p90", "p99", "p999")}
    for k in ("model", "oracle"):
        for m in ("win", "t01", "t1"): st[f"{m}_{k}"] = np.zeros(len(L), np.float32)
    for a in range(0, len(L), chunk):
        T = lscores(X, L[a:a + chunk])
        st["sd"][a:a + chunk] = T.std(0)
        ks = [int(S * 0.9), int(S * 0.99), int(S * 0.999)]
        Tp = np.partition(T, ks, axis=0)
        st["p90"][a:a + chunk], st["p99"][a:a + chunk], st["p999"][a:a + chunk] = Tp[ks[0]], Tp[ks[1]], Tp[ks[2]]
        for k, (fmax, ntop, q01, q1) in F.items():
            st[f"win_{k}"][a:a + chunk] = ((T > fmax[:, None]) + (T == fmax[:, None]) / (ntop[:, None] + 1)).mean(0)
            st[f"t01_{k}"][a:a + chunk] = (T >= q01[:, None]).mean(0)
            st[f"t1_{k}"][a:a + chunk] = (T >= q1[:, None]).mean(0)
        print(f"  {a + chunk:,}/{len(L):,}", end="\r")
    rank = 1 + len(fpts) - np.searchsorted(fpts, actual + 0.005, side="right")   # entries strictly above + 1; 1 = ties or beats the winner
    out = paths.cache(f"showdown/{tag}")
    np.savez_compressed(f"{out}/lab.npz", L=L, sal=sal, mean=mean, actual=actual, rank=rank, real_copies=real_copies,
                        model_copies=model_copies, **st)
    json.dump(dict(names=names, players=pl, n_field=N, unmatched_field=miss, top=float(fpts[-1]),
                   q999=float(np.quantile(fpts, 0.999)), q99=float(np.quantile(fpts, 0.99)),
                   own={f"{a}|{b}": v for (a, b), v in own.items()}), open(f"{out}/lab.json", "w"), indent=1)
    print(f"\n{tag}: {len(L):,} legal lineups, field {N:,} ({miss:,} entries use a player outside our pool), winner {fpts[-1]:.2f}")
    print(f"  legal lineups that tie/beat the winner: {(rank == 1).sum()}  top-0.1%: {(actual >= np.quantile(fpts, .999)).sum()}")


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep(sys.argv[2])
