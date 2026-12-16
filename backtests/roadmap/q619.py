"""Q619 (from q618.py): salary-left band on t3x4+8 (ceiling 49.4K, floors 47.5K/48.5K) on the real PA board, copies counted; plus field dupes by salary used.
Old doc: Q618: geometric-mean ownership cap on t3x4+8 (props ctl pools seed 7, draw sets t1-t3), judged on the real PA board with copies counted
(prize() splits ties, so field duplicates of our lineups cost us). Own = SaberSim pre-lock proj_own_mme (no leak). Cap c = field percentile
(50/30/20) of the PA board's lineup geo-mean own on the same own scale. Arms: live, geo50, geo30, geo20."""
import os, re, glob, gzip, json, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from q279 import selc, d, prize
from q623 import LABS, base
LB = "/home/user/lb"; PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys, act, pm, pos = base(lab); pos_ = {k: j for j, k in enumerate(keys)}; date = str(lab["date"])[:10]
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    pf = sorted(glob.glob(f"{PL}/{date}_dk_*Main*.csv.gz"))
    if not len(rooms) or not pf: return []
    pa = rooms.sort_values("entries").iloc[-1].contest_id
    z = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{pa}.json.gz")); L = z["lineups"]
    posof = {k.split("|")[0]: k.split("|")[1] for k in z["player_exposures"] if not k.endswith("|All")}
    S = pd.concat([pd.read_csv(x) for x in pf]).drop_duplicates("pid"); S["k"] = [("dst" + t) if posof.get(p) == "DST" else (nm(n), t) for n, t, p in zip(S.name, S.team, S.pid)]
    po = dict(zip(S.pid, S.proj_own_mme.fillna(0))); ko = dict(zip(S.k, S.proj_own_mme.fillna(0)))
    kk = lambda i: ("dst" + P[i]["team"]) if P[i]["pos"] == "DST" else (nm(P[i]["name"]), P[i]["team"])
    own = np.array([max(ko.get(kk(i), np.nan), .1) if kk(i) in ko else np.nan for i in keys])
    if np.isnan(own).mean() > .05: return []
    own = np.nan_to_num(own, nan=.1)
    fg = np.array([np.exp(np.mean(np.log([max(po.get(p, .1), .1) for p in l["pids"]]))) for l in L if l["pids"] and None not in l["pids"]])
    pts = np.sort([float(l["points"] or 0) for l in L])[::-1]; pay = np.sort([float(l.get("payout") or 0) for l in L])[::-1]; n = len(pts); c01 = pts[max(int(.001 * n) - 1, 0)]
    pool = [tuple(c) for c in pickle.load(open(f"/home/user/t375p/pools/genlab_{cid}_7_400_orc0_u3t1.pkl", "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in pool])
    A = act[Lj].sum(1); geo = np.exp(np.log(own[Lj]).mean(1)); zz = np.load(f"/home/user/q516/draws_b/draws_{cid}.npz"); rows = []
    ssal = dict(zip(S.pid, S.salary)); FS = np.array([sum(ssal.get(p, 0) for p in l["pids"]) for l in L if l["pids"] and None not in l["pids"]])
    keyc = pd.Series(["|".join(sorted(l["pids"])) for l in L if l["pids"] and None not in l["pids"]]); cp = keyc.map(keyc.value_counts()).values - 1
    for lo_, hi_ in ((0, 47500), (47500, 48500), (48500, 49500), (49500, 49900), (49900, 50001)):
        m_ = (FS >= lo_) & (FS < hi_); rows.append(dict(date=date, yr=date[:4], draw="field", arm=f"F{lo_}", share=float(m_.mean()), copies=float(cp[m_].mean()) if m_.any() else np.nan))
    sal_ = np.array([sum(P[i]["salary"] for i in c) for c in pool])
    caps = {"live": (0, 50001), "b47.5": (47500, 49400), "b48.5": (48500, 49400), "c49.4": (0, 49400)}; fgp = {k: 0 for k in caps}
    for dn in ("t1", "t2", "t3"):
        Xd = zz[dn].T.astype(np.float32); X = Xd * (np.maximum(pm, .1) / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T; k3 = T.mean(0) + 3 * T.std(0)
        for arm, c in caps.items():
            ok = np.where((sal_ >= c[0]) & (sal_ <= c[1]))[0]
            if len(ok) < 30: rows.append(dict(date=date, yr=date[:4], draw=dn, arm=arm, npool=len(ok))); continue
            k50 = ok[np.array(selc([pool[j] for j in ok], k3[ok], 50))]; ix = k50[T38]; s = A[ix]; pz = prize(s, pts, pay)
            ties = int(sum(((pts > v - .005) & (pts < v + .005)).sum() for v in s))
            rows.append(dict(date=date, yr=date[:4], draw=dn, arm=arm, npool=len(ok), top10=int((s >= pts[9]).sum()), c01=int((s >= c01).sum()), prize=float(pz.sum()),
                             s500=float(pz[pz >= 500].sum()), g10=float(s.max() - pts[9]), ties=ties, geo=float(geo[ix].mean()), pct_geo=float((fg <= geo[ix].mean()).mean()), capfield=fgp[arm]))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, LABS): rows += r; print(len(rows), flush=True)
    os.makedirs("/mnt/project-files/research/q619", exist_ok=True); D = pd.DataFrame(rows); D.to_pickle("/mnt/project-files/research/q619/q619.pkl"); print(D.date.nunique())
