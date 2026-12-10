"""Q423 live clock: grade our real entries per room from DK standings exports, append to the season tracker,
and print the Q407 / Q424 review status and the Q432 Bayes room count.

  python backtests/live/clock.py add --week 14 --slate sunmon --standings contest-standings-<id>.zip [--fee 3] [--me ablakes524]
  python backtests/live/clock.py status
  python backtests/live/clock.py shadow --week 14 --standings <zip> --log sunmon-shadow.log    (Q548 k3 shadow vs live)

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


def read_player_points(path):
    """DK standings export, right-hand block: Player, Roster Position, %Drafted, FPTS (one row per player)."""
    text = (zipfile.ZipFile(path).read([n for n in zipfile.ZipFile(path).namelist() if n.endswith(".csv")][0]).decode("utf-8-sig")
            if path.endswith(".zip") else open(path, encoding="utf-8-sig").read())
    pts = {}
    for r in csv.reader(io.StringIO(text)):
        if len(r) >= 11 and r[7].strip() and r[7].strip() != "Player":
            try: pts[r[7].strip()] = float(r[10] or 0)
            except ValueError: pass
    return pts


def read_sh(path, key):
    """'SH <key> <i> proj .. k3 .. | id:name, ...' lines from the sunmon-shadow log, in rank order -> list of name lists."""
    out = []
    for line in open(path):
        m = re.match(r"\s*(?:\S+\s+)?SH (\S+)\s+(\d+) .*?\| (.*)$", line.rstrip())
        if m and m.group(1) == key:
            out.append((int(m.group(2)), [x.split(":", 1)[1].strip() for x in m.group(3).split(", ")]))
    return [n for _, n in sorted(out)]


PLAN20 = (0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10)   # t3x4+8


def shadow_pct(lineups, pts, field_pts):
    """Mean field percentile of the t3x4+8 20 built from these (ranked) lineups, vs the real field (ties half)."""
    import bisect
    asc = sorted(field_pts); n = len(asc); miss = set()
    sc = []
    for L in lineups:
        for nm in L:
            if nm not in pts: miss.add(nm)
        sc.append(sum(pts.get(nm, 0.0) for nm in L))
    pc = []
    for i in PLAN20[:sum(1 for i in PLAN20 if i < len(sc))]:
        lo = bisect.bisect_left(asc, sc[i]); hi = bisect.bisect_right(asc, sc[i])
        pc.append((lo + 0.5 * (hi - lo)) / n)
    return sum(pc) / len(pc), sc, miss


def shadow(a):
    """Q548: grade a no-entry rank shadow (default k3) next to the live entries on the same room's standings."""
    rows = read_standings(a.standings); pts = read_player_points(a.standings)
    live = grade(rows, a.me, a.fee)
    fp = [p for _, _, p in rows]
    sh, sc, miss = shadow_pct(read_sh(a.log, a.key), pts, fp)
    rb = read_sh(a.log, a.rebuild) if a.rebuild else []
    rbp = shadow_pct(rb, pts, fp)[0] if rb else float("nan")
    if miss: print(f"WARNING: {len(miss)} shadow players not in the standings player list (scored 0): {sorted(miss)[:8]}")
    d = sh - live["mean_pct"]
    print(f"week {a.week} {a.slate}: live mean pct {live['mean_pct']:.3f} | {a.key} shadow {sh:.3f} (diff {d:+.3f}) | {a.rebuild} rebuild {rbp:.3f}")
    a.arm, a.metric, a.value, a.baseline = a.arm or f"{a.slate}_{a.key}_shadow", "mean_pct", round(sh, 4), round(live["mean_pct"], 4)
    a.verdict = "above" if d > 0 else "below"
    a.note = f"paired diff {d:+.4f}; {a.rebuild} rebuild {rbp:.4f}; shadow best pts {max(sc):.2f}" if sc else ""
    arm_add(a); arm_status()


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
        md = sum(d) / len(d) if d else float("nan")
        se = (sum((x - md) ** 2 for x in d) / (len(d) - 1) / len(d)) ** .5 if len(d) > 1 else float("nan")
        ci = f"  90% CI {md - 1.645 * se:+.3f}..{md + 1.645 * se:+.3f}" if len(d) > 1 else ""
        flag = "  <-- shadow leads (CI above 0 after 8+ weeks): review the live key" if len(d) >= 8 and md - 1.645 * se > 0 else ""
        print(f"{arm:24} {met:14} weeks {len(rs):2}  mean diff {md:+.3f}  above {sum(x > 0 for x in d)}/{len(d)}{ci}  {v}{flag}")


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
    c = sp.add_parser("shadow", help="Q548: grade a no-entry rank shadow (sunmon-shadow log SH lines) vs the live entries in that room")
    c.add_argument("--week", type=int, required=True); c.add_argument("--slate", default="sunmon"); c.add_argument("--standings", required=True)
    c.add_argument("--log", required=True, help="sunmon-shadow job log (text with SH lines)"); c.add_argument("--key", default="k3")
    c.add_argument("--rebuild", default="proj", help="the live key's rebuild in the same log (reproduction check); '' to skip")
    c.add_argument("--arm", default="", help="default <slate>_<key>_shadow, e.g. sunmon_k3_shadow")
    c.add_argument("--fee", type=float, default=3.0); c.add_argument("--me", default=os.environ.get("DK_USERNAME", "ablakes524"))
    args = ap.parse_args()
    if args.cmd == "status":
        return status()
    if args.cmd == "arm":
        return arm_add(args)
    if args.cmd == "arms":
        return arm_status()
    if args.cmd == "shadow":
        return shadow(args)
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
