"""Tail-dependence test (2026-12-04): does a sim whose players boom together more often rank the same candidates better?

Every player keeps his own distribution (the 2,000 stored draws). Only how players move together changes:
  base    the stored sim as it is (what the Sunday build ranks on)
  tg<nu>  t-copula inside each game, nu degrees of freedom (lower = more joint booms and busts in a game)
  ts<nu>  t-copula across the whole slate
  sf<p>   a slate-wide shock: every player shares a common factor with correlation p/100 (the "everything goes off" week)
Same 400 candidates per week and seed; each arm re-ranks them, keeps 50 under the 35% exposure cap, and is graded on
real points against the real Play-Action field. Also checks each model against what happened: how often real entries
beat their own simulated p90 / p99 / p99.9, and how often two players from one game both beat their p90.
-> cache/weekly/tcopula.json     Usage: tcopula.py [week ...]
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, collections, itertools, time
import numpy as np
from scipy.stats import norm, t as tdist
from lib import *
import testbed

CAP = 18; REPS = 10
REAL_RATE = 0.083      # share of these players who really beat their simulated p90 (measured in the first run; ideal 0.10)
ARMS = {"base": None, "tg3": ("game", 3, 0.0), "tg5": ("game", 5, 0.0), "tg10": ("game", 10, 0.0), "ts5": ("slate", 5, 0.0),
        "sf10": ("none", 0, 0.10), "tg5sf10": ("game", 5, 0.10)}
KEYS = ("k3", "t99")


def select(cands, key, n=50, cap=CAP):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]):
                kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1


def redraw(Z, Xs, gidx, kind, nu, rho, rng, reps=REPS):
    """New joint draws with the same marginals. Z: normal scores of the stored draws (S x P); Xs: each player's draws sorted."""
    S, Pn = Z.shape; out = []
    for _ in range(reps):
        Zr = Z if not rho else np.sqrt(1 - rho) * Z + np.sqrt(rho) * rng.standard_normal((S, 1))
        if kind == "none": U = norm.cdf(Zr)
        else:
            Wm = np.sqrt(nu / rng.chisquare(nu, (S, 1 if kind == "slate" else gidx.max() + 1)))
            U = tdist.cdf(Zr * (Wm if kind == "slate" else Wm[:, gidx]), nu)
        out.append(np.take_along_axis(Xs, np.minimum((U * S).astype(np.int32), S - 1), 0))
    return np.concatenate(out, 0).astype(np.float32)


def top_mean(T, frac=0.01):
    k = max(1, int(T.shape[1] * frac)); return np.partition(T, -k, axis=1)[:, -k:].mean(1)


