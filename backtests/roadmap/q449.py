"""Q449: Bayes clock re-seeded per room type from q449.pkl (props means, t3x4+8, 3 draw sets x seeds 7/11/13, 2024-25). Plan 3 main + 1 Sun-Mon.
Per type: prior N(e_type, PSD^2) on the pct edge, per-Sunday mean pct ~ N(.5 + e, sig_type^2). Bayes sizing: main rooms 3/2/1/0 at E[e] >= .06/.03/P(e>0)>=.25/else; Sun-Mon 1 if P(e>0) >= .25.
Worlds: lab / half / none (per-type shift null as q424q). Compared with fixed 3+1 and stop-only (Q424 pct OR Q407 ROI rule, per type). B in $60 units, 18 Sundays."""
import os, math, numpy as np, pandas as pd
df = pd.read_pickle(os.environ.get("IN", "/home/user/q182/q449.pkl")); df = df[df.yr.isin(["2024", "2025"])]; df = df[((df.kind == "main") & (df.plan == os.environ.get("MPLAN", "t3x4+8"))) | ((df.kind != "main") & (df.plan == "t3x4+8"))]; df["m"] = df.prize / df.cost; rng = np.random.default_rng(449)
PSD = float(os.environ.get("PSD", ".08")); TY = {}
for k in [x for x in ("main", "sunmon", "thumon") if x in set(df.kind)]:
    g = df[df.kind == k]; S = [(h.mp.values, h.m.values) for _, h in g.groupby(["date", "seed", "draw"])]; e = g.mp.mean() - .5; mu = g.m.mean()
    sig = np.std([v.mean() for v, _ in S]); TY[k] = dict(S=S, e=e, mu=mu, sig=sig)
    print(f"{k}: Sundays {len(S)}, pct edge {e:+.3f}, room mult {mu:.2f}, per-Sunday pct sd {sig:.3f}")
PCT = {4: .45, 8: .49, 16: .52}; ROI = {4: -.37, 8: -.18, 16: -.04}; Pz = lambda m, v: 1 - .5 * (1 + math.erf(-m / math.sqrt(2 * v)))
def season(world, rule, B):
    b = float(B); lo = b; st = {k: dict(m=TY[k]["e"], v=PSD ** 2, n=0, s1=0., p=0., c=0., stop=False) for k in TY}
    for t in range(18):
        for k, cap in [(a, b) for a, b in (("main", int(os.environ.get("MAINR", 3))), ("sunmon", 1), ("thumon", int(os.environ.get("THUR", 1)))) if a in TY]:
            T = TY[k]; x = st[k]; w = {"lab": 1, "half": .5, "none": 0}[world]; sh = T["e"] * (1 - w); sc = 1 + (.87 / T["mu"] - 1) * (1 - w)
            mp, mm = T["S"][rng.integers(len(T["S"]))]; mp = mp - sh; mm = mm * sc
            if rule == "fixed": R = cap
            elif rule.startswith("ladder"): lo_, hi_ = [float(x) for x in rule.split(":")[1:]]; R = cap if k != "main" else (1 if b < lo_ else (2 if b < hi_ else 3))
            elif rule == "stop": R = 0 if x["stop"] else cap
            else: R = min(cap, 3 if x["m"] >= .06 else (2 if x["m"] >= .03 else (1 if Pz(x["m"], x["v"]) >= .25 else 0)))
            R = int(min(R, b, len(mm)))
            if R <= 0: continue
            ix = rng.choice(len(mm), R, replace=False); pay = mm[ix].sum(); b += pay - R; lo = min(lo, b); x["p"] += pay; x["c"] += R
            obs = mp[ix].mean(); x["n"] += 1; x["s1"] += obs; vv = 1 / (1 / x["v"] + 1 / T["sig"] ** 2); x["m"] = vv * (x["m"] / x["v"] + (obs - .5) / T["sig"] ** 2); x["v"] = vv
            if rule == "stop" and x["n"] in PCT and (x["s1"] / x["n"] < PCT[x["n"]] or x["p"] / x["c"] - 1 < ROI[x["n"]]): x["stop"] = True
    return np.log(max(b, 1e-3) / B) / 18, lo <= B / 2, st["main"]["c"], st["sunmon"]["c"] + st.get("thumon", {"c": 0})["c"]
for B in (25, 50):
    for world in ("lab", "half", "none"):
        out = []
        for rule in os.environ.get("RULES", "fixed,stop,bayes").split(","):
            R = np.array([season(world, rule, B) for _ in range(5000)]); out.append(f"{rule}: growth {R[:,0].mean():+.2%}, P(-50%) {R[:,1].mean():.3f}, rooms main {R[:,2].mean():.0f} / SM {R[:,3].mean():.0f}")
        print(f"B {B} {world:4}: " + " | ".join(out))
