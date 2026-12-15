"""Q329b: H2 + Q flag only. argv: games.csv"""
src = open(__file__.replace("q329b.py", "q329.py")).read().split('FE["T"] =')[0]
exec(src)
FE["Q"] = ["z_value", "z_proj", "q"]; tr = D[D.season == 2024]
M = {"H2": (fit(tr, FE["H"]), FE["H"]), "H2+Q": (fit(tr, FE["Q"]), FE["Q"])}
print({p: np.round(v, 2).tolist() for p, v in M["H2+Q"][0].items()})
for y in (2024, 2025):
    d = D[D.season == y]; a = d.actual_own_milly
    qt = set(zip(d.date[d.q == 1], d.team[d.q == 1], d.pos[d.q == 1]))
    mt = np.array([(x, t, p) in qt and qq == 0 for x, t, p, qq in zip(d.date, d.team, d.pos, d.q)])
    for sub, m in [("all", np.ones(len(d), bool)), ("Q", d.q.values == 1), ("Q teammates same pos", mt)]:
        print(y, sub, m.sum(), " | ".join(f"{nm} mae {np.abs(pred(d, w, c)[m] - a[m]).mean():.3f} r {np.corrcoef(pred(d, w, c)[m], a[m])[0,1]:.3f}" for nm, (w, c) in M.items()))
