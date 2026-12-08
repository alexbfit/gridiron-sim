"""Run 150-entry selection rules on each Showdown replay lab and grade them on the real field.

  python backtests/showdown/select_lab.py 2026-12-03 2026-12-07
"""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rules as R, replay

CAP = 50000


def features(z):
    L, pos, team = z["L"], z["pos"], z["team"]
    ct = team[L[:, 0]]; same = team[L] == ct[:, None]
    f = dict(nct=same.sum(1), hasK=(pos[L] == "K").any(1), kct=((pos[L] == "K") & same).any(1),
             hasD=(pos[L] == "DST").any(1), dct=((pos[L] == "DST") & same).any(1), left=CAP - z["sal"],
             cpos=pos[L[:, 0]], ct=ct)
    return f


def sim_parts(z, tag, sims=10000, temp=4.0, seed=7):
    """Score matrix for the candidate set, model field max per sim, and each sim's best legal lineup (opt counts)."""
    pl, X = replay.load_inputs(tag); X = X[:sims]
    L = z["L"]; S = X.shape[0]
    mean = z["mean"]; sal = z["sal"]
    rng = np.random.default_rng(seed)
    logit = (mean - mean.max()) / temp - (CAP - sal) / 1000 * 0.25
    pf = np.exp(logit - logit.max()); pf /= pf.sum()
    samp = np.bincount(rng.choice(len(L), size=len(z["fpts"]), p=pf), minlength=len(L))
    ks = np.nonzero(samp)[0]
    FS = replay.lscores(X, L[ks]); fmax = FS.max(1); del FS
    best = np.full(S, -1e9, np.float32); arg = np.zeros(S, int)
    top5 = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 4000):
        T = replay.lscores(X, L[a:a + 4000])
        m = T.max(1); j = T.argmax(1)
        upd = m > best; best[upd] = m[upd]; arg[upd] = a + j[upd]
    opt = np.bincount(arg, minlength=len(L))
    # near-optimal: within 2% of the sim's best
    for a in range(0, len(L), 4000):
        T = replay.lscores(X, L[a:a + 4000])
        top5[a:a + 4000] = (T >= 0.97 * best[:, None]).sum(0)
    return X, fmax, opt, top5


def pick(order, z, f, n=150, min_uniq=2, cpt_cap=None, mask=None, copies=None, max_copies=None):
    L = z["L"]; picks, sets, cc = [], [], collections.Counter()
    cpt_cap = cpt_cap or n
    for j in order:
        if len(picks) >= n: break
        if mask is not None and not mask[j]: continue
        if max_copies is not None and copies[j] > max_copies: continue
        c = int(L[j, 0])
        if cc[c] >= cpt_cap: continue
        s = set(int(x) for x in L[j, 1:]) | {(-1, c)}
        if min_uniq and any(len(s - t) < min_uniq for t in sets): continue
        picks.append(int(j)); sets.append(s); cc[c] += 1
    return picks


def cover(T_events, cand, n=150, cpt=None, cpt_cap=None, weight=None):
    """Greedy: each pick adds the most not-yet-covered sims (T_events: sims x len(cand) bool)."""
    covered = np.zeros(T_events.shape[0], bool); picks = []; cc = collections.Counter(); cpt_cap = cpt_cap or n
    tie = (weight if weight is not None else T_events.mean(0)) * 1e-3
    alive = np.ones(len(cand), bool)
    for _ in range(n):
        gain = (T_events & ~covered[:, None]).sum(0) + tie
        gain[~alive] = -1
        k = int(np.argmax(gain))
        if gain[k] < 0: break
        picks.append(int(cand[k])); covered |= T_events[:, k]; alive[k] = False
        if cpt is not None:
            cc[cpt[k]] += 1
            if cc[cpt[k]] >= cpt_cap: alive &= cpt != cpt[k]
    return picks


def run(tag, n=150):
    z = R.load(tag); f = features(z); N = len(z["fpts"])
    X, fmax, opt, near = sim_parts(z, tag)
    k3 = z["mean"] + 3 * z["sd"]
    copies = z["model_copies"]
    orders = {
        "mean": np.argsort(-z["mean"]), "k3": np.argsort(-k3), "p99 (live ceiling)": np.lexsort((copies, -np.round(z["p99"], 1))),
        "win vs model field": np.argsort(-z["win_model"]), "top-1% rate": np.argsort(-z["t1_model"]),
        "win/(1+copies)": np.argsort(-(z["win_model"] / (1 + copies))),
        "sim-optimal count": np.lexsort((-z["mean"], -opt)), "near-optimal count (97%)": np.lexsort((-z["mean"], -near)),
        "ORACLE win vs real field": np.argsort(-z["win_oracle"]),
    }
    masks = {"any": None, "kicker": f["hasK"], "CPT-team K": f["kct"], "4+ CPT team": f["nct"] >= 4,
             "4+ CPT team & its K or DST": (f["nct"] >= 4) & (f["kct"] | f["dct"]), "$2K+ left": f["left"] >= 2000}
    res = []
    for on, o in orders.items():
        for mn, m in masks.items():
            for mu in (1, 2, 3):
                p = pick(o, z, f, n, min_uniq=mu, mask=m)
                g = R.grade(z, p); g.update(rule=on, mask=mn, min_uniq=mu); res.append(g)
    # cover rules on a candidate set
    cand = np.unique(np.concatenate([np.argsort(-z[k])[:6000] for k in ("mean", "win_model", "t1_model", "p99")] + [np.argsort(-opt)[:3000]]))
    T = replay.lscores(X, z["L"][cand])
    cp = z["L"][cand, 0]
    ev = {"cover: sims won vs model field": T > fmax[:, None],
          "cover: sims within 3% of sim-optimal": None}
    best = np.full(T.shape[0], -1e9, np.float32)
    for a in range(0, len(z["L"]), 4000):
        best = np.maximum(best, replay.lscores(X, z["L"][a:a + 4000]).max(1))
    ev["cover: sims within 3% of sim-optimal"] = T >= 0.97 * best[:, None]
    ev["cover: sims within 6% of sim-optimal"] = T >= 0.94 * best[:, None]
    for en, E in ev.items():
        for cap in (None, 25):
            p = cover(E, cand, n, cpt=cp, cpt_cap=cap)
            g = R.grade(z, p); g.update(rule=en, mask="any", min_uniq=0 if cap is None else cap); res.append(g)
    return res


if __name__ == "__main__":
    allres = {}
    for tag in sys.argv[1:]:
        allres[tag] = run(tag)
        out = R.paths.cache(f"showdown/{tag}")
        json.dump(allres[tag], open(f"{out}/select.json", "w"), indent=0)
        print(f"\n== {tag}")
        for g in sorted(allres[tag], key=lambda g: (g["best"], -g["top01"])):
            print(f"  best {g['best']:>6,}  wins {g['win']}  top10 {g['top10']}  top0.1% {g['top01']:>2}  top1% {g['top1']:>3}  avg {g['avg']:5.1f}  | {g['rule']} / {g['mask']} / uniq-or-cap {g['min_uniq']}")
