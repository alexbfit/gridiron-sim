"""Q423 live clock: grade our real entries per room from DK standings exports, append to the season tracker,
and print the Q407 / Q424 review status and the Q432 Bayes room count.

  python backtests/live/clock.py add --week 14 --slate sunmon --standings contest-standings-<id>.zip [--fee 3] [--me ablakes524]
  python backtests/live/clock.py status

Per room: our entries' mean field percentile (share of the OTHER entries we beat, ties half; .5 = no edge), top-1% count,
and ROI on the contest_sim "gpp" payout curve at the room's size and fee (an estimate: DK's real payout table isn't in
the export, so put real winnings in with --winnings when known). Tracker: /mnt/project-files/research/live/clock.csv.
Rules (roadmap): Q424 percentile review if the running mean pct < .45 / .49 / .52 after 4 / 8 / 16 Sundays; Q407 ROI review
if running ROI < -37 / -18 / -4 / +6% after 4 / 8 / 16 / 32; Q432 Bayes prior e ~ N(.086, .08^2), each Sunday's mean
pct ~ N(.5 + e, .19^2); rooms 3 if E[e] >= .06, 2 if >= .03, 1 if P(e > 0) >= .25, else 0."""
import argparse, csv, io, math, os, re, sys, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jobs"))
TRACK = os.environ.get("CLOCK_FILE", "/mnt/project-files/research/live/clock.csv")
COLS = ["week", "slate", "contest_id", "field", "fee", "n_ours", "mean_pct", "top1", "best_rank", "winnings", "roi_pct", "winnings_src"]


def read_standings(path):
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path); name = [n for n in z.namelist() if n.endswith(".csv")][0]
        text = z.read(name).decode("utf-8-sig")
    else:
        import gzip
        op = gzip.open if path.endswith(".gz") else open
        text = op(path, "rt", encoding="utf-8-sig").read()
    rows = []
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 5 or not r[0].strip().isdigit():
            continue
        rows.append((int(r[0]), r[2].strip(), float(r[4] or 0)))
    return rows


def grade(rows, me, fee, payout="gpp"):
    pts = sorted((p for _, _, p in rows), reverse=True); n = len(pts)
    ours = [(rk, p) for rk, nm, p in rows if nm.split(" (")[0].lower() == me.lower()]
    if not ours:
        raise SystemExit(f"no entries for {me} in the standings")
    import bisect
    asc = sorted(pts)
    pct = []
    for _, p in ours:
        lo = bisect.bisect_left(asc, p); hi = bisect.bisect_right(asc, p)
        beat = lo + 0.5 * (hi - lo - 1)            # others below us, ties (minus ourselves) half
        pct.append(beat / max(n - 1, 1))
    cut1 = pts[max(int(0.01 * n) - 1, 0)]
    try:
        from contest_sim import payout_fn
        import numpy as np
        pay = payout_fn(payout, n, fee); won = float(np.sum(pay(np.array([rk for rk, _ in ours], dtype=float))))
        src = f"{payout} curve"
    except Exception as e:  # noqa: BLE001
        won, src = float("nan"), f"no curve ({e.__class__.__name__})"
    return dict(field=n, n_ours=len(ours), mean_pct=sum(pct) / len(pct), top1=sum(p >= cut1 for _, p in ours),
                best_rank=min(rk for rk, _ in ours), winnings=won, winnings_src=src)


def load():
    if not os.path.exists(TRACK):
        return []
    return list(csv.DictReader(open(TRACK)))


# Review lines (mean field pct of the 20 below which the lab edge is in doubt) at 4 / 8 / 16 / 32 Sundays, and Bayes priors
# (mean pct edge, per-Sunday pct sd). Sources: main-only Q424 (.45/.49/.52; 32 not given) and Q432 prior N(.086, .08^2), sd .19;
# all rooms and Sun-Mon-only from roadmap Q479 (ppfix re-run, 12/9 23:44Z): Sun-Mon edge +.132, room multiple 1.32, sd .173.
LINES = {"main": {4: .45, 8: .49, 16: .52}, "sunmon": {4: .494, 8: .531, 16: .561, 32: .581},
         "all": {4: .473, 8: .512, 16: .540, 32: .559}}
PRIOR = {"main": (.086, .08, .19), "sunmon": (.132, .08, .173), "all": (.086, .08, .19)}
ROI_LINES = {4: -37, 8: -18, 16: -4, 32: 6}   # Q407 (main rooms)


def bayes(sundays, m0=.086, s0=.08, s=.19):
    prec = 1 / s0 ** 2; mu = m0 * prec
    for x in sundays:
        prec += 1 / s ** 2; mu += (x - .5) / s ** 2
    m, sd = mu / prec, prec ** -.5
    p = 0.5 * (1 + math.erf(m / (sd * math.sqrt(2))))
    rooms = 3 if m >= .06 else 2 if m >= .03 else 1 if p >= .25 else 0
    return m, sd, p, rooms


