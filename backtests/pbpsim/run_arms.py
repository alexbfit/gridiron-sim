"""Produce matrices for every lab slate: pbp (play-by-play, anchored to lab avg means) and box (live simulate.py on the same
as-of inputs), 3 sim seeds each, rescaled to the lab's avg means. Also raw (un-anchored) means for projection accuracy."""
import pickle, glob, numpy as np, sys, os, time, warnings
warnings.filterwarnings('ignore')
import slate, box
from multiprocessing import Pool
OUT = '/root/arms'; SH = (0.06, 0.0, 0.0)
def rescale(X, lab, tgt):
    Y, fb = {}, 0
    for i, p in lab['P'].items():
        x = X.get(i)
        if x is None or (p['pos'] != 'DST' and x.mean() < max(.5, .25 * tgt[i])):
            Y[i] = np.asarray(lab['X'][i]['avg'], np.float32); fb += 1; continue   # fallback: lab copula draws (same in every arm)
        x = np.asarray(x, np.float64)
        Y[i] = (x + (tgt[i] - x.mean()) if p['pos'] == 'DST' else x * (tgt[i] / x.mean())).astype(np.float32)
    return Y, fb
def job(a):
    f, arm, seed = a; lab = pickle.load(open(f, 'rb')); cid = lab['cid']; fn = f'{OUT}/{arm}_{cid}_{seed}.pkl'; arm0 = arm
    if os.path.exists(fn): return fn
    tgt = {i: float(np.mean(lab['X'][i]['avg'])) for i in lab['P']}; t = time.time()
    slate.USE_INFO = arm.startswith('pbpi'); slate.NO_SNAP = True
    if arm.startswith('pbpi'): arm = arm.replace('pbpi', 'pbp')
    if arm == 'pbp':
        X, dg = slate.run_slate(lab, tgt, N=10000, iters=4, pilot=1500, shocks=SH, seed=seed)
    elif arm == 'box':
        X = box.run_box(lab, seed=seed, N=10000); dg = None
    elif arm == 'pbpraw':
        X, dg = slate.run_slate(lab, tgt, N=4000, iters=3, pilot=1000, shocks=SH, seed=seed, anchor_players=False)
        pickle.dump({'means': {i: float(x.mean()) for i, x in X.items()}, 'sd': {i: float(x.std()) for i, x in X.items()}, 'q': {i: np.percentile(x, [10, 50, 90, 99]).astype(np.float32) for i, x in X.items()}, 'diag': dg}, open(fn, 'wb')); return fn
    elif arm == 'boxraw':
        X = box.run_box(lab, seed=seed, N=4000)
        pickle.dump({'means': {i: float(x.mean()) for i, x in X.items()}, 'sd': {i: float(x.std()) for i, x in X.items()}, 'q': {i: np.percentile(x, [10, 50, 90, 99]).astype(np.float32) for i, x in X.items()}}, open(fn, 'wb')); return fn
    Y, fb = rescale(X, lab, tgt)
    arm = arm0
    raw = {i: float(np.mean(x)) for i, x in X.items()}
    pickle.dump({'Y': Y, 'fallback': fb, 'raw_mean': raw, 'diag': dg, 'secs': time.time() - t}, open(fn, 'wb'))
    print(arm, cid, seed, 'fb', fb, 'secs %.0f' % (time.time() - t), flush=True); return fn
if __name__ == '__main__':
    labs = sorted(glob.glob('/root/lab/t375/labs/*.pkl'))
    arms = sys.argv[1].split(','); seeds = [int(s) for s in sys.argv[2].split(',')]
    jobs = [(f, a, s) for s in seeds for a in arms for f in labs]
    with Pool(int(os.environ.get('NP', 4))) as p:
        for r in p.imap_unordered(job, jobs): pass
