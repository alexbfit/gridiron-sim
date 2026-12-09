"""T3-83 (Q198): is a team-level shared shock missing? For each lab team, take players with a solved actual (act_fix) and proj >= 3,
sum real points and the sim draws (SS ladder copula). z = (real - sim mean) / sim sd per team; var(z) > 1 means the sim's team
totals are too tight. Reference: player-level var(z). Also game-level. 2024 | 2025."""
import pickle, glob, numpy as np, sys
for meth in ("ss", "avg"):
    res = {}
    for f in sorted(glob.glob('../cache/sabersim/lab_*.pkl')):
        L = pickle.load(open(f, 'rb')); yr = L['date'][:4]; P = L['P']
        ok = [i for i in P if np.isfinite(P[i].get('act_fix', np.nan)) and P[i]['proj'] >= 3]
        for key in ('team', 'game', 'player'):
            grp = {}
            for i in ok: grp.setdefault(i if key == 'player' else P[i][key], []).append(i)
            for g, m in grp.items():
                if key != 'player' and len(m) < 3: continue
                S = sum(np.asarray(L['X'][i][meth], float) for i in m); a = sum(P[i]['act_fix'] for i in m)
                res.setdefault((yr, key), []).append(((a - S.mean()) / S.std(), np.mean(S <= a)))
    for k in sorted(res):
        z = np.array(res[k]); pit = z[:, 1]
        print(meth, k, len(z), 'var(z) %.2f mean z %+.2f | PIT <.1 %.3f >.9 %.3f >.97 %.3f' % (z[:, 0].var(), z[:, 0].mean(), (pit < .1).mean(), (pit > .9).mean(), (pit > .97).mean()))
