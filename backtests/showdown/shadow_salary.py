"""Shadow grade (info only): would a partial "leave salary unspent" mix have beaten the live Showdown picks in this contest?

Rebuilds the live ranking from a build's saved outputs, forms the mixes tested on 12/12/2026 (project files
research/sd-salary-left/README.md) and grades each against the real DK standings: finish, top 1% / 0.1%, real copies, and a
split-adjusted prize index (the 12/3/2026 $1.2M payout curve scaled to the field; 1.0 = the field's average prize per entry).
Nothing here changes picks. One row per variant is appended to backtests/showdown/shadow_salary_ledger.csv.

  NFL   python backtests/showdown/shadow_salary.py --build out/showdown --standings contest-standings-123.zip --label 2026-12-14-MNF
        (needs players.csv + X.npy.gz from jobs/showdown.py; ranks by near97 like live)
  NBA   python backtests/showdown/shadow_salary.py --build data/sports/nba/<date>/showdown/<AWAY>-<HOME> --standings x.zip --rank mean --label ...

Variants: live; 20 entries with the last 2 / 4 / 6 swapped for the best lineups leaving $1,000+ (m2_l1k ...); 150 entries with
10 / 25 / 50 / 74% swapped for lineups leaving $1,000+ or $2,000+; tb2_tr = top 40 by the live rank, keep the 20 with the fewest
predicted copies (trained copies model, NFL only).
"""
import argparse, csv, gzip, io, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa: E401
import numpy as np
import showdown as sd

HERE = os.path.dirname(os.path.abspath(__file__)); CAP = 50000
LEDGER = os.path.join(HERE, "shadow_salary_ledger.csv")


def read_standings(path):
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path); text = z.read([n for n in z.namelist() if n.endswith(".csv")][0]).decode("utf-8-sig")
    elif path.endswith(".gz"):
        text = gzip.open(path, "rt", encoding="utf-8-sig").read()
    else:
        text = open(path, encoding="utf-8-sig").read()
    rows = list(csv.reader(io.StringIO(text)))[1:]
    def parse(lu):
        parts = re.split(r"\s*\b(CPT|FLEX|UTIL)\s+", " " + lu)[1:]
        cpt = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] == "CPT"]
        fl = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] != "CPT"]
        return (cpt[0] if cpt else None, tuple(fl))
    ents = [(float(r[4]), parse(r[5])) for r in rows if r[0] and len(r) > 5 and r[5] and r[4]]
    flex, cpt = {}, {}
    for r in rows:
        if len(r) > 10 and r[7]:
            (cpt if r[8].strip() == "CPT" else flex)[r[7].strip()] = float(r[10] or 0)
    # CPT rows show base points in some exports and 1.5x in others: keep the reading that reproduces the winner's score
    win, (wc, wf) = max(ents, key=lambda e: e[0])
    def tot(div): return 1.5 * (flex[wc] if wc in flex else cpt.get(wc, 0) / div) + sum(flex.get(x, cpt.get(x, 0) / div) for x in wf)
    div = 1.0 if abs(tot(1.0) - win) < abs(tot(1.5) - win) else 1.5
    pts = {n: v / div for n, v in cpt.items()}; pts.update(flex)
    return ents, pts


