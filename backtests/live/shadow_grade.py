"""Roadmap Q569 (info only): grade the PA shadow 20s on the real Play-Action standings, and keep a running paired comparison.

  python backtests/live/shadow_grade.py --shadow research/live/wk14/shadow20.json \\
      --standings backtests/fields/DK-2026-14-main_playaction_standings.csv.gz [--out CSV]

Per rule (the --shadow-out JSON from build_lineups: rank_<key> / q4 / g1.0, plus which was entered): best actual, its rank in the room,
gap to the real 10th, entries at or above the real 1,000th, mean field pct, and top-10 core hits (QB + up to 2 same-team WR/TE of each real
top-10 lineup, held whole by at least one of our 20; main's top10_anatomy definition). Points come from the standings' player FPTS table.
Rows append to /mnt/project-files/research/live/shadow20_grades.csv (re-running a slate replaces its rows). Then it prints, for each
rule vs the entered one, the mean paired difference over all graded slates with a 90% t interval."""
import argparse, csv, gzip, json, math, os, re
import numpy as np
OUT = "/mnt/project-files/research/live/shadow20_grades.csv"
COLS = ["slate", "rule", "entered", "best", "best_rank", "gap10", "c1k", "mean_pct", "core_hits", "n_cores", "room"]
POS = {"QB", "RB", "WR", "TE", "FLEX", "DST"}
T90 = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895, 8: 1.860, 9: 1.833, 10: 1.812, 15: 1.753, 20: 1.725, 30: 1.697}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\(\d+\)", "", s or "").strip().lower()).strip()


def parse_lineup(s):
    out, cur = [], None
    for t in (s or "").split():
        if t in POS:
            if cur:
                out.append(" ".join(cur))
            cur = []
        elif cur is not None:
            cur.append(t)
    if cur:
        out.append(" ".join(cur))
    return [norm(x) for x in out if x]


def read_standings(path):
    pts, top, fp = [], [], {}
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if (r.get("Points") or "").strip():
                pts.append((int(r["Rank"]), float(r["Points"]), r.get("Lineup", "")))
            if (r.get("Player") or "").strip() and (r.get("FPTS") or "").strip():
                fp[norm(r["Player"])] = float(r["FPTS"])
    pts.sort()
    return np.array([p for _, p, _ in pts]), [parse_lineup(l) for _, _, l in pts[:10]], fp


def core(names, players):
    info = {norm(k): v for k, v in players.items()}
    qb = next((n for n in names if info.get(n, {}).get("pos") == "QB"), None)
    if qb is None:
        return None
    mates = [n for n in names if n != qb and info.get(n, {}).get("pos") in ("WR", "TE") and info[n]["team"] == info[qb]["team"]]
    return frozenset([qb] + mates[:2]) if mates else None


def grade(shadow, standings):
    sh = json.load(open(shadow))
    pts, top10, fp = read_standings(standings)
    srt = np.sort(pts)[::-1]
    tenth, k1 = srt[min(9, len(srt) - 1)], srt[min(999, len(srt) - 1)]
    cores = [c for c in (core(l, sh["players"]) for l in top10) if c]
    rows = []
    for rule, lus in sh["rules"].items():
        nl = [[norm(n) for n in lu] for lu in lus]
        tot = np.array([sum(fp.get(n, 0.0) for n in lu) for lu in nl])
        b = float(tot.max())
        rows.append(dict(slate=sh["slate"], rule=rule, entered=int(rule == sh["entered"]), best=round(b, 2),
                         best_rank=int(np.searchsorted(-srt, -b, side="left") + 1), gap10=round(b - tenth, 2), c1k=int((tot >= k1).sum()),
                         mean_pct=round(float(np.mean([(srt < x).mean() for x in tot])), 4),
                         core_hits=sum(any(c <= set(lu) for lu in nl) for c in cores), n_cores=len(cores), room=len(srt)))
    return rows


def running(rows, metric="gap10"):
    by = {}
    for r in rows:
        by.setdefault(r["slate"], {})[r["rule"]] = r
    ent = {s: next((v for v in d.values() if int(v["entered"])), None) for s, d in by.items()}
    rules = sorted({r["rule"] for r in rows})
    out = []
    for rule in rules:
        for m in ("gap10", "core_hits", "mean_pct"):
            diffs = [float(d[rule][m]) - float(ent[s][m]) for s, d in by.items() if rule in d and ent[s] and ent[s]["rule"] != rule]
            if not diffs:
                continue
            n = len(diffs); mu = float(np.mean(diffs)); sd = float(np.std(diffs, ddof=1)) if n > 1 else float("nan")
            t = T90[max(k for k in T90 if k <= max(n - 1, 1))]; half = t * sd / math.sqrt(n) if n > 1 else float("nan")
            out.append(f"{rule} - entered, {m}: {mu:+.3f} over {n} slate(s), 90% CI {mu - half:+.3f} .. {mu + half:+.3f}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shadow", required=True)
    ap.add_argument("--standings", required=True)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    new = grade(a.shadow, a.standings)
    old = []
    if os.path.exists(a.out):
        old = [r for r in csv.DictReader(open(a.out)) if r["slate"] != new[0]["slate"]]
    allr = old + new
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(allr)
    for r in new:
        print(f"{r['slate']} {r['rule']:10s}{' (entered)' if r['entered'] else '':11s} best {r['best']} rank {r['best_rank']} gap10 {r['gap10']:+} "
              f"top-1000 {r['c1k']} mean pct {r['mean_pct']} cores {r['core_hits']}/{r['n_cores']}")
    for line in running(allr):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
