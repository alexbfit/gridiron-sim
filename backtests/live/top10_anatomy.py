"""Q553 weekly PA top-10 anatomy (info-only): how close did we get to the real top 10?

For each real top-10 lineup of the main-slate Play-Action standings (backtests/fields/DK-<yr>-<WW>-main_playaction_standings.csv.gz):
  closest   the nearest lineup (most shared players of 9) in our watch pool (data/pools/<slate>.json, ~1,000 lineups), in our saved
            ranked 50 (slate_lineups, rank order) and in the entered k3 t3x4+8 20 (= ranked #1-#11); g1.0 cover 20 when given
  missing   the top-10 lineup's players absent from that nearest pool lineup, with our projection and our rank by projection at
            the position (pool player table)
  core      the lineup's QB + up to 2 same-team pass catchers (QB+1 if that's its shape): did any pool / ranked-50 / k3-20 lineup hold all 3?
Rows append to /mnt/project-files/research/live/top10_anatomy.csv (one per slate x top-10 lineup); re-running a slate replaces
its rows.

  python backtests/live/top10_anatomy.py --slate DK-2026-13-main [--ranked50 ranked.json] [--cover20 cover.json] [--out CSV]

--ranked50: JSON {slate_key: [[site ids] x 50]} in rank order; default reads slate_lineups from Supabase (SUPABASE_URL + key, as jobs/).
--cover20: JSON {slate_key: [[site ids] x 20]} for roadmap's g1.0 cover selection (PR 32), when it exists for that week."""
import argparse, csv, gzip, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "jobs"))
OUT = "/mnt/project-files/research/live/top10_anatomy.csv"
POS = {"QB", "RB", "WR", "TE", "FLEX", "DST"}
COLS = ["slate", "field_rank", "points", "entry", "pool_best_overlap", "pool_best_rank", "in_ranked50_best", "ranked50_best_idx",
        "k3_20_best", "cover20_best", "missing", "core", "core_in_pool", "core_in_ranked50", "core_in_k3_20", "core_in_cover20"]


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\(\d+\)", "", s or "").strip().lower()).strip()


def parse_lineup(s):
    out, cur = [], None
    for t in s.split():
        if t in POS:
            if cur: out.append(" ".join(cur))
            cur = []
        elif cur is not None:
            cur.append(t)
    if cur: out.append(" ".join(cur))
    return [norm(x) for x in out if x]


def top10(path, n=10):
    rows = []
    for r in csv.reader(gzip.open(path, "rt", encoding="utf-8-sig")):
        if len(r) > 5 and r[0].strip().isdigit() and r[5].strip():
            rows.append((int(r[0]), float(r[4] or 0), r[2].split(" (")[0], parse_lineup(r[5])))
    rows.sort()
    return rows[:n]


def ranked50_db(slate_key):
    from common import fetch_all, get_client
    c = get_client(need_write=False)
    sid = c.table("slates").select("slate_id").eq("slate_key", slate_key).execute().data[0]["slate_id"]
    rows = fetch_all(c.table("slate_lineups").select("contest,idx,player_ids").eq("slate_id", sid).eq("source", "claude"), order=["contest", "idx"])
    return [r["player_ids"] for r in sorted((r for r in rows if r["contest"] == "gpp"), key=lambda r: r["idx"])]


def best(lu, cands):
    """(overlap, index) of the candidate (set of names) sharing the most names with lu; index is 0-based."""
    b = (-1, -1)
    for i, c in enumerate(cands):
        o = len(lu & c)
        if o > b[0]: b = (o, i)
    return b