def variants(order, left, ctr):
    V = {}
    for n in (20, 150):
        o = order; V[(n, "live")] = o[:n]
        pools = {"l1k": o[left[o] >= 1000][:2 * n], "l2k": o[left[o] >= 2000][:2 * n]}
        for K in ((2, 4, 6) if n == 20 else (15, 38, 75, 111)):
            head = list(o[:n - K]); s = set(head)
            for nm, pool in pools.items():
                V[(n, f"m{K}_{nm}")] = np.array(head + [j for j in pool if j not in s][:K])
        if ctr is not None:
            top = o[:2 * n]; V[(n, "tb2_tr")] = top[np.argsort(ctr[top], kind="stable")[:n]]
    return V


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True, help="folder with players.csv (+ X.npy.gz for --rank near)")
    ap.add_argument("--standings", required=True); ap.add_argument("--label", required=True)
    ap.add_argument("--rank", default="near", choices=["near", "mean"]); ap.add_argument("--max-entries", type=int, default=20)
    ap.add_argument("--min-sal", type=int, default=44000); ap.add_argument("--no-ledger", action="store_true")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(os.path.join(a.build, "players.csv"), encoding="utf-8")))
    rows = [r for r in rows if float(r["proj"]) > 0]
    P = {r["name"]: dict(pos=r["pos"], team=r["team"], sal=int(float(r["salary"])), csal=int(float(r["cpt_salary"])), proj=float(r["proj"])) for r in rows}
    names = [r["name"] for r in rows]
    L, means, sals = sd.enumerate_lineups(P, names, a.min_sal); left = CAP - sals
    if a.rank == "near":
        X = np.load(gzip.open(os.path.join(a.build, "X.npy.gz"), "rb"))
        if X.shape[1] != len(names):
            raise SystemExit(f"X has {X.shape[1]} players, players.csv has {len(names)} with a projection")
        order = np.lexsort((-means, -sd.near_counts(X, L)))
    else:
        order = np.argsort(-means, kind="stable")
    ents, pts = read_standings(a.standings); N = len(ents)
    ctr = None
    if a.rank == "near":
        try:
            import field_model as fm
            ctr = fm.lineup_pf([P[n] for n in names], L, means, sals, field=N, max_entries=a.max_entries) * (N - 1)
        except Exception as e:
            print(f"trained copies model skipped: {e}")
    ix = {n: i for i, n in enumerate(names)}; miss = sorted(set(pts) - set(ix))
    act = np.array([pts.get(n, 0.0) for n in names])
    def code(c, F):
        F = np.sort(F, 1); k = c.astype(np.int64)
        for j in range(5): k = k * 64 + F[:, j]
        return k
    fl = np.array([[ix.get(c, -1)] + [ix.get(x, -1) for x in f] + [-1] * (5 - len(f)) for _, (c, f) in ents]); ok = (fl >= 0).all(1)
    u, cn = np.unique(code(fl[ok, 0], fl[ok, 1:]), return_counts=True); lc = code(L[:, 0], L[:, 1:])
    pos = np.searchsorted(u, lc); pos[pos >= len(u)] = 0; creal = np.where(u[pos] == lc, cn[pos], 0)
    f = np.sort(np.array([e[0] for e in ents]))[::-1]; q01 = f[max(N // 1000 - 1, 0)]; q1 = f[max(N // 100 - 1, 0)]
    T = json.load(open(os.path.join(HERE, "payout_curve_ref.json"))); M = max(b for _, b, _ in T); cur = np.zeros(M)
    for lo, hi, v in T: cur[lo - 1:hi] = v
    avg = cur.sum() / M
    def pidx(s):
        r = int((f > s + 1e-6).sum()); k = int((np.abs(f - s) <= 1e-6).sum())
        return cur[np.minimum((np.arange(r, r + k + 1) * M / N).astype(int), M - 1)].mean() / avg
    out = []
    for (n, nm), idx in variants(order, left, ctr).items():
        r = 1.5 * act[L[idx, 0]] + act[L[idx, 1:]].sum(1); rk = 1 + (f[None, :] > r[:, None] + 1e-6).sum(1); pz = np.array([pidx(v) for v in r])
        out.append(dict(label=a.label, field=N, rank=a.rank, n=n, variant=nm, prize_idx=round(float(pz.mean()), 3),
                        top_prize_idx=round(float(pz[r >= q01 - 1e-6].sum() / n), 3), best_finish=int(rk.min()), top10=int((rk <= 10).sum()),
                        top01=int((r >= q01 - 1e-6).sum()), top1=int((r >= q1 - 1e-6).sum()), copies_median=float(np.median(creal[idx])),
                        unique=int((creal[idx] == 0).sum()), left_avg=int(left[idx].mean()), best_pts=round(float(r.max()), 2)))
    print(f"{a.label}: {N:,} entries, winner {f[0]:.2f}, {len(L):,} legal lineups, {ok.mean():.1%} of field lineups inside our pool"
          + (f"; scored players not in our pool: {', '.join(miss[:8])}" if miss else ""))
    cols = list(out[0]); print("| " + " | ".join(cols[3:]) + " |"); print("|" + "---|" * len(cols[3:]))
    for o in out: print("| " + " | ".join(str(o[c]) for c in cols[3:]) + " |")
    if not a.no_ledger:
        new = not os.path.exists(LEDGER)
        with open(LEDGER, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            if new: w.writeheader()
            w.writerows(out)
    return out


if __name__ == "__main__":
    main()
