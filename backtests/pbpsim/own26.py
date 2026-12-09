"""2026 weeks 3-12: pools generated on the play-by-play matrix (sim seed s paired with builder seed 7/11/13) vs the live pools on
the live matrix. Each pool is ranked by k3 on its own matrix (as on Sunday). Graded with DK points vs the real Play-Action bars."""
import sys, os, pickle, numpy as np, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/root/pbpsim')
import wk26, gen, picks, lib
from multiprocessing import Pool
OUT = '/root/arms/own26'; os.makedirs(OUT, exist_ok=True)
PAIR = {7: 1, 11: 2, 13: 3}
ARM = os.environ.get('ARM', 'pbpi')
STR = {'QB': 1.14, 'RB': 1.06, 'WR': 1.03, 'TE': 1.05, 'DST': 0.92} if os.environ.get('STRETCH') else None
def job(arg):
    W, bs = arg; fn = f'{OUT}/{ARM}_{W}_{bs}.pkl'
    if os.path.exists(fn): return fn
    lab, b = wk26.lab_of(W); Y = pickle.load(open(f'{wk26.OUT}/{ARM}_{W}_{PAIR[bs]}.pkl', 'rb'))['Y']
    c, secs = gen.gen(b['players'], Y, bs, 400, b['opts']); pickle.dump({'cands': c, 'secs': secs}, open(fn, 'wb')); print(W, bs, len(c), int(secs), flush=True); return fn
def grade():
    out = {}
    for W in wk26.WEEKS:
        lab, b = wk26.lab_of(W); P = b['players']; lib.apply_real_points(W, P); bar = wk26.BARS[W]
        for bs, s in PAIR.items():
            Ls = {'live': [tuple(c) for c in pickle.load(open(f'{wk26.C}/pool_{W}_{bs}.pkl', 'rb'))['cands'] if len(c) == 9 and all(i in b['matrix'] for i in c)]}
            fn = f'{OUT}/{ARM}_{W}_{bs}.pkl'
            if os.path.exists(fn): Ls[ARM] = [tuple(c) for c in pickle.load(open(fn, 'rb'))['cands']]
            Ms = {'live': b['matrix'], ARM: pickle.load(open(f'{wk26.OUT}/{ARM}_{W}_{s}.pkl', 'rb'))['Y']}
            if STR:
                Y2 = {}
                for i, y in Ms[ARM].items():
                    k = STR.get(lab['P'][i]['pos'], 1.0); mu = y.mean(); z = mu + (y - mu) * k
                    Y2[i] = (np.maximum(z, -4) if lab['P'][i]['pos'] == 'DST' else np.maximum(z, 0)).astype(np.float32)
                Ms[ARM] = Y2
            for arm, L in Ls.items():
                M = {i: np.resize(np.asarray(Ms[arm][i], np.float32), 10000) for i in {j for c in L for j in c}}
                T = picks.tot(L, M); k3 = T.mean(0) + 3 * T.std(0); act = np.array([sum(P[i]['act'] or 0 for i in c) for c in L])
                for N in (150, 50):
                    kept = picks.select(L, k3, N); sets = {N: act[kept]}
                    if N == 50: sets[20] = act[kept[0:40:2]]
                    for n_, x in sets.items(): out[(W, bs, n_, arm)] = (float(x.max() - bar['first']), int((x >= bar['top01']).sum()), int((x >= bar['top1']).sum()), float(np.sort(x)[-5:].mean()), float(x.mean()))
    for N in (150, 50, 20):
        ks = sorted({k[:3] for k in out if k[2] == N and (k + (ARM,))[:3] + (ARM,) in out})
        a = np.array([out[k + ('live',)] for k in ks]); p = np.array([out[k + (ARM,)] for k in ks]); d = p[:, 3] - a[:, 3]
        wk = np.array([np.mean([d[j] for j, k in enumerate(ks) if k[0] == W]) for W in sorted({k[0] for k in ks})])
        print(f'n {N:3}: live top0.1% {a[:, 1].sum()} top1% {a[:, 2].sum()} top5 {a[:, 3].mean():.1f} avg {a[:, 4].mean():.1f} | {ARM} own pool top0.1% {p[:, 1].sum()} top1% {p[:, 2].sum()} top5 {p[:, 3].mean():.1f} avg {p[:, 4].mean():.1f} | d top5 {wk.mean():+.2f} wk t {wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk)) + 1e-9):+.1f} wks better {(wk > 0).sum()}/{len(wk)}')
if __name__ == '__main__':
    if sys.argv[1:] == ['gen']:
        with Pool(4) as p: list(p.imap_unordered(job, [(W, bs) for bs in PAIR for W in wk26.WEEKS]))
    else: grade()
