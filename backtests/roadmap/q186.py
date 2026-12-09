"""Q186 (game theory): the split cost near the public optimum, on the real Millionaire boards (ssload fields, 2024-25 + 2026).
Per lineup: SS projection total (pre-lock public projection) -> percentile within the field; real copies (identical 9-player sets).
Payout per entry vs the payout a SOLO entry at that score would get (pay[best rank of the tied group]), from the contest's payout
curve (leaderboard). Reported by projection-percentile bucket, overall and for top-1% finishers. Also: our genlab live-150 picks'
modelled copies are ~0 (Q176), so this sizes what a 'distance from public optimum' term could ever recover."""
import os, sys, json, gzip, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
LB = "/home/user/lb"; rows = []
for r in ssload.index():
    if "Main" not in r["slate_name"] or int(r["entries"]) < 20000: continue
    f = f"{LB}/leaderboards/nfl/contest_{r['contest_id']}.json.gz"
    if not os.path.exists(f): continue
    L = json.load(gzip.open(f))["lineups"]; pay_by_rank = np.zeros(len(L) + 2)
    for l in L:
        if l["rank"] and l["rank"] <= len(L): pay_by_rank[int(l["rank"])] = max(pay_by_rank[int(l["rank"])], l["payout"] or 0)
    pay = np.maximum.accumulate(pay_by_rank[1:len(L) + 1][::-1])[::-1]  # pay[rank-1], non-increasing
    z = ssload.field(r); P = z["P"]; pts = np.asarray(z["pts"]); pl = z["pl"]
    proj = np.nan_to_num(np.array([p["proj"] for p in pl], float)); pr = proj[P].sum(1)
    key = np.sort(P, 1); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); cp = cnt[inv.ravel()]
    o = np.argsort(-pts); ps = pts[o]; first = np.searchsorted(-ps, -pts, "left"); last = np.searchsorted(-ps, -pts, "right")  # tie block per score
    cs = np.concatenate([[0], np.cumsum(pay[:len(ps)])]); per = (cs[np.minimum(last, len(ps))] - cs[first]) / np.maximum(last - first, 1)
    solo = pay[np.minimum(first, len(pay) - 1)]
    pct = pd.Series(pr).rank(pct=True, method="first").values
    top1 = first < .01 * len(ps)
    rows.append(pd.DataFrame(dict(date=r["date"], yr=r["date"][:4] if int(r["date"][5:7]) >= 8 else str(int(r["date"][:4]) - 1), N=len(ps),
                                  pctb=pd.cut(1 - pct, [-1, .001, .01, .05, .2, 1], labels=["top .1%", ".1-1%", "1-5%", "5-20%", "rest"]),
                                  copies=cp, per=per, solo=solo, top1=top1)))
    print(r["date"], r["entries"], "dup share", round(float((cp > 1).mean()), 3), flush=True)
D = pd.concat(rows, ignore_index=True); D.to_pickle(f"{B}/roadmap/q186.pkl"); pd.set_option("display.width", 200)
for yr, d in D.groupby("yr"):
    print(f"\n== season {yr}: {d.date.nunique()} Millys, {len(d)} entries")
    g = d.groupby("pctb", observed=True).agg(share=("copies", "size"), copies=("copies", "mean"), dup=("copies", lambda c: (c > 1).mean()))
    g["share"] /= len(d)
    t = d[d.top1].groupby("pctb", observed=True).agg(n_top1=("per", "size"), per=("per", "sum"), solo=("solo", "sum"))
    t["split_cost"] = 1 - t.per / t.solo
    print(g.join(t[["n_top1", "split_cost"]]).round(4).to_string())
    a = d[d.top1]; print(f"all top-1% entries: split cost {1 - a.per.sum() / a.solo.sum():.4f}; top-1% hit rate by bucket ->",
                        (d.groupby('pctb', observed=True).top1.mean() / d.top1.mean()).round(2).to_dict())
