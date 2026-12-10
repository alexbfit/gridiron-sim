"""Q518: do real PA top-10 lineups lean on players whose same-position teammate was ruled out late (final injury report Q/D, then did not play)?
Real 2024-25 Sunday main slates (t375 labs -> slate), biggest $3 20-max room (PA). nflverse injuries (last report row per player-week) +
stats_player_week (no row = did not play). Per lineup: share of its QB/RB/WR/TE slots that are 'late-role' players. Compare top 10,
top 1%, the whole field, and our 20 (t3x4+8 of k3 / p999 from genlab seeds 7/11)."""
import os, sys, glob, gzip, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lateswap"))
import q427
N = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "LV": "LV"}.get(t, t)
PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; G = pd.read_csv("/tmp/games.csv")
inj = pd.concat([pd.read_csv(f"/home/user/inj/injuries_{y}.csv") for y in (2024, 2025)]); inj = inj[inj.game_type == "REG"]
inj = inj.sort_values("date_modified").groupby(["season", "week", "gsis_id"]).tail(1)
st = pd.concat([pd.read_csv(f"/home/user/nfv/stats_player_week_{y}.csv.gz", usecols=["player_id", "season", "week"]) for y in (2024, 2025)])
played = set(zip(st.season, st.week, st.player_id))
inj["played"] = [(s, w, p) in played for s, w, p in zip(inj.season, inj.week, inj.gsis_id)]
late = inj[inj.report_status.isin(["Questionable", "Doubtful"]) & ~inj.played & inj.position.isin(["QB", "RB", "WR", "TE"])]
lateQ = late[late.report_status == "Questionable"]
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    s = q427.prep(f)
    if s is None: continue
    day = s["date"]; gw = G[(G.gameday == day) & (G.game_type == "REG")]
    if not len(gw): continue
    season, week = int(gw.season.iloc[0]), int(gw.week.iloc[0])
    lw = late[(late.season == season) & (late.week == week)]; LT = {(N(t), p) for t, p in zip(lw.team, lw.position)}
    lq = lateQ[(lateQ.season == season) & (lateQ.week == week)]; LTq = {(N(t), p) for t, p in zip(lq.team, lq.position)}
    pf = [x for x in glob.glob(f"{PL}/{day}_dk_*Main*.csv.gz")]
    if not pf: continue
    pdf = pd.read_csv(pf[0]); pid = {r.pid: (N(r.team), r.pos if isinstance(r.pos, str) else "") for r in pdf.itertuples()}
    cid = q427.d[q427.d.contest_id == s["cid"]]; rooms = q427.d[(q427.d.slate_id == cid.slate_id.iloc[0]) & (q427.d.max_per_user == 20) & (q427.d.entry_fee == 3)]
    best = None
    for c in rooms.contest_id:
        Lb = json.load(gzip.open(f"/home/user/sslb/leaderboards/nfl/contest_{c}.json.gz"))["lineups"]
        if best is None or len(Lb) > len(best): best = Lb
    def share(pids, S):
        sk = [pid.get(p, ("", "")) for p in pids if p]; sk = [x for x in sk if x[1] in ("QB", "RB", "WR", "TE")]
        return sum(x in S for x in sk), len(sk)
    Lb = sorted(best, key=lambda l: -float(l["points"] or 0)); n = len(Lb)
    for name, S in (("QD", LT), ("Q", LTq)):
        sh = np.array([share(l["pids"] or [], S) for l in Lb], float); r = sh[:, 0] / np.maximum(sh[:, 1], 1); anyl = sh[:, 0] > 0
        k1 = max(10, int(.01 * n))
        row = dict(date=day, yr=season, n=n, kind=name, nlate=len(S), field=r.mean(), top10=r[:10].mean(), top1=r[:k1].mean(), any_field=anyl.mean(), any_top10=anyl[:10].mean(), any_top1=anyl[:k1].mean())
        # ours: k3 / p999 t3x4+8 from genlab seeds
        keys = s["keys"]; pos_ = {k: j for j, k in enumerate(keys)}; tp = [(N(s["P"][k]["team"]), s["P"][k]["pos"]) for k in keys]
        for arm in ("k3", "p999"):
            vals = []
            for seed in (7, 11):
                g = f"{q427.T375}/pools/genlab_{s['cid']}_{seed}_400_avg.pkl"
                if not os.path.exists(g): continue
                L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = s["D"][0][Lj].sum(1)
                sc = T.mean(1) + 3 * T.std(1) if arm == "k3" else np.quantile(T, .999, axis=1)
                k50 = q427.selc(L, sc, 50)
                for j in np.array(k50[:20])[q427.T38]:
                    sk = [tp[i] for i in Lj[j] if tp[i][1] in ("QB", "RB", "WR", "TE")]; vals.append(sum(x in S for x in sk) / len(sk))
            row[f"ours_{arm}"] = np.mean(vals) if vals else np.nan
        rows.append(row)
    print(day, n, len(LT), len(LTq), flush=True)
df = pd.DataFrame(rows); df.to_pickle("/home/user/q518.pkl"); pd.set_option("display.width", 250)
for k in ("QD", "Q"):
    x = df[df.kind == k]
    print(k, "slates", len(x), "mean late-role groups/slate", x.nlate.mean().round(1))
    print(x.groupby("yr")[["field", "top1", "top10", "ours_k3", "ours_p999", "any_field", "any_top1", "any_top10"]].mean().round(4))
    print("all", x[["field", "top1", "top10", "ours_k3", "ours_p999", "any_field", "any_top1", "any_top10"]].mean().round(4).to_dict())
    dd = x.top10 - x.field; print("top10 - field per slate: mean %.4f t %.2f ; top1 - field t %.2f" % (dd.mean(), dd.mean() / (dd.std() / np.sqrt(len(dd))), (x.top1 - x.field).mean() / ((x.top1 - x.field).std() / np.sqrt(len(x)))))
