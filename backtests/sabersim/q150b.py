"""Q150 report: per season, mean z of each attribute in top 0.1% / top 1% vs field (main Millys only = largest per date), and
lift = P(top 0.1% | category) / 0.1% for categorical attributes, pooled over contests."""
import os, pickle, collections
import numpy as np
import ssload
D = pickle.load(open(os.path.join(ssload.CACHE, "q150_attrs.pkl"), "rb"))
best = {}
for cid, v in D.items():
    if v["date"] not in best or v["entries"] > D[best[v["date"]]]["entries"]: best[v["date"]] = cid
main = [best[d] for d in sorted(best)]
Z = collections.defaultdict(lambda: collections.defaultdict(list)); LIFT = collections.defaultdict(lambda: collections.defaultdict(lambda: np.zeros(2)))
CAT = ("qb_wrte", "qb_rb", "bringback", "dst_vs_off", "flex_rb", "flex_te", "n_games", "max_game", "max_team", "n_own<5", "n_own<2", "n_own>25")
for cid in main:
    v = D[cid]; yr = v["date"][:4]; n = v["entries"]; pts = v["pts"]; rk = np.arange(n)
    for lab, q in (("0.1%", max(10, int(.001 * n))), ("1%", int(.01 * n))):
        for k, a in v["A"].items():
            sd = a.std() or 1; Z[(yr, lab)][k].append((a[:q].mean() - a.mean()) / sd)
    q = max(10, int(.001 * n)); top = rk < q
    for k in CAT:
        a = v["A"][k].astype(int)
        for c in np.unique(a):
            m = a == c; LIFT[(yr, k)][c] += (top[m].sum() / q, m.mean())
for lab in ("0.1%", "1%"):
    print(f"\nTop {lab} minus field, in field SDs (mean over main Millys; 2024 | 2025 | 2026)")
    for k in D[main[0]]["A"]:
        print(f"  {k:12}", " | ".join(f"{np.mean(Z[(y, lab)][k]):+.2f} (t {np.mean(Z[(y, lab)][k]) / (np.std(Z[(y, lab)][k]) / np.sqrt(len(Z[(y, lab)][k])) + 1e-9):+.1f})" for y in ("2024", "2025", "2026")))
print("\nLift of top 0.1% by category (share of top 0.1% / share of field), 2024 | 2025 | 2026")
for k in CAT:
    cs = sorted(set().union(*[LIFT[(y, k)].keys() for y in ("2024", "2025", "2026")]))
    print(f"  {k}: " + "; ".join(f"{c}: " + "/".join(f"{LIFT[(y, k)][c][0] / max(LIFT[(y, k)][c][1], 1e-9):.2f}" for y in ("2024", "2025", "2026")) + f" (field {np.mean([LIFT[(y, k)][c][1] / max(1, len([m for m in main if D[m]['date'][:4] == y])) for y in ('2024', '2025', '2026')]):.0%})" for c in cs))
print("\nmain contests:", len(main), {y: sum(D[m]["date"][:4] == y for m in main) for y in ("2024", "2025", "2026")})
