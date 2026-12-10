"""Possession sim vs current sim on SaberSim slates with sims: projection accuracy (raw), player tail calibration (PIT),
lineup tail calibration on real field lineups, role-pair correlations (sim vs real). Prints per season group.
usage: evalx.py [--maxslates K]"""
import os, sys, glob, pickle, collections
sys.path.insert(0, os.path.expanduser('~/nbascripts'))
import numpy as np, pandas as pd
from scipy.stats import norm, spearmanr
import nbalib as N
FIX = pickle.load(open(N.D + '/data/actuals_fixed.pkl', 'rb'))
SIMS = os.path.expanduser('~/nbapbp/sims')
S = N.slates()
grp = lambda d: 'FIT 24-25' if d < '2025-08' else 'HOLD 25-27'
boom = collections.defaultdict(list)
proj_rows = []; pit_rows = []; lin_rows = []; pair = collections.defaultdict(list)
maxs = int(sys.argv[sys.argv.index('--maxslates') + 1]) if '--maxslates' in sys.argv else 10 ** 9
done = 0
def pit(dr, x):
    return ((dr < x[:, None]).mean(1) + 0.5 * (dr == x[:, None]).mean(1))
for i, s in enumerate(S):
    fn = f"{SIMS}/{s['slate_id']}.npz"
    if not os.path.exists(fn): continue
    if done >= maxs: break
    done += 1
    z = np.load(fn)
    ps = N.engine_players(s)
    si = np.array([p['si'] for p in ps])
    f = FIX.get(s['slate_id'], {})
    act = np.array([f.get(k, s['players'][k]['actual'] or 0.0) for k in si], float)
    proj = np.array([p['proj'] for p in ps])
    raw = z['raw'].astype(np.float32).mean(1)
    g = grp(s['date'])
    for k in range(len(ps)):
        proj_rows.append((g, s['slate_id'], proj[k], raw[k], act[k]))
    pb = z['anch1'].astype(np.float32); pb = pb + (proj - pb.mean(1))[:, None]
    _, bx = N.sim_matrix({'sport': 'NBA', 'players': ps}, 5000, seed=7 + i, players=ps)
    up = pit(pb, act); ub = pit(bx, act)
    for k in range(len(ps)): pit_rows.append((g, up[k], ub[k], proj[k]))
    # lineup tails on the biggest real field
    Fs = N.fields(s)
    if Fs:
        F = max(Fs, key=lambda F: F['entries'])
        L = np.load(F['fn'])['pidx'].astype(int)
        pos = {v: j for j, v in enumerate(si)}
        okL = np.array([all(x in pos for x in row) for row in L])
        L = L[okL]
        if len(L):
            L = L[np.random.default_rng(i).choice(len(L), min(400, len(L)), replace=False)]
            J = np.vectorize(pos.get)(L)
            la = act[J].sum(1)
            for name, dr in (('pbp', pb), ('box', bx)):
                ld = dr[J].sum(1)        # [m, n]
                q = np.quantile(ld, [0.9, 0.99, 0.999], axis=1)
                lin_rows.append((g, name, (la > q[0]).mean(), (la > q[1]).mean(), (la > q[2]).mean(), ld.std(1).mean(), len(la)))
    # role pairs
    team = np.array([p['team'] for p in ps]); opp = np.array([p['opp'] for p in ps])
    role = np.empty(len(ps), object)
    for t in set(team):
        ix = np.where(team == t)[0]; o = ix[np.argsort(-proj[ix])]
        for r_, k in enumerate(o): role[k] = 'S' if r_ < 3 else ('R' if r_ < 6 else 'B')
    zp = norm.ppf(np.clip(up, 1e-3, 1 - 1e-3)); zb = norm.ppf(np.clip(ub, 1e-3, 1 - 1e-3))
    rp = np.corrcoef(norm.ppf((np.argsort(np.argsort(pb, 1), 1) + 0.5) / pb.shape[1]))
    rb = np.corrcoef(norm.ppf((np.argsort(np.argsort(bx, 1), 1) + 0.5) / bx.shape[1]))
    qp = np.quantile(pb, .85, axis=1); qb = np.quantile(bx, .85, axis=1)
    Ep = (pb >= qp[:, None]).astype(np.float32); Eb = (bx >= qb[:, None]).astype(np.float32)
    bp = (Ep @ Ep.T) / pb.shape[1] / np.outer(Ep.mean(1), Ep.mean(1)); bb = (Eb @ Eb.T) / bx.shape[1] / np.outer(Eb.mean(1), Eb.mean(1))
    for a_ in range(len(ps)):
        for b_ in range(a_ + 1, len(ps)):
            if team[a_] == team[b_]: rel = 'same'
            elif opp[a_] == team[b_]: rel = 'opp'
            else: continue
            key = (g, rel, ''.join(sorted(role[a_] + role[b_])))
            pair[key].append((zp[a_] * zp[b_], zb[a_] * zb[b_], rp[a_, b_], rb[a_, b_]))
            big = ('C' in ps[a_]['pos_str']) and ('C' in ps[b_]['pos_str'])
            bk = (g, rel, ''.join(sorted(role[a_] + role[b_])) + ('-CC' if big else ''))
            boom[bk].append((up[a_] >= .85 and up[b_] >= .85, ub[a_] >= .85 and ub[b_] >= .85, bp[a_, b_], bb[a_, b_], up[a_] >= .85, up[b_] >= .85, ub[a_] >= .85, ub[b_] >= .85))
