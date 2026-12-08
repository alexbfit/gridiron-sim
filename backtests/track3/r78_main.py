"""Round 78 (queue Q44): re-correlate the classic 2026 seed-7 matrices to the real role correlations (R76) inside each game
(each player's own distribution kept; cross-game pairs and DST pairs keep the sim's value), then re-run the builder's
selection (k3 + 35%) on the live 400, seeds 7/11/13, n 150 / 50, tune 3-6 / hold 8, 10-12. Also: how often the corrected
k3 picks a QB + own RB (blocked by rule) - can't, the live 400 never has one."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy import stats
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
def target(a, b, ra, rb):
    ps = {a["pos"], b["pos"]}
    if a["game"] != b["game"] or "DST" in ps: return None
    if a["team"] == b["team"]:
        if ps == {"QB", "WR"}: return .39 if (ra if a["pos"] == "WR" else rb) == 0 else .34
        if ps == {"QB", "TE"}: return .27
        if ps == {"QB", "RB"}: return .06
        if a["pos"] == b["pos"] == "WR": return .02
        return None
    if a["pos"] == b["pos"] == "QB": return .15
    if "QB" in ps and ps & {"WR", "TE"}: return .09
    if a["pos"] == b["pos"] == "RB": return -.13
    return None
def recorr(X, pl):
    S, n = X.shape; Z = stats.norm.ppf((stats.rankdata(X, axis=0, method="ordinal") - .5) / S); C0 = np.corrcoef(Z.T); C1 = C0.copy()
    rk = [sum(1 for q in pl if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"]) for p in pl]
    for i in range(n):
        for j in range(i + 1, n):
            v = target(pl[i], pl[j], rk[i], rk[j])
            if v is not None: C1[i, j] = C1[j, i] = v
    w, V = np.linalg.eigh(C0); C0 = V @ np.diag(np.clip(w, 1e-4, None)) @ V.T
    w, V = np.linalg.eigh(C1); C1 = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(C1)); C1 /= d[:, None] * d[None, :]
    Zn = Z @ np.linalg.inv(np.linalg.cholesky(C0)).T @ np.linalg.cholesky(C1).T
    idx = np.clip((stats.norm.cdf(Zn) * S).astype(int), 0, S - 1); return np.take_along_axis(np.sort(X, 0), idx, 0)
def main():
    out = {}
    for W in (3, 4, 5, 6, 8, 10, 11, 12):
        b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; ids = sorted(M)
        X0 = np.stack([np.asarray(M[i], float) for i in ids], 1); X1 = recorr(X0, [P[i] for i in ids]); col = {i: k for k, i in enumerate(ids)}
        for s in (7, 11, 13):
            b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
            cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]; A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
            for mat, X in (("orig", X0), ("real", X1)):
                T = np.stack([X[:, [col[i] for i in c]].sum(1) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    cap, used, kept = int(np.ceil(.35 * N)), {}, []
                    for j in np.argsort(-k3):
                        if len(kept) >= N: break
                        if all(used.get(i, 0) < cap for i in cands[j]):
                            kept.append(j); [used.__setitem__(i, used.get(i, 0) + 1) for i in cands[j]]
                    a = A[kept]; out[(W, s, N, mat)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
        print(W, {k[1:]: round(v[0], 1) for k, v in out.items() if k[0] == W}, flush=True)
    for N in (150, 50):
        for mat in ("orig", "real"):
            r = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                m = [np.mean([out[(W, s, N, mat)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s, N, mat)][1] for W in ws for s in (7, 11, 13))
                r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t}")
            print(f"n {N} {mat}: " + " | ".join(r))

if __name__ == "__main__":
    main()
