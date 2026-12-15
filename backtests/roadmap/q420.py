"""Q420: execution audit. Alex's entered PA lineups (standings, wk 10-13) vs the replay builds (cache/weekly pool_W_<seed> kept-50, rank order). Lineups as sorted player-name sets."""
import gzip, csv, pickle, re, os, numpy as np
ME = "ablakes524"; C = "/home/user/gridiron-sim/backtests/cache/weekly"
SL = re.compile(r"\b(QB|RB|WR|TE|FLEX|DST)\b ")
def parse(s): return frozenset(x.strip() for x in SL.split(" " + s)[2::2])
for w in (10, 11, 12, 13):
    rows = [r for r in csv.reader(gzip.open(f"DK-2026-{w}-main_playaction_standings.csv.gz", "rt", encoding="utf-8-sig")) if r and r[0].isdigit()]
    mine = [parse(r[5]) for r in rows if r[2].startswith(ME + " ")]; uniq = set(mine)
    for seed in (7, 11, 13):
        f = f"{C}/pool_{w}_{seed}.pkl"
        if not os.path.exists(f): continue
        b = pickle.load(open(f, "rb")); P = b.get("players") or pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb"))["players"]
        names = lambda l: frozenset(P[i]["name"].replace(" Jr.", " Jr.") for i in l)
        kept = [names(l) for l in b["kept"]]; cands = set(names(l) for l in b["cands"])
        def ov(a): return max(len(a & k) for k in kept)
        print(f"wk {w} seed {seed}: entered {len(mine)} ({len(uniq)} unique); in kept-50 {sum(u in kept for u in uniq)}, in kept[:20] {sum(u in kept[:20] for u in uniq)}, in the 400 pool {sum(u in cands for u in uniq)}; mean best player overlap with a kept lineup {np.mean([ov(u) for u in uniq]):.1f}/9")
    print(f"  sample entered: {sorted(next(iter(uniq)))}")
