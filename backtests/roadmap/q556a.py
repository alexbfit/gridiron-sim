"""Q556 Showdown analysis: per arm means over contests x 3 selection sets; paired vs base (contest-clustered t); re-draw control; w/o best contest."""
import numpy as np, pandas as pd
df = pd.read_pickle("/home/user/q182/q556_sd.pkl"); df["cost"] = df.fee * 20; df["lbr"] = np.log10(df.best_rank / df.NF)
print("contests", df.cid.nunique(), "($3:", df[df.fee == 3].cid.nunique(), ")")
g = df.groupby("arm"); print(pd.DataFrame({"lbr": g.lbr.mean(), "g10": g.g10.mean(), "top1": g.top1.mean(), "wins": g.win.sum(), "roi": g.prize.sum() / g.cost.sum() - 1,
                                           "mp": g.mp.mean(), "bp": g.bp.mean()}).round(4).to_string())
def tst(j): s = j.groupby(level=0).mean(); return s.mean() / (s.std() / np.sqrt(len(s))) if s.std() > 0 else 0, s
K = df[df.arm == "base"].set_index(["cid", "draw"])
for arm in ("base1", "g1.0", "g1.0u2"):
    O = df[df.arm == arm].set_index(["cid", "draw"])
    for met in ("lbr", "g10", "top1", "bp", "mp", "prize"):
        j = (O[met] - K[met]).dropna(); t, s = tst(j); wo = s.drop(s.idxmax() if met not in ("lbr",) else s.idxmin())
        print(f"{arm:7s} - base {met:5s}: {j.mean():+.4f} (t {t:+.1f}); contests better {(s > 0).sum() if met != 'lbr' else (s < 0).sum()}/{len(s)}; w/o best {wo.mean():+.4f} (t {tst(pd.Series(wo.values, index=wo.index))[0]:+.1f})")
Kr = K.reset_index().pivot_table(index="cid", columns="draw", values=["lbr", "g10", "top1", "prize"])
for met in ("lbr", "g10", "top1", "prize"):
    print(f"control base set1/2 - set0 {met}: " + " ".join(f"{(Kr[(met, t)] - Kr[(met, 0)]).mean():+.4f} (t {tst(pd.Series((Kr[(met, t)] - Kr[(met, 0)]).values, index=Kr.index))[0]:+.1f})" for t in (1, 2)))
