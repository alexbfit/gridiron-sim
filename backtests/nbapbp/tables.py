"""Rotation tables from reconstructed on-court seconds (fit seasons 2024, 2025 = 2023-24, 2024-25 regular season):
base[rank, slot] on-court fraction in close games (|margin| < 10), garbage factor G[rank, slot-24, mbucket] (Q3/Q4),
foul factor F[period-1, half(0/1), fouls] (ranks 1-8), OT base[rank, k]. rank = rank within team-game by the player's
season mean minutes (1..13, 13 = 13th and deeper)."""
import os, numpy as np, pandas as pd
O = os.path.expanduser('~/nbapbp')
P = pd.read_parquet(f'{O}/pg.parquet'); G = pd.read_parquet(f'{O}/games.parquet')
occ = np.load(f'{O}/occ.npy') / 60.0; pf = np.load(f'{O}/pf.npy'); mg = np.load(f'{O}/margin.npy')
P['k'] = np.arange(len(P))
P = P.merge(G[['gi', 'stype']], on='gi')
fit = P[P.season.isin([2024, 2025]) & (P.stype == 2)].copy()
fit['smin'] = fit.groupby(['season', 'athlete_id'])['min'].transform('mean')
fit['rank'] = fit.groupby(['gi', 'team_id'])['smin'].rank(ascending=False, method='first').clip(upper=13).astype(int)
k = fit.k.values; r = fit['rank'].values - 1; gi = fit.gi.values
M = np.abs(mg[gi])                    # [n, S] margin at slot start (home-away)
O_ = occ[k]
close = M < 10
base = np.zeros((13, 48)); 
for rr in range(13):
    m = r == rr
    num = (O_[m, :48] * close[m, :48]).sum(0); den = close[m, :48].sum(0)
    base[rr] = num / np.maximum(den, 1)
MB = [0, 10, 15, 20, 25, 30, 99]
Gf = np.ones((13, 24, len(MB) - 1))
for rr in range(13):
    m = r == rr
    for j in range(len(MB) - 1):
        sel = (M[m, 24:48] >= MB[j]) & (M[m, 24:48] < MB[j + 1])
        num = (O_[m, 24:48] * sel).sum(0); den = sel.sum(0)
        val = num / np.maximum(den, 1)
        Gf[rr, :, j] = np.where(den > 30, val / np.maximum(base[rr, 24:48], 1e-3), np.nan)
# fill nan with nearest lower bucket
for j in range(1, Gf.shape[2]):
    Gf[:, :, j] = np.where(np.isnan(Gf[:, :, j]), Gf[:, :, j - 1], Gf[:, :, j])
Gf = np.nan_to_num(Gf, nan=1.0)
Gf = np.clip(Gf, 0.0, 8.0)
F = np.ones((4, 2, 7))
top = r < 8
for p in range(4):
    for h in range(2):
        sl = slice(p * 12 + h * 6, p * 12 + h * 6 + 6)
        o = O_[top, sl]; f = pf[k[top], sl]; c = close[top, sl]; rb = base[r[top]][:, sl]
        for nf in range(7):
            sel = (f == nf) & c
            if sel.sum() > 50:
                F[p, h, nf] = (o * sel).sum() / (rb * sel).sum()
F = F / F[:, :, :2].mean(2, keepdims=True)
# OT: slots 48..52 (first OT) for games that went to OT
ot = G.set_index('gi').nper.reindex(gi).values >= 5
otb = np.zeros((13, 5))
for rr in range(13):
    m = (r == rr) & ot
    otb[rr] = O_[m, 48:53].mean(0) if m.sum() else 0
np.savez(f'{O}/tables.npz', base=base, G=Gf, F=F, otb=otb, MB=np.array(MB))
np.set_printoptions(precision=2, suppress=True, linewidth=200)
print('base by rank (mean over slots):', base.mean(1) * 48)
print('G rank1 Q4 last 6 min by bucket:', Gf[0, 18:24].mean(0))
print('G rank10 Q4 last 6 min:', Gf[9, 18:24].mean(0))
print('F period x half x fouls:\n', F)
print('OT occ rank:', otb.mean(1))
