"""2026 main slates (weeks 3-12 with Play-Action fields): the live stored matrix (blend means) vs the play-by-play sim
(pre-game injury/depth info) mean-matched to the same blend means, 3 sim seeds. Re-rank the live builder's 400 candidates
(seeds 7/11/13) by k3 + 35% cap; grade with DK's own points against the real Play-Action bars."""
ARMN = __import__('os').environ.get('ARMN', 'pbpi')
import sys, os, pickle, numpy as np, warnings, json
warnings.filterwarnings('ignore')
sys.path.insert(0, '/home/user/gridiron-sim/backtests/harness'); sys.path.insert(0, '/root/pbpsim')
import lib, slate, picks
from multiprocessing import Pool
C = lib.OUT; OUT = '/root/arms/wk26'; os.makedirs(OUT, exist_ok=True)
BARS = {int(k): v for k, v in json.load(open(f'{C}/bars.json')).items()}
WEEKS = (3, 4, 5, 6, 8, 10, 11, 12)
def lab_of(W):
    b = pickle.load(open(f'{C}/pool_{W}_7.pkl', 'rb')); P = {}
    for i, p in b['players'].items():
        q = dict(p); q['game'] = '_'.join(sorted([slate.tm(p['team']), slate.tm(p['opp'])])); q['proj'] = float(np.mean(b['matrix'][i])) if i in b['matrix'] else p['proj']; P[i] = q
    date = min(g['gameday'] for g in b['games'].values())
    return {'date': date, 'P': P, 'cid': f'wk{W}'}, b
def sim(arg):
    W, seed = arg; fn = f'{OUT}/{ARMN}_{W}_{seed}.pkl'
    if os.path.exists(fn): return fn
    slate.USE_INFO = True; slate.NO_SNAP = True
    lab, b = lab_of(W); tgt = {i: p['proj'] for i, p in lab['P'].items()}
    # main slate games only (Sunday 1:00 / 4:05 / 4:25 on the slate date)
    X, dg = slate.run_slate(lab, tgt, N=10000, iters=4, pilot=1500, shocks=(0.06, 0, 0), seed=seed)
    Y, fb = {}, 0
    for i in b['matrix']:
        p = lab['P'][i]; x = X.get(i)
        if x is None or (p['pos'] != 'DST' and x.mean() < max(.5, .25 * tgt[i])):
            Y[i] = np.resize(np.asarray(b['matrix'][i], np.float32), 10000); fb += 1; continue
        x = np.asarray(x, float); Y[i] = (x + (tgt[i] - x.mean()) if p['pos'] == 'DST' else x * (tgt[i] / x.mean())).astype(np.float32)
    pickle.dump({'Y': Y, 'fb': fb, 'n': len(b['matrix'])}, open(fn, 'wb')); print(W, seed, 'fb', fb, 'of', len(b['matrix']), flush=True); return fn
def grade():
    out = {}
    for W in WEEKS:
        lab, b = lab_of(W); P = b['players']; lib.apply_real_points(W, P); bar = BARS[W]
        Ms = {('live', 0): b['matrix']}
        for s in (1, 2, 3):
            fn = f'{OUT}/{ARMN}_{W}_{s}.pkl'
            if os.path.exists(fn): Ms[(ARMN, s)] = pickle.load(open(fn, 'rb'))['Y']
        for bs in (7, 11, 13):
            f = f'{C}/pool_{W}_{bs}.pkl'
            if not os.path.exists(f): continue
            L = [tuple(c) for c in pickle.load(open(f, 'rb'))['cands'] if len(c) == 9 and all(i in b['matrix'] for i in c)]
            act = np.array([sum(P[i]['act'] or 0 for i in c) for c in L])
            for key, M in Ms.items():
                M2 = {i: np.resize(np.asarray(M[i], np.float32), 10000) for i in {j for c in L for j in c}}
                T = picks.tot(L, M2); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = picks.select(L, k3, N); sets = {N: act[kept]}
                    if N == 50: sets[20] = act[kept[0:40:2]]
                    for n_, x in sets.items(): out[(W, bs, n_) + key] = (float(x.max() - bar['first']), int((x >= bar['top01']).sum()), int((x >= bar['top1']).sum()), float(np.sort(x)[-5:].mean()))
    pickle.dump(out, open(f'{OUT}/grade.pkl', 'wb'))
    for N in (150, 50, 20):
        ks = sorted({k[:3] for k in out if k[2] == N}); base = np.array([out[k + ('live', 0)] for k in ks])
        line = f'n {N:3} ({len({k[0] for k in ks})} wks x 3 pools): live top01 {base[:, 1].sum()} top1 {base[:, 2].sum()} top5 {base[:, 3].mean():.1f}'
        for s in (1, 2, 3):
            if not all(k + (ARMN, s) in out for k in ks): continue
            v = np.array([out[k + (ARMN, s)] for k in ks]); d = v[:, 3] - base[:, 3]
            wk = np.array([np.mean([d[j] for j, k in enumerate(ks) if k[0] == W]) for W in sorted({k[0] for k in ks})])
            line += f' | s{s}: top01 {v[:, 1].sum()} top1 {v[:, 2].sum()} top5 {v[:, 3].mean():.1f} (d {wk.mean():+.2f}, wk t {wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk)) + 1e-9):+.1f}, wks better {(wk > 0).sum()}/{len(wk)})'
        print(line)
if __name__ == '__main__':
    if sys.argv[1:] == ['sim']:
        with Pool(4) as p: list(p.imap_unordered(sim, [(W, s) for s in (1, 2, 3) for W in WEEKS]))
    else: grade()
