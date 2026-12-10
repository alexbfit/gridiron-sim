import pickle, glob, numpy as np, collections
D = {}
for f in glob.glob("/home/user/gridiron-sim/backtests/cache/sabersim/q153_*.pkl"): D.update(pickle.load(open(f, "rb")))
def bk(n): return "1-5K" if n < 5000 else "5-20K" if n < 20000 else "20-100K" if n < 100000 else "100K+"
K = ["proj", "p95", "own_logsum", "own_sum", "n_own<5", "n_own<2", "n_own>25", "min_own", "sal_left", "qb_wrte", "bringback", "n_games", "max_game", "max_team", "dst_vs_off"]
for seg in ("all", "2024", "2025", "2026"):
    G = collections.defaultdict(list)
    for v in D.values():
        if seg != "all" and v["date"][:4] != seg: continue
        G[bk(v["entries"])].append(v["z"])
    print(f"\n[{seg}] top 1% minus field (SD units); contests per bucket:", {b: len(G[b]) for b in ("1-5K", "5-20K", "20-100K", "100K+")})
    for k in K:
        print(f"  {k:11}", "  ".join(f"{b} {np.mean([z[k] for z in G[b]]):+.2f}" for b in ("1-5K", "5-20K", "20-100K", "100K+") if G[b]))