def status():
    R = [r for r in load() if not r["slate"].endswith("-shadow")]
    if not R:
        print("no Sundays graded yet"); return
    for grp in ("all", "main", "sunmon"):
        rs_ = [r for r in R if grp == "all" or r["slate"] == grp]
        if not rs_: continue
        wk = {}
        for r in rs_:
            wk.setdefault(r["week"], []).append(r)
        per = []
        for w, rs in sorted(wk.items(), key=lambda t: int(t[0])):
            n = sum(int(r["n_ours"]) for r in rs)
            per.append((w, sum(float(r["mean_pct"]) * int(r["n_ours"]) for r in rs) / n,
                        sum(float(r["winnings"]) for r in rs if r["winnings"] not in ("", "nan")), sum(float(r["fee"]) * int(r["n_ours"]) for r in rs)))
        N = len(per); mp = sum(x for _, x, _, _ in per) / N; won = sum(w for *_, w, _ in per); paid = sum(f for *_, f in per)
        roi = 100 * (won - paid) / paid if paid else float("nan")
        print(f"[{grp}] {N} Sundays: mean pct {mp:.3f}, ROI {roi:+.1f}%")
        for w, x, wn, f in per:
            print(f"   week {w}: mean pct {x:.3f}  winnings ${wn:.2f} on ${f:.2f}")
        for k, t in LINES[grp].items():
            if N >= k: print(f"   pct review at {k}: {'REVIEW' if mp < t else 'ok'} (line {t})")
        if grp == "main":
            for k, t in ROI_LINES.items():
                if N >= k: print(f"   Q407 ROI at {k}: {'REVIEW' if roi < t else 'ok'} (line {t:+}%)")
        m0, s0, s = PRIOR[grp]
        m, sd, p, rooms = bayes([x for _, x, _, _ in per], m0, s0, s)
        print(f"   Bayes: E[edge] {m:+.3f} (sd {sd:.3f}), P(edge > 0) {p:.2f}" + (f" -> main rooms next Sunday: {rooms}" if grp == "main" else f" -> keep playing: {'yes' if rooms else 'review'}"))


ARMS = os.environ.get("ARMS_FILE", "/mnt/project-files/research/live/arms.csv")
ACOLS = ["week", "arm", "slate", "metric", "value", "baseline", "verdict", "note"]


def arm_add(a):
    os.makedirs(os.path.dirname(ARMS), exist_ok=True)
    R = list(csv.DictReader(open(ARMS))) if os.path.exists(ARMS) else []
    R = [r for r in R if not (r["week"] == str(a.week) and r["arm"] == a.arm and r["slate"] == a.slate and r["metric"] == a.metric)]
    R.append(dict(week=a.week, arm=a.arm, slate=a.slate, metric=a.metric, value=a.value, baseline=a.baseline, verdict=a.verdict, note=a.note))
    with open(ARMS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ACOLS); w.writeheader(); w.writerows(R)


def arm_status():
    """Q454: pooled grade per arm and metric across weeks (mean of arm - baseline, weeks above baseline, verdict counts)."""
    if not os.path.exists(ARMS):
        print("no arm rows yet"); return
    g = {}
    for r in csv.DictReader(open(ARMS)):
        g.setdefault((r["arm"], r["metric"]), []).append(r)
    for (arm, met), rs in sorted(g.items()):
        d = [float(r["value"]) - float(r["baseline"]) for r in rs if r["baseline"] not in ("", None)]
        v = {}
        for r in rs: v[r["verdict"]] = v.get(r["verdict"], 0) + 1
        print(f"{arm:24} {met:14} weeks {len(rs):2}  mean diff {sum(d) / len(d) if d else float('nan'):+.3f}  above {sum(x > 0 for x in d)}/{len(d)}  {v}")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("add"); a.add_argument("--week", type=int, required=True); a.add_argument("--slate", required=True)
    a.add_argument("--standings", required=True); a.add_argument("--fee", type=float, default=3.0)
    a.add_argument("--me", default=os.environ.get("DK_USERNAME", "ablakes524")); a.add_argument("--winnings", type=float)
    sp.add_parser("status")
    b = sp.add_parser("arm", help="Q454: record one arm's graded value for a week (shadow arms, TNF variants)")
    b.add_argument("--week", type=int, required=True); b.add_argument("--arm", required=True); b.add_argument("--slate", required=True)
    b.add_argument("--metric", required=True, help="e.g. top1_picks, mean_pct, roi"); b.add_argument("--value", type=float, required=True)
    b.add_argument("--baseline", type=float); b.add_argument("--verdict", default=""); b.add_argument("--note", default="")
    sp.add_parser("arms")
    args = ap.parse_args()
    if args.cmd == "status":
        return status()
    if args.cmd == "arm":
        return arm_add(args)
    if args.cmd == "arms":
        return arm_status()
    g = grade(read_standings(args.standings), args.me, args.fee)
    if args.winnings is not None:
        g["winnings"], g["winnings_src"] = args.winnings, "real"
    paid = args.fee * g["n_ours"]
    m = re.findall(r"\d{6,}", os.path.basename(args.standings)); cid = max(m, key=len) if m else os.path.basename(args.standings)
    row = dict(week=args.week, slate=args.slate, contest_id=cid, fee=args.fee, roi_pct=round(100 * (g["winnings"] - paid) / paid, 1), **g)
    os.makedirs(os.path.dirname(TRACK), exist_ok=True)
    R = [r for r in load() if r["contest_id"] != str(cid)] + [{k: row[k] for k in COLS}]
    with open(TRACK, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(R)
    print({k: row[k] for k in COLS}); status()


if __name__ == "__main__":
    main()