def run(slate, ranked50=None, cover20=None):
    yr, wk = slate.split("-")[1:3]
    fp = os.path.join(ROOT, "backtests", "fields", f"{slate}_playaction_standings.csv.gz")
    pool = json.load(open(os.path.join(ROOT, "data", "pools", f"{slate}.json")))
    P = pool["players"]; nm = {i: norm(p["name"]) for i, p in P.items()}
    byname = {norm(p["name"]): p for p in P.values()}
    posrank = {}
    for pos in {p["pos"] for p in P.values()}:
        for r, p in enumerate(sorted((p for p in P.values() if p["pos"] == pos), key=lambda p: -p["proj"]), 1):
            posrank[norm(p["name"])] = r
    names = lambda ids: frozenset(nm.get(str(i), str(i)) for i in ids)
    pl = [names(L["ids"]) for L in pool["lineups"]]
    r50 = [names(x) for x in (ranked50 if ranked50 is not None else ranked50_db(slate))]
    k3 = r50[:11]
    cv = [names(x) for x in cover20] if cover20 else []
    out = []
    for rk, pts, who, L in top10(fp):
        S = frozenset(L)
        po, pi = best(S, pl); ro, ri = best(S, r50); ko, _ = best(S, k3); co = best(S, cv)[0] if cv else ""
        miss = sorted(S - pl[pi]) if pi >= 0 else sorted(S)
        miss_s = "; ".join(f"{byname[m]['name']} {byname[m]['pos']} {byname[m]['proj']:.1f} (#{posrank[m]} {byname[m]['pos']})" if m in byname
                           else f"{m} (in none of our pool lineups)" for m in miss)
        qb = [m for m in S if byname.get(m, {}).get("pos") == "QB"]
        core = ""
        if qb:
            t = byname[qb[0]]["team"]
            pc = [m for m in S if byname.get(m, {}).get("team") == t and byname[m]["pos"] in ("WR", "TE")]
            if pc:                                       # QB + up to 2 of his own pass catchers (QB+1 when that's all it has)
                core = frozenset([qb[0]] + sorted(pc, key=lambda m: -byname[m]["proj"])[:2])
        has = lambda C: (sum(core <= c for c in C) if core else "")
        out.append(dict(slate=slate, field_rank=rk, points=pts, entry=who, pool_best_overlap=po, pool_best_rank=pool["lineups"][pi].get("rank", pi + 1),
                        in_ranked50_best=ro, ranked50_best_idx=ri + 1, k3_20_best=ko, cover20_best=co, missing=miss_s,
                        core=" + ".join(byname[m]["name"] for m in sorted(core)) if core else "", core_in_pool=has(pl),
                        core_in_ranked50=has(r50), core_in_k3_20=has(k3), core_in_cover20=has(cv) if cv else ""))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slate", action="append", required=True)
    ap.add_argument("--ranked50"); ap.add_argument("--cover20"); ap.add_argument("--out", default=OUT)
    ap.add_argument("--print", action="store_true", help="print CSV rows to stdout (Actions runs, where the project folder isn't mounted)")
    a = ap.parse_args()
    R50 = json.load(open(a.ranked50)) if a.ranked50 else {}
    CV = json.load(open(a.cover20)) if a.cover20 else {}
    rows = []
    for s in a.slate:
        rows += run(s, R50.get(s), CV.get(s))
    for r in rows:
        print(f"{r['slate']} #{r['field_rank']:2} {r['points']:.2f} | pool best {r['pool_best_overlap']}/9 | ranked50 best {r['in_ranked50_best']}/9 "
              f"(#{r['ranked50_best_idx']}) | k3 20 best {r['k3_20_best']}/9 | core {r['core'] or '-'}: pool {r['core_in_pool']} r50 {r['core_in_ranked50']} "
              f"k3 {r['core_in_k3_20']} | missing: {r['missing']}")
    if a.print:
        w = csv.DictWriter(sys.stdout, fieldnames=COLS); w.writeheader(); w.writerows(rows); return
    old = list(csv.DictReader(open(a.out))) if os.path.exists(a.out) else []
    keep = [r for r in old if r["slate"] not in set(a.slate)]
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(keep + rows)
    print(f"wrote {len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