weeks = [int(x) for x in sys.argv[1:]] or testbed.WEEKS
res = dict(rows=[], cal=[], pairs=[], shape=[]); t0 = time.time()
for W in weeks:
    base, pools, P, M, S, draws = load_week(W); has_field = W in BARS
    if has_field: apply_real_points(W, P); fpts = pickle.load(open(f'{OUT}/field_{W}.pkl', 'rb')); N = len(fpts); b = BARS[W]
    ids = sorted(M); col = {i: k for k, i in enumerate(ids)}
    X = np.stack([np.asarray(M[i], dtype=np.float64) for i in ids], 1)
    rng = np.random.default_rng(1000 + W)
    order = np.argsort(X + rng.uniform(0, 1e-7, X.shape), axis=0); ranks = np.empty_like(order); np.put_along_axis(ranks, order, np.arange(S)[:, None], 0)
    Z = norm.ppf((ranks + 0.5) / S); Xs = np.sort(X, axis=0)
    games = sorted({P[i]['game'] for i in ids}, key=str); gidx = np.array([games.index(P[i]['game']) for i in ids])
    D = {"base": X.astype(np.float32)}
    for arm, spec in ARMS.items():
        if spec: D[arm] = redraw(Z, Xs, gidx, *spec, rng)
    assert np.allclose(redraw(Z, Xs, gidx, "none", 0, 0.0, rng, reps=1), X, atol=1e-4)       # the pipeline changes nothing when asked for nothing

    def weights(lineups):
        A = np.zeros((len(lineups), len(ids)), dtype=np.float32); const = np.zeros(len(lineups), dtype=np.float32)
        for k, c in enumerate(lineups):
            for i in c:
                if i in col: A[k, col[i]] = 1
                else: const[k] += P[i]['proj']
        return A, const
    act = lambda c: sum(P[i]['act'] or 0 for i in c)
    same_game = lambda c: max(collections.Counter(P[i]['game'] for i in c).values())

    for seed, pl in sorted(pools.items()):
        cands = pl['cands']; A, const = weights(cands); pts_all = np.array([act(c) for c in cands]); sg = np.array([same_game(c) for c in cands])
        live = None
        for arm in ARMS:
            T = A @ D[arm].T + const[:, None]; mean, sd = T.mean(1), T.std(1)
            K = dict(k3=mean + 3 * sd, t99=top_mean(T))
            for key in KEYS:
                kept = select(cands, K[key])
                if arm == "base" and key == "k3": live = kept
                for sub, idx in (("all50", range(50)), ("every_other", range(0, 40, 2))):
                    sel = [kept[i] for i in idx if i < len(kept)]; p = pts_all[sel]
                    r = dict(week=W, seed=seed, arm=arm, key=key, sub=sub, avg=float(p.mean()), best=float(p.max()), same_game=float(sg[sel].mean()),
                             overlap=len(set(sel) & set([live[i] for i in idx if i < len(live)])), sd=float(sd[sel].mean()))
                    if has_field: r.update(gap3=float(p.max() - b['third']), n_top1=int((p >= b['top1']).sum()), n_top01=int((p >= b['top01']).sum()), n_top10=int((p >= b['top10']).sum()))
                    res['rows'].append(r)
            if seed == testbed.LIVE_SEED:   # which shapes each model lifts: rank correlation of the key with players from one game
                for key in KEYS: res['shape'].append(dict(week=W, arm=arm, key=key, corr_same_game=float(np.corrcoef(np.argsort(np.argsort(K[key])), sg)[0, 1]),
                                                           k3_by_sg={int(g): float(K['k3'][sg == g].mean()) for g in sorted(set(sg))}))

    # each model against what happened: two players from one game both beating their own p90
    p90 = np.percentile(X, 90, axis=0); padj = np.percentile(X, 100 - 100 * REAL_RATE, axis=0); real = np.array([P[i]['act'] if P[i]['act'] is not None else np.nan for i in ids])
    good = [k for k, i in enumerate(ids) if P[i]['proj'] >= 8 and P[i]['pos'] in ('QB', 'RB', 'WR', 'TE') and not np.isnan(real[k]) and (P[i]['act'] or 0) > 0]
    kinds = collections.defaultdict(list)
    for a, c in itertools.combinations(good, 2):
        pa, pc = P[ids[a]], P[ids[c]]
        if pa['game'] != pc['game']: kinds['different games'].append((a, c)); continue
        if pa['team'] == pc['team']:
            if 'QB' in (pa['pos'], pc['pos']) and {pa['pos'], pc['pos']} & {'WR', 'TE'}: kinds['QB + own pass catcher'].append((a, c))
            else: kinds['same team, other'].append((a, c))
        else: kinds['opponents, same game'].append((a, c))
    for kind, prs in kinds.items():
        if kind == 'different games': prs = [prs[k] for k in np.random.default_rng(W).choice(len(prs), min(len(prs), 3000), replace=False)]
        a = np.array([x for x, _ in prs]); c = np.array([y for _, y in prs])
        row = dict(week=W, kind=kind, n=len(prs), both=int(((real[a] > p90[a]) & (real[c] > p90[c])).sum()), one=int((real[a] > p90[a]).sum() + (real[c] > p90[c]).sum()))
        for arm in ARMS: row[arm] = float(((D[arm][:, a] > p90[a]) & (D[arm][:, c] > p90[c])).mean(0).sum())
        for arm in ARMS: row[arm + '_adj'] = float(((D[arm][:, a] > padj[a]) & (D[arm][:, c] > padj[c])).mean(0).sum())   # at the rate players really beat p90
        res['pairs'].append(row)

    # real entries against their own simulated distribution
    if has_field:
        fl = field_lineups(W, P, n=4000, seed=7); FA, fconst = weights([x[0] for x in fl]); fp = np.array([x[1] for x in fl], dtype=np.float32)
        for arm in ARMS:
            q = np.concatenate([((FA[k:k + 500] @ D[arm].T + fconst[k:k + 500, None]) < fp[k:k + 500, None]).mean(1) for k in range(0, len(fl), 500)])
            res['cal'].append(dict(week=W, arm=arm, n=len(fl), p90=float((q >= .90).mean()), p99=float((q >= .99).mean()), p999=float((q >= .999).mean()), p10=float((q <= .10).mean()), p01=float((q <= .01).mean())))
    print(f"wk{W} done {time.time() - t0:.0f}s  players with draws {len(ids)} games {len(games)} seeds {sorted(pools)}", flush=True)
    json.dump(res, open(f'{OUT}/tcopula.json', 'w'))

