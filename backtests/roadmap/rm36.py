"""RM36 (Q103, classic part): how often is a game's top DK scorer a deep player (projection rank 8+ within the game)?
Real vs the sim, 2026 main-slate games in the replay pools (weeks 3-13; players in the matrix: QB/RB/WR/TE/DST).
Sim: per draw, the argmax player's projection rank; real: the actual top scorer's rank. Also the top-3 scorers' mean rank."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); R, S, R3, S3, ng = [], [], [], [], 0
for W in range(3, 14):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    games = {}
    for i in M:
        if P[i]["act"] is not None: games.setdefault(P[i]["game"], []).append(i)
    for g, ids in games.items():
        if len(ids) < 12: continue
        ng += 1; ids = sorted(ids, key=lambda i: -P[i]["proj"]); X = np.stack([np.asarray(M[i], float) for i in ids], 1)
        a = np.array([P[i]["act"] for i in ids]); R.append(int(np.argmax(a))); R3.append(np.sort(np.argsort(-a)[:3]).mean())
        top = X.argmax(1); S.append(np.bincount(np.minimum(top, 15), minlength=16) / len(top))
        S3.append(np.sort(np.argsort(-X, 1)[:, :3], 1).mean())
R = np.array(R); S = np.array(S).mean(0)
print(f"games {ng}")
for lab, lo, hi in (("rank 0-1", 0, 1), ("rank 2-4", 2, 4), ("rank 5-7", 5, 7), ("rank 8+", 8, 99)):
    real = ((R >= lo) & (R <= hi)).mean(); sim = S[lo:min(hi, 15) + 1].sum(); se = np.sqrt(real * (1 - real) / len(R))
    print(f"  top scorer {lab:9s} real {real:.3f} (se {se:.3f})  sim {sim:.3f}")
print(f"  mean rank of the top-3 scorers: real {np.mean(R3):.2f}  sim {np.mean(S3):.2f}")
print(f"  se of real top-3 mean rank {np.std(R3)/np.sqrt(len(R3)):.2f}")
