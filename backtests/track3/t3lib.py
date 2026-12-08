"""Track 3 shared helpers. Tune weeks 3-6, hold 8, 10, 11, 12 (Play-Action fields). Baseline = the builder's real
selection: live 400 per builder seed (7/11/13), k3 sort on the seed-7 matrix, 35% exposure cap."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly")
BARS = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
TUNE, HOLD, SEEDS = (3, 4, 5, 6), (8, 10, 11, 12), (7, 11, 13)

def week(W):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); return b, b["players"], b["matrix"]

def live(W, s, M):
    b = pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    return [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]

def tot(cands, M):
    return np.stack([sum(np.asarray(M[i], float) for i in c) for c in cands], 1)

def act(cands, P):
    return np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])

def select(cands, score, N, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept

def grade(W, a):
    """a = actual points of the kept lineups -> (gap best to 1st, # >= top-0.1%, has 1st)"""
    b = BARS[W]; return (float(a.max() - b["first"]), int((a >= b["top01"]).sum()), bool(a.max() >= b["first"]))

def summary(out, variants, Ns=(150, 50), seeds=SEEDS):
    """out[(W, s, N, V)] = grade tuple. Prints mean gap +/- seed sd, top-0.1% count, 1st-place weeks (hold)."""
    lines = []
    for N in Ns:
        for V in variants:
            r = []
            for lab, ws in (("tune", TUNE), ("hold", HOLD)):
                ok = [(W, s) for W in ws for s in seeds if (W, s, N, V) in out]
                if not ok: continue
                m = [np.mean([out[(W, s, N, V)][0] for W in ws if (W, s, N, V) in out]) for s in seeds if any((W, s, N, V) in out for W in ws)]
                t = sum(out[(W, s, N, V)][1] for W, s in ok); f = sum(out[(W, s, N, V)][2] for W, s in ok)
                r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t} first {f}")
            lines.append(f"n {N:3} {V:10} " + " | ".join(r))
    print("\n".join(lines), flush=True); return lines

def reserved(L, kL, E, kE, N, r, cap=.35):
    """r share of N from extras E (best kE first), rest from L by kL; one joint exposure cap."""
    capn = np.ceil(cap * N); used, kept = {}, []; nE = int(round(r * N))
    for cands, sc, lim in ((E, kE, nE), (L, kL, N)):
        for j in np.argsort(-np.asarray(sc)):
            if len(kept) >= lim: break
            c = cands[j]
            if c in kept: continue
            if all(used.get(i, 0) < capn for i in c):
                kept.append(c)
                for i in c: used[i] = used.get(i, 0) + 1
    return kept
