"""Q426: live generation flags (min-uniq 4, max-te 2: pools *_avg_u4t2) vs lab flags (min-uniq 3, max-te 1: *_avg) on the T3-75 main labs, paired by lab and seed.
Ranking k3 on XK draws (ss, props, avg), k3+35% kept 50, t3x4+8 in every $3 20-max room. Per room: ROI multiple, mean field percentile (Q424), top-1% count;
per slate: gap to 1st / top-5 mean / top-1% hits of the 20 vs the biggest board (lab first / top1). argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7").split(",")]; 
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; PD = "/home/user/t375p/pools"
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [(c,) + tuple(board(c)) for c in rooms.contest_id]; boards = [b for b in boards if len(b[1]) >= 100]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in SEEDS:
        fs = {"u3t1": f"{PD}/genlab_{cid}_{s}_400_avg.pkl", "u4t2": f"{PD}/genlab_{cid}_{s}_400_avg_u4t2.pkl"}
        if not all(os.path.exists(g) for g in fs.values()): continue
        z = np.load(f"/mnt/project-files/research/t375/draws/draws_{cid}.npz"); assert list(z["ids"]) == keys
        X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); ssm = X0.mean(1); ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
        for dn, Xd in (("d0", X0), ("d1", z["ss2"].T.astype(np.float32)), ("d2", z["ss3"].T.astype(np.float32))):
          for xk, tgt in (("ss", ssm), ("props", ppm)):
            X = Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]
            for arm, g in list(fs.items()) + [("u4t2_te1", fs["u4t2"])]:
                L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]
                if arm == "u4t2_te1": L = [c for c in L if sum(P[i]["pos"] == "TE" for i in c) <= 1]  # approx u4t1: drop TE-in-FLEX candidates
                Lj = np.array([[pos_[i] for i in c] for c in L])
                A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k50 = selc(L, k3, 50)
                if len(k50) < 20: continue
                a = A[k50[:20]][T38]; srt = np.sort(a)[::-1]; base = dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, xk=xk, draw=dn, arm=arm)
                rows.append(dict(base, kind="slate", gap=lab["first"] - srt[0], top5=srt[:5].mean(), h1=int((a >= lab["top1"]).sum()), nte=np.mean([sum(P[i]["pos"] == "TE" for i in L[j]) for j in k50[:20]])))
                for c_, pts, pay in boards:
                    t1 = pts[max(0, int(np.ceil(.01 * len(pts))) - 1)]
                    rows.append(dict(base, kind="room", cid=c_, m=prize(a, pts, pay).sum() / 60, mp=pct(a, pts).mean(), t1=int((a >= t1).sum())))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 2))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q426.pkl"); S = df[df.kind == "slate"]; R = df[df.kind == "room"]
    print("paired slate-seeds:", S[S.arm == "u4t2"].groupby(["yr"]).size().to_dict(), "rooms:", R[R.arm == "u4t2"].groupby("yr").size().to_dict() if len(R) else {})
    print(S.groupby(["xk", "yr", "arm"])[["gap", "top5", "h1", "nte"]].mean().round(2).unstack("arm").to_string())
    for (xk, y), g in R.groupby(["xk", "yr"]):
        out = []
        for arm, q in g.groupby("arm"):
            t = q.groupby(["date", "seed"]).agg(p=("m", "sum"), c=("m", "size")); wb = (t.p.sum() - t.p.max()) / (t.c.sum() - t.c[t.p.idxmax()]) - 1
            out.append(f"{arm} ROI {q.m.mean()-1:+.0%} (w/o best {wb:+.0%}) pct {q.mp.mean():.3f} top1/room {q.t1.mean():.2f}")
        print(f"{xk:5} {y}: " + " | ".join(out))
    c = R.groupby(["xk", "draw", "seed", "yr", "arm"]).m.mean().unstack("arm"); c["diff"] = 100 * (c.u4t2 - c.u3t1); c["diff_te1"] = 100 * (c.u4t2_te1 - c.u3t1)
    print(c["diff"].round(0).unstack("draw").to_string()); print("u4t2 - u3t1 ROI pts by means:", c.groupby("xk")[["diff", "diff_te1"]].agg(["mean", "std", "count", lambda v: (v > 0).sum()]).round(1).to_string())
    pc = R.groupby(["xk", "draw", "seed", "date", "arm"]).mp.mean().unstack("arm"); pc["d"] = pc.u4t2 - pc.u3t1; pc["d_te1"] = pc.u4t2_te1 - pc.u3t1; print("mean pct diff vs u3t1 by means:", pc.groupby("xk")[["d", "d_te1"]].agg(["mean", "sem"]).round(4).to_string())
    ps = pc.groupby(["xk", "date"])[["d", "d_te1"]].mean(); print("slate-clustered:", ps.groupby("xk").agg(["mean", "sem"]).round(4).to_string())