# ---------------------------------------------------------------- report
R = res['rows']
def wk(arm, key, sub, f):
    d = collections.defaultdict(list)
    for r in R:
        if r['arm'] == arm and r['key'] == key and r['sub'] == sub and f in r: d[r['week']].append(r[f])
    return {w: float(np.mean(v)) for w, v in d.items()}
def delta(arm, key, sub, f):
    a, b0 = wk(arm, key, sub, f), wk("base", "k3", sub, f); w = sorted(set(a) & set(b0))
    if not w: return "      n/a      ", 0, 0
    dd = np.array([a[x] - b0[x] for x in w]); return f"{dd.mean():+6.2f} ± {dd.std(ddof=1) / len(dd) ** .5:4.2f}", int((dd > 1e-9).sum()), len(dd)
for sub in ("all50", "every_other"):
    print(f"\n== {sub}: difference vs the live ranking (stored sim, k3). ± = standard error across weeks, seeds averaged inside a week")
    print(f"{'model':9} {'key':4} {'avg pts (10 wks)':>18} {'best lineup':>16} {'best vs 3rd':>16} {'wks better':>10} {'top-1%/wk':>15} {'top-0.1% total':>14} {'same 50 as live':>15} {'max from one game':>17}")
    for arm in ARMS:
        for key in KEYS:
            if arm == "base" and key == "k3":
                t1 = wk(arm, key, sub, 'n_top1'); print(f"{'base':9} {'k3':4} {np.mean(list(wk(arm, key, sub, 'avg').values())):18.1f} {np.mean(list(wk(arm, key, sub, 'best').values())):16.1f} {np.mean(list(wk(arm, key, sub, 'gap3').values())):16.1f} {'':>10} {np.mean(list(t1.values())):15.2f} {sum(r['n_top01'] for r in R if r['arm'] == arm and r['key'] == key and r['sub'] == sub and 'n_top01' in r):>14} {'':>15} {np.mean(list(wk(arm, key, sub, 'same_game').values())):17.2f}"); continue
            g, nb, nw = delta(arm, key, sub, 'gap3')
            print(f"{arm:9} {key:4} {delta(arm, key, sub, 'avg')[0]:>18} {delta(arm, key, sub, 'best')[0]:>16} {g:>16} {f'{nb}/{nw}':>10} {delta(arm, key, sub, 'n_top1')[0]:>15} {sum(r['n_top01'] for r in R if r['arm'] == arm and r['key'] == key and r['sub'] == sub and 'n_top01' in r):>14} {np.mean(list(wk(arm, key, sub, 'overlap').values())):15.1f} {np.mean(list(wk(arm, key, sub, 'same_game').values())):17.2f}")
print("\n== real entries vs their own simulated distribution (share of 4,000 real entries per week beating the mark; ideal 10% / 1% / 0.1%)")
for arm in ARMS:
    c = [x for x in res['cal'] if x['arm'] == arm]; nx = [x for x in c if x['week'] != 10]
    print(f"{arm:9} above p90 {np.mean([x['p90'] for x in c]):6.1%}  p99 {np.mean([x['p99'] for x in c]):6.2%}  p99.9 {np.mean([x['p999'] for x in c]):6.2%} | below p10 {np.mean([x['p10'] for x in c]):6.1%}  p1 {np.mean([x['p01'] for x in c]):6.2%} | without week 10: p90 {np.mean([x['p90'] for x in nx]):6.1%} p99 {np.mean([x['p99'] for x in nx]):6.2%} p99.9 {np.mean([x['p999'] for x in nx]):6.2%}")
print("\n== two players both beating their own p90: what happened vs what each model expects (all weeks summed)")
for kind in ('QB + own pass catcher', 'same team, other', 'opponents, same game', 'different games'):
    pr = [x for x in res['pairs'] if x['kind'] == kind]; n = sum(x['n'] for x in pr); both = sum(x['both'] for x in pr); one = sum(x['one'] for x in pr)
    print(f"{kind:24} pairs {n:>6}  single rate {one / (2 * n):5.1%}  both happened {both:>4}  expected: " + "  ".join(f"{arm} {sum(x[arm] for x in pr):6.1f}" for arm in ARMS))
    print(f"{'':24} {'at the real single rate':>38}  expected: " + "  ".join(f"{arm} {sum(x[arm + '_adj'] for x in pr):6.1f}" for arm in ARMS))
print("\n== does the key favour lineups with more players from one game? rank correlation, seed 7, mean over weeks")
for arm in ARMS:
    print(f"{arm:9} " + "  ".join(f"{key} {np.mean([x['corr_same_game'] for x in res['shape'] if x['arm'] == arm and x['key'] == key]):+.3f}" for key in KEYS))