P = pd.DataFrame(proj_rows, columns=['g', 'sid', 'ss', 'raw', 'act'])
print('slates', done)
print('\n== projection accuracy (all projected players; per-slate Pearson, MAE)')
for g_, d in P.groupby('g'):
    cs = d.groupby('sid').apply(lambda x: pd.Series(dict(ss=np.corrcoef(x.ss, x.act)[0, 1], raw=np.corrcoef(x.raw, x.act)[0, 1],
                                                         blend=np.corrcoef(.5 * x.ss + .5 * x.raw, x.act)[0, 1])))
    print(g_, 'n', len(d), 'corr SS %.3f raw-pbp %.3f 50/50 %.3f' % tuple(cs.mean()), '| MAE SS %.2f pbp %.2f 50/50 %.2f' % (
        (d.ss - d.act).abs().mean(), (d.raw - d.act).abs().mean(), (.5 * d.ss + .5 * d.raw - d.act).abs().mean()), '| bias pbp %.2f' % (d.raw - d.act).mean())
T = pd.DataFrame(pit_rows, columns=['g', 'up', 'ub', 'proj'])
print('\n== player tails: share of actuals above sim q90 / q99 and below q10 (ideal .10 / .01 / .10)')
for g_, d in T.groupby('g'):
    for nm, c in (('pbp', 'up'), ('box', 'ub')):
        print(g_, nm, '>q90 %.3f  >q99 %.4f  <q10 %.3f' % ((d[c] > .9).mean(), (d[c] > .99).mean(), (d[c] < .1).mean()),
              ' stars(proj>=35) >q90 %.3f >q99 %.4f' % ((d[d.proj >= 35][c] > .9).mean(), (d[d.proj >= 35][c] > .99).mean()))
Lr = pd.DataFrame(lin_rows, columns=['g', 'arm', 'q90', 'q99', 'q999', 'sd', 'n'])
print('\n== real field lineups above the sim lineup q90 / q99 / q99.9 (ideal .10 / .01 / .001), mean sim lineup SD')
print(Lr.groupby(['g', 'arm'])[['q90', 'q99', 'q999', 'sd']].mean().round(4).to_string())
print('\n== role-pair correlations: real (pbp marginal / box marginal) vs sim (pbp / box)')
rows = []
for key, v in sorted(pair.items()):
    v = np.array(v)
    rows.append(key + (len(v),) + tuple(np.round(v.mean(0), 3)))
C = pd.DataFrame(rows, columns=['g', 'rel', 'roles', 'n', 'real_pz', 'real_bz', 'sim_pbp', 'sim_box'])
print(C.to_string())
for g_, d in C.groupby('g'):
    w = d.n / d.n.sum()
    print(g_, 'n-weighted RMSE vs real: pbp %.4f box %.4f' % (np.sqrt((w * (d.sim_pbp - d.real_pz) ** 2).sum()), np.sqrt((w * (d.sim_box - d.real_bz) ** 2).sum())),
          ' unweighted: pbp %.4f box %.4f' % (np.sqrt(((d.sim_pbp - d.real_pz) ** 2).mean()), np.sqrt(((d.sim_box - d.real_bz) ** 2).mean())))

print('\n== boom-together lifts P(both >= q85)/(P(a)P(b)): real (pbp marg / box marg) vs sim (pbp / box)')
rows = []
for key, v in sorted(boom.items()):
    v = np.array(v, float)
    rows.append(key + (len(v), round(v[:, 0].mean() / (v[:, 4].mean() * v[:, 5].mean()), 2), round(v[:, 1].mean() / (v[:, 6].mean() * v[:, 7].mean()), 2), round(v[:, 2].mean(), 2), round(v[:, 3].mean(), 2)))
print(pd.DataFrame(rows, columns=['g', 'rel', 'roles', 'n', 'real_p', 'real_b', 'sim_pbp', 'sim_box']).to_string())
