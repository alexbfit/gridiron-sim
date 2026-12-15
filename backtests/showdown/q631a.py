"""Q631 part 1: does the trained copies model (jobs/field_model.py, PR 47, fit on 2024 boards) know WHICH lineups the real field
duplicates on held-out 2026 boards? Players and means are the live pre-lock table printed by the showdown workflow log.
Boards: MNF 12/14 PIT@JAX (198706634 59K, 198706651 SE 9.5K), TNF 12/10 MIN@NE (198629236 79K).
Metrics (q140c): Spearman(model copies, real copies) over the model top 200; share of the real top-20 most-copied lineups inside the
model's top 50; plus overall Spearman on lineups with >= 1 real copy, and P(real >= 5 | model top 200).
argv: fm_dir (holds jobs/field_model.py + models) then pairs of log:standings_csv:field:max_entries."""
import os, sys, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(sys.argv[1], "jobs"))
import numpy as np
from scipy.stats import spearmanr
import replay, field_model
POSM = {"D": "DST"}


def table(log):
    pl = []
    for l in open(log):
        m = re.match(r"^\S+\s{2,}(.+?)\s{2,}(QB|RB|WR|TE|K|DST)\s+(\w+)\s+\$\s*(\d+)\s+([\d.]+)\s", l[29:] if len(l) > 29 else l)
        m = m or re.match(r"^\s+(.+?)\s{2,}(QB|RB|WR|TE|K|DST)\s+(\w+)\s+\$\s*(\d+)\s+([\d.]+)", l[28:])
        if m and m.group(1).strip() not in {p["name"] for p in pl}:
            pl.append(dict(name=m.group(1).strip(), pos=m.group(2), team=m.group(3), sal=int(m.group(4)), proj=float(m.group(5))))
    return pl


for spec in sys.argv[2:]:
    log, std, NF, ME = spec.split(":"); NF, ME = int(NF), int(ME)
    pl = table(log)
    for p in pl: p["csal"] = int(1.5 * p["sal"])
    L, sal = replay.enumerate_lineups(pl, 0); mu = np.array([p["proj"] for p in pl]); means = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
    pf_t = field_model.lineup_pf(pl, L, means, sal, field=NF, max_entries=ME)
    lg = (means - means.max()) / 4.0 - (50000 - sal) / 1000 * .25; pf_s = np.exp(lg - lg.max()); pf_s /= pf_s.sum()
    idx = {p["name"]: i for i, p in enumerate(pl)}
    key = {(int(l[0]), tuple(sorted(int(x) for x in l[1:]))): j for j, l in enumerate(L)}
    import csv
    cnt = collections.Counter(); miss = 0; tot = 0
    for r in csv.DictReader(open(std, encoding="utf-8-sig")):
        s = r.get("Lineup") or ""
        if not s: continue
        tot += 1; parts = re.split(r" (CPT|FLEX) ", " " + s)[1:]; names = [parts[i + 1].strip() for i in range(0, len(parts), 2)]; roles = parts[0::2]
        try:
            c = idx[names[roles.index("CPT")]]; f = tuple(sorted(idx[n] for n, ro in zip(names, roles) if ro == "FLEX"))
            cnt[key[(c, f)]] += 1
        except (KeyError, ValueError): miss += 1
    rc = np.zeros(len(L)); 
    for j, c in cnt.items(): rc[j] = c
    print(f"\n{os.path.basename(std)}: entries {tot}, players {len(pl)}, legal {len(L)}, unmatched entries {miss / tot:.1%}, distinct real lineups {len(cnt)}, most copied {int(rc.max())}")
    for nm, pf in (("softmax T4 (live Win%)", pf_s), ("trained (PR 47)", pf_t)):
        mc = pf * (tot - 1)
        top = np.argsort(-mc)[:200]; topr = np.argsort(-rc)[:20]; has = rc > 0
        print(f"  {nm:24} sp(top200) {spearmanr(mc[top], rc[top])[0]:+.3f} | real top20 in model top50 {np.isin(topr, np.argsort(-mc)[:50]).mean():.2f} | sp(real>=1) {spearmanr(mc[has], rc[has])[0]:+.3f}"
              f" | P(real>=5 | model top200) {(rc[top] >= 5).mean():.2f} | sum pred on real top20 {mc[topr].sum():.0f} vs real {rc[topr].sum():.0f} | model top1 pred {mc.max():.0f}")
