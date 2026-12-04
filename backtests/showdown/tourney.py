import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, numpy as np, time
t0 = time.time()
d = json.load(open('pool.json')); names, P = d['names'], d['P']; X = np.load('X.npy')
pool = json.load(open('pool2.json'))['pool']; idx = [names.index(n) for n in pool]; Xp = X[:, idx].astype(np.float32); m = len(pool); S = len(Xp)
z = np.load('cand.npz'); L, mean, sd = z['L'], z['mean'], z['sd']; k3 = mean + 3 * sd; krank = np.empty(len(L), int); krank[np.argsort(-k3)] = np.arange(1, len(L) + 1)
proj = np.array([P[n]['proj'] for n in pool])
W = np.zeros((len(L), m), dtype=np.float32); W[np.arange(len(L))[:, None], L[:, 1:6]] = 1.0; W[np.arange(len(L)), L[:, 0]] = 1.5
def find(cpt, fl):
    c = pool.index(cpt); f = sorted(pool.index(x) for x in fl)
    for i in np.where(L[:, 0] == c)[0]:
        if sorted(L[i, 1:6].tolist()) == f: return int(i)
MINE = {"lineup 1 (Corum cpt)": find('Blake Corum', ['Patrick Mahomes','Travis Kelce','Konata Mumpfield','Josh Downs','Justin Tucker']),
        "lineup 2 (Kelce cpt)": find('Travis Kelce', ['Patrick Mahomes','Kyren Williams','Rashee Rice','Konata Mumpfield','Justin Tucker']),
        "Stafford lineup (Alex's)": find('Blake Corum', ['Patrick Mahomes','Matthew Stafford','Rashee Rice','Josh Downs','Cyrus Allen'])}
show = lambda i: f"CPT {pool[L[i,0]]} | " + ", ".join(pool[j] for j in L[i,1:6]) + f" | ${L[i,6]:,} proj {W[i]@proj:.1f} k3 rank {krank[i]}"
def play(alive):
    wins = np.zeros(len(alive), dtype=np.int64); Wa = W[alive]
    for a in range(0, S, 400):
        T = Wa @ Xp[a:a + 400].T; wins += np.bincount(T.argmax(0), minlength=len(alive))
    return wins
alive = np.arange(len(L)); rnd = 0; log = []; out_round = {}
while len(alive) > 1:
    rnd += 1; wins = play(alive)
    if rnd == 1: keep = wins > 0
    else:
        order = np.argsort(-wins, kind='mergesort'); n_keep = max(1, len(alive) // 2); keep = np.zeros(len(alive), bool); keep[order[:n_keep]] = True
    top = alive[np.argsort(-wins)[:4]]; tw = np.sort(wins)[::-1][:4]
    log.append((rnd, len(alive), int(keep.sum()), [(int(i), int(w)) for i, w in zip(top, tw)]))
    for k, i in MINE.items():
        if i in alive and not keep[np.where(alive == i)[0][0]]: out_round[k] = (rnd, len(alive), int(wins[np.where(alive == i)[0][0]]), int((wins > wins[np.where(alive == i)[0][0]]).sum()) + 1)
    print(f"round {rnd}: {len(alive):,} played, {int(keep.sum()):,} survive | leader {tw[0]} wins of {S}  ({time.time()-t0:.0f}s)", flush=True)
    if len(alive) <= 8:
        for i, w in sorted(zip(alive.tolist(), wins.tolist()), key=lambda x: -x[1]): print(f"     {w:>6}  {show(i)}")
    alive = alive[keep]
champ = int(alive[0]); print("\nCHAMPION:", show(champ))
print("mine:", out_round)
json.dump(dict(champ=champ, log=log, out=out_round), open('tourney.json', 'w'))
T = W[champ] @ Xp.T; print("champ mean %.1f sd %.1f p99 %.0f" % (T.mean(), T.std(), np.percentile(T, 99)))
for k, i in MINE.items():
    Ti = W[i] @ Xp.T; print(k, "head-to-head vs champion: champion wins %.1f%%" % ((T > Ti).mean() * 100))
