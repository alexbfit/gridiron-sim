"""Q620 shark comparison: our replayed PA entries (t3x4+8, ctl props pools seed 7, draw set t1) vs max-entry users, Q188 sharks and the public
on the same real $3 20-max PA board (24 lab slates 2024-25). Per lineup: field copies (identical 9-player sets on the board), SS projection,
salary left, own sum and geo-mean (room's own exposure), QB stack size and bring-backs, finish percentile. Only aggregates are kept."""
import os, re, glob, gzip, json, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from q279 import selc, d
from q623 import LABS, base
LB = "/home/user/lb"; PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
season = lambda s: int(s[:4]) if int(s[5:7]) >= 8 else int(s[:4]) - 1
def agg24(cid):
    try: L = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]
    except Exception: return None
    df = pd.DataFrame([(l["username"], l["rank"]) for l in L], columns=["u", "r"]); N = len(df); df["r"] = df.r.fillna(N)
    return df.assign(t1=df.r <= .01 * N).groupby("u").agg(n=("r", "size"), t1=("t1", "sum"))
def sharks():
    f = "/home/user/q620/sharks.pkl"
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    ix = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str}); ix = ix[(ix.game_type == "Classic") & ix.slate_name.str.contains("Main")]
    ix = ix[[season(x) == 2024 for x in ix.date]]
    with Pool(6) as p: parts = [g for g in p.imap_unordered(agg24, ix.contest_id) if g is not None]
    a = pd.concat(parts).groupby(level=0).sum(); s = set(a[(a.n >= 300) & (a.t1 / a.n >= .02)].index); pickle.dump(s, open(f, "wb")); return s
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys, act, pm, pos = base(lab); pos_ = {k: j for j, k in enumerate(keys)}; date = str(lab["date"])[:10]
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    if not len(rooms): return None
    pa = rooms.sort_values("entries").iloc[-1].contest_id
    pf = sorted(glob.glob(f"{PL}/{date}_dk_*Main*.csv.gz"))
    if not pf: return None
    z = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{pa}.json.gz")); L = z["lineups"]; N = len(L)
    own = {k.split("|")[0]: v for k, v in z["player_exposures"].items() if k.endswith("|All")}; posof = {}
    for k in z["player_exposures"]:
        p_, q = k.split("|")
        if q != "All": posof[p_] = q
    S = pd.concat([pd.read_csv(x) for x in pf]).drop_duplicates("pid"); S["k"] = [("dst" + t) if posof.get(p) == "DST" else (nm(n), t) for n, t, p in zip(S.name, S.team, S.pid)]
    sal = dict(zip(S.pid, S.salary)); proj = dict(zip(S.pid, S.proj.fillna(0))); team = dict(zip(S.pid, S.team)); opp = dict(zip(S.pid, S.opp))
    k2pid = dict(zip(S.k, S.pid)); kk = lambda i: ("dst" + P[i]["team"]) if P[i]["pos"] == "DST" else (nm(P[i]["name"]), P[i]["team"])
    pool = [tuple(c) for c in pickle.load(open(f"/home/user/t375p/pools/genlab_{cid}_7_400_orc0_u3t1.pkl", "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in pool])
    z = np.load(f"/home/user/q516/draws_b/draws_{cid}.npz"); Xd = z["t1"].T.astype(np.float32); X = Xd * (np.maximum(pm, .1) / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
    k3 = T.mean(0) + 3 * T.std(0); ours = [pool[j] for j in np.array(selc(pool, k3, 50))[T38]]
    ours = [[k2pid.get(kk(i)) for i in c] for c in ours]
    if any(None in c for c in ours): return dict(cid=cid, date=date, err="unmapped")
    F = pd.DataFrame(dict(u=[l["username"] for l in L], r=[l["rank"] or N for l in L], key=["|".join(sorted(map(str, l["pids"] or []))) for l in L], pids=[[p for p in (l["pids"] or []) if p] or ["x"] for l in L]))
    cnt = F.key.value_counts(); F["copies"] = F.key.map(cnt) - 1
    O = pd.DataFrame(dict(u="__ours__", r=np.nan, key=["|".join(sorted(c)) for c in ours], pids=ours)); O["copies"] = O.key.map(cnt).fillna(0)
    def traits(pids):
        qb = [p for p in pids if posof.get(p) == "QB"]; qb = qb[0] if qb else pids[0]
        mates = sum(team.get(p) == team.get(qb) and p != qb and posof.get(p) != "DST" for p in pids); bb = sum(team.get(p) == opp.get(qb) and posof.get(p) != "DST" for p in pids)
        o = np.array([max(own.get(p, 0), 1e-4) for p in pids])
        return (sum(proj.get(p, 0) for p in pids), 50000 - sum(sal.get(p, 0) for p in pids), o.sum(), np.exp(np.log(o).mean()), mates, bb)
    for D_ in (F, O):
        t = np.array([traits(p) for p in D_.pids]); D_["proj"], D_["left"], D_["own"], D_["geo"], D_["mates"], D_["bb"] = t.T
    O["r"] = [1 + (F.drop_duplicates("key").set_index("key").r.get(k, np.nan)) for k in O.key]  # rank only if a field copy exists
    by = F.groupby("u").size(); F["grp"] = np.where(F.u.isin(SH), "shark", np.where(F.u.map(by) >= 20, "max20", "public")); O["grp"] = "ours"
    A = pd.concat([F, O]); A["pct"] = A.r / N
    A["projz"] = (A.proj - F.proj.mean()) / F.proj.std()
    g = A.groupby("grp").agg(n=("copies", "size"), copies=("copies", "mean"), uniq=("copies", lambda x: (x == 0).mean()), proj=("proj", "mean"), projz=("projz", "mean"),
                             left=("left", "mean"), own=("own", "mean"), geo=("geo", "mean"), mates=("mates", "mean"), bb=("bb", "mean"), pct=("pct", "median"))
    fq = {c: float((F[c] <= O[c].mean()).mean()) for c in ("copies", "proj", "left", "own", "geo")}
    return dict(cid=cid, pa=pa, date=date, N=N, g=g, fieldpct_of_ours=fq)
SH = sharks()
if __name__ == "__main__":
    print("sharks", len(SH), flush=True); out = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, LABS):
            if r: out.append(r); print(r["date"], r.get("N"), r.get("err", ""), flush=True)
    pickle.dump(out, open("/home/user/q620/q620.pkl", "wb"))
