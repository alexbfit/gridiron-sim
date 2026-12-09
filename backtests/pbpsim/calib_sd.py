import pickle, glob, numpy as np, sys, slate
from multiprocessing import Pool
labs = sorted(glob.glob('/root/lab/t375/labs/*.pkl'))
def job(a):
    f, sh = a; lab = pickle.load(open(f, 'rb')); tgt = {i: float(np.mean(lab['X'][i]['avg'])) for i in lab['P']}
    X, dg = slate.run_slate(lab, tgt, N=2000, iters=3, pilot=800, anchor=True, anchor_players=False, shocks=sh, seed=3)
    return [(v['margin_sd'], v['total_sd'], v['corr'], *v['score_sd']) for v in dg.values()]
if __name__ == '__main__':
    fit = [f for f in labs if pickle.load(open(f, 'rb'))['date'] < '2025'][::3]
    for sh in [(0.0, 0, 0), (0.10, 0, 0.0), (0.15, 0, 0.0), (0.12, 0.05, 0.05)]:
        with Pool(4) as p: r = sum(p.map(job, [(f, sh) for f in fit]), [])
        r = np.array(r); print(sh, 'n', len(r), 'margin sd %.2f total sd %.2f corr %.3f team sd %.2f' % (r[:, 0].mean(), r[:, 1].mean(), r[:, 2].mean(), r[:, 3:].mean()), flush=True)
