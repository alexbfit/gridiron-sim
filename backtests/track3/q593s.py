import pandas as pd, numpy as np
D = pd.read_pickle("/mnt/project-files/research/q593/q593_lab.pkl"); rng = np.random.default_rng(0)
K = ["cid", "seed", "draw", "arm"]; b = D[D.tgt == "base"].set_index(K)
M = ["c01", "top10c", "s500", "prize", "g10"]
def ci(v):
    v = np.asarray(v); bs = v[rng.integers(0, len(v), (4000, len(v)))].mean(1); return v.mean(), np.percentile(bs, 5), np.percentile(bs, 95)
print("base per slate:", b.groupby("arm")[M].mean().round(3).to_string())
for arm in ("q4", "t3x4+8", "g1.0", "k3d20"):
    for (tg, a), g in D[(D.arm == arm) & (D.tgt != "base")].groupby(["tgt", "a"]):
        x = g.set_index(K); dd = (x[M] - b.loc[x.index, M]); dd["yr"] = x.yr; dd["date"] = x.date
        out = []
        for sub, h in (("all", dd), ("2024", dd[dd.yr == "2024"]), ("2025", dd[dd.yr == "2025"]), ("-11/30", dd[dd.date != "2025-11-30"])):
            s = h.groupby(level="cid")[M].mean()
            out.append(sub + " " + " ".join(f"{m} {ci(s[m])[0]:+.3f}[{ci(s[m])[1]:+.2f},{ci(s[m])[2]:+.2f}]" if m not in ("s500", "prize") else f"{m} {ci(s[m])[0]:+.0f}[{ci(s[m])[1]:+.0f},{ci(s[m])[2]:+.0f}]" for m in M))
        print(f"{arm:7s} {tg} a{a:.2f} | " + "\n" + "\n".join("   " + o for o in out))
