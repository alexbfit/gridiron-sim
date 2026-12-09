"""Re-rank the fixed genlab candidate pools (5 builder seeds, 400 each, generated on the lab avg means) by k3 = mean + 3 sd
of lineup totals on each arm's matrix; keep N with the 35% exposure cap; grade on the real Milly field (act_fix totals).
Arms: cop (lab copula on SaberSim ladders), box (live simulate.py structure), pbp (play-by-play); all mean-matched to lab avg."""
import pickle, glob, numpy as np, sys, collections, os
labs = {pickle.load(open(f, 'rb'))['cid']: f for f in sorted(glob.glob('/root/lab/t375/labs/*.pkl'))}
A = '/root/arms'; G = '/root/lab/t375/pools'
def select(cands, score, N, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def tot(L, M):
    ids = sorted({i for c in L for i in c}); ix = {i: k for k, i in enumerate(ids)}
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
    S = np.zeros((len(L), len(ids)), np.float32)
    for r, c in enumerate(L): S[r, [ix[i] for i in c]] = 1
    return X @ S.T          # (draws, cands)
def run(arms, seeds=(1, 2, 3)):
    out = {}
    for cid, f in labs.items():
        lab = pickle.load(open(f, 'rb')); P = lab['P']
        Ms = {('cop', 0): {i: np.asarray(lab['X'][i]['avg']) for i in P}}
        for a in arms:
            for s in seeds:
                fn = f'{A}/{a}_{cid}_{s}.pkl'
                if os.path.exists(fn): Ms[(a, s)] = {k: np.resize(v, 10000) for k, v in pickle.load(open(fn, 'rb'))['Y'].items()}
        for ps in (7, 11, 13, 17, 19):
            g = f'{G}/genlab_{cid}_{ps}_400_avg.pkl'
            if not os.path.exists(g): continue
            Lc = [tuple(c) for c in pickle.load(open(g, 'rb'))['cands']]; act = np.array([sum(P[i]['act_fix'] for i in c) for c in Lc])
            for key, M in Ms.items():
                T = tot(Lc, M); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = select(Lc, k3, N); sets = {N: act[kept]}
                    if N == 50: sets[20] = act[kept[0:40:2]]
                    for n_, x in sets.items():
                        out[(lab['date'], ps, n_) + key] = (float(x.max() - lab['first']), int((x >= lab['top01']).sum()), int((x >= lab['top1']).sum()), float(np.sort(x)[-5:].mean()))
    return out
def report(out, arms, seeds=(1, 2, 3)):
    keys = sorted({k[:3] for k in out})
    print('paired vs cop (lab copula). per arm: mean over sim seeds. gap = best lineup - 1st place; top5 = mean of best 5; hits summed')
    for N in (150, 50, 20):
        for yr in ('2024', '2025'):
            ks = [k for k in keys if k[2] == N and k[0].startswith(yr)]
            base = np.array([out[k + ('cop', 0)] for k in ks])
            line = f'n {N:3} {yr} ({len({k[0] for k in ks})} slates x 5 pools): cop gap {base[:, 0].mean():+.1f} top01 {base[:, 1].sum()} top1 {base[:, 2].sum()} top5 {base[:, 3].mean():.1f}'
            for a in arms:
                per = []
                for s in seeds:
                    if not all(k + (a, s) in out for k in ks): continue
                    v = np.array([out[k + (a, s)] for k in ks]); per.append(v)
                if not per: continue
                V = np.mean(per, 0); d5 = V[:, 3] - base[:, 3]
                # seed spread of the hit counts
                h1 = [p[:, 2].sum() for p in per]; h01 = [p[:, 1].sum() for p in per]
                line += f' | {a}: gap {V[:, 0].mean():+.1f} top01 {np.mean(h01):.1f} [{min(h01)}-{max(h01)}] top1 {np.mean(h1):.1f} [{min(h1)}-{max(h1)}] top5 {V[:, 3].mean():.1f} (d {d5.mean():+.2f} t {d5.mean() / (d5.std(ddof=1) / np.sqrt(len(d5)) + 1e-9):+.1f})'
            print(line)
if __name__ == '__main__':
    arms = sys.argv[1].split(',') if len(sys.argv) > 1 else ['box', 'pbp']
    out = run(arms); pickle.dump(out, open(f'{A}/picks.pkl', 'wb')); report(out, arms)
