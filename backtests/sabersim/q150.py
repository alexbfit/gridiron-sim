"""Q150: winner profile on the SaberSim Millionaire fields. Pre-lock attributes only (SS proj, p95, pre-lock proj_own_mme, salary,
stack structure). Per contest: mean of each attribute in the top 0.1% / top 1% vs the whole field (in field-SD units), then averaged
by season. Also categorical lift tables (QB stack size, bring-backs, flex position, max per game)."""
import sys, collections
import numpy as np
import ssload
def attrs(z):
    pl = z["pl"]; P = z["P"]; n = len(P)
    g = lambda k: np.array([np.nan_to_num(p[k]) for p in pl], np.float64)
    proj, p95, own, sal = g("proj"), g("p95"), g("proj_own_mme"), np.array([p["sal"] for p in pl], float)
    team = np.array([p["team"] for p in pl]); opp = np.array([p["opp"] for p in pl]); pos = np.array([p["pos"] for p in pl])
    gk = np.array(["-".join(sorted((t, o))) for t, o in zip(team, opp)])
    A = {}
    A["proj"] = proj[P].sum(1); A["p95"] = p95[P].sum(1); A["own_sum"] = own[P].sum(1); A["own_logsum"] = np.log(own[P] + 0.5).sum(1)
    A["sal_left"] = 50000 - sal[P].sum(1); A["n_own<5"] = (own[P] < 5).sum(1); A["n_own<2"] = (own[P] < 2).sum(1); A["n_own>25"] = (own[P] > 25).sum(1)
    A["min_own"] = own[P].min(1); A["proj_dst"] = proj[P[:, 8]]; A["own_qb"] = own[P[:, 0]]
    T, O, POS, G = team[P], opp[P], pos[P], gk[P]
    qbT, qbO = T[:, :1], O[:, :1]; off = np.ones((n, 9), bool); off[:, 8] = False; off[:, 0] = False
    A["qb_wrte"] = ((T == qbT) & off & ((POS == "WR") | (POS == "TE"))).sum(1); A["qb_rb"] = ((T == qbT) & off & (POS == "RB")).sum(1)
    A["bringback"] = ((T == qbO) & off).sum(1); A["dst_vs_off"] = ((T[:, :8] == O[:, 8:9])).sum(1)
    A["flex_rb"] = (POS[:, 7] == "RB").astype(int); A["flex_te"] = (POS[:, 7] == "TE").astype(int)
    srt = np.sort(G[:, :8], 1); chg = (srt[:, 1:] != srt[:, :-1]).sum(1) + 1; A["n_games"] = chg
    mx = np.ones(n, int); run = np.ones(n, int)
    for c in range(1, 8): run = np.where(srt[:, c] == srt[:, c - 1], run + 1, 1); mx = np.maximum(mx, run)
    A["max_game"] = mx
    srtT = np.sort(T[:, :8], 1); mxT = np.ones(n, int); run = np.ones(n, int)
    for c in range(1, 8): run = np.where(srtT[:, c] == srtT[:, c - 1], run + 1, 1); mxT = np.maximum(mxT, run)
    A["max_team"] = mxT
    return A
if __name__ == "__main__":
    import pickle, os
    out = {}
    for r in ssload.index():
        z = ssload.field(r); A = attrs(z); n = len(z["pts"])
        out[r["contest_id"]] = dict(date=r["date"], entries=n, name=r["name"], A={k: v.astype(np.float32) for k, v in A.items()}, pts=z["pts"])
        print(r["date"], n, flush=True)
    pickle.dump(out, open(os.path.join(ssload.CACHE, "q150_attrs.pkl"), "wb"))
