"""Q316 (researcher): short slates (Afternoon Only labx, 2-5 games). Arms on the kept 50 order: top20 (#1-20), t3x4+8 (merged), skip3 (drop the
top 3% of the 400-cand pool by k3, then k3 + 35% top 20), skip3 t3x4+8, top20 with max overlap 6 players between any two kept lineups. $3 20-max ROI
and top-1% hits by games on the slate, 2024 | 2025 | 2026."""
import os, re, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
T38 = [0, 1, 2] * 4 + list(range(3, 11))
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if "Afternoon" not in lab.get("kind", ""): return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; g = f"/home/user/labx/gen/lab/genlab_{cid}_7_400_avg.pkl"
    me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(g): return rows
    ng = int(re.search(r"\((\d+) games\)", lab["kind"]).group(1)) if re.search(r"\((\d+) games\)", lab["kind"]) else 0
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
    T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
    k50 = selc(L, k3, 50); sk = k3.copy(); sk[np.argsort(-k3)[:max(1, int(.03 * len(L)))]] = -1e9; s50 = [j for j in selc(L, sk, 50) if sk[j] > -1e9]
    ov = []
    for j in np.argsort(-k3):
        if all(len(set(L[j]) & set(L[q])) <= 6 for q in ov): ov.append(j)
        if len(ov) >= 20: break
    arms = {"top20": k50[:20], "t3x4+8": [k50[j] for j in T38] if len(k50) >= 11 else [], "skip3": s50[:20], "skip3_t3x4+8": [s50[j] for j in T38] if len(s50) >= 11 else [], "ov6": ov}
    for nm, ks in arms.items():
        if len(ks) < 20: continue
        a = A[ks]; rows.append(dict(yr=str(lab["date"])[:4], games=ng, arm=nm, prize=sum(prize(a, p, q).sum() for p, q in boards), cost=60.0 * len(boards), h1=int((a >= lab["top1"]).sum())))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df["gb"] = np.where(df.games <= 3, "2-3 games", "4-5 games")
    print("slates", (df.arm == "top20").sum(), df[df.arm == "top20"].groupby("gb").size().to_dict())
    for (gb, nm), g in df.groupby(["gb", "arm"]): print(f"{gb} {nm:13} " + " | ".join(f"{y}: {h.prize.sum()/max(h.cost.sum(),1)-1:+.0%}" for y, h in g.groupby("yr")) + f" | total {g.prize.sum()/max(g.cost.sum(),1)-1:+.0%}  h1/slate {g.h1.mean():.2f}")
