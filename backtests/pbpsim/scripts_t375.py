import pickle, glob, numpy as np, os, warnings, csv
warnings.filterwarnings('ignore')
import slate, engine as E
from multiprocessing import Pool
_orig = E.simulate_game
def job(f):
    lab = pickle.load(open(f, 'rb')); tgt = {i: float(np.mean(lab['X'][i]['avg'])) for i in lab['P']}; rows = []
    cap = {}
    def wrap(L, H, A, N, rng, *a, **k):
        o = _orig(L, H, A, N, rng, *a, **k)
        if N == 10000: cap[(H['team'], A['team'])] = o['score'].copy()
        return o
    E.simulate_game = wrap
    slate.USE_INFO = True; slate.NO_SNAP = True
    X, dg = slate.run_slate(lab, tgt, N=10000, iters=4, pilot=1500, shocks=(0.06, 0, 0), seed=1)
    for (h, a), s in cap.items():
        t = s.sum(1); mg = s[:, 0] - s[:, 1]
        rows.append([lab['date'], '-'.join(sorted([h, a])), round(float((t >= 55).mean()), 4), round(float(((s[:, 0] >= 27) & (s[:, 1] >= 27)).mean()), 4), round(float((np.abs(mg) >= 14).mean()), 4), round(float(t.mean()), 2), 10000])
    return rows
if __name__ == '__main__':
    with Pool(2) as p: R = sum(p.map(job, sorted(glob.glob('/root/lab/t375/labs/*.pkl'))), [])
    os.makedirs('/mnt/project-files/research/pbpsim/', exist_ok=True)
    with open('/mnt/project-files/research/pbpsim/game_scripts_t375.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['date', 'game', 'p_shoot55', 'p_both27', 'p_blowout14', 'mean_total', 'n_sims']); w.writerows(sorted(R))
    print(len(R))
