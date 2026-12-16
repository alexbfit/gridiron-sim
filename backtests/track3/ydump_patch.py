"""Q695: add yardage-bonus crossing probabilities to a patched simulate.py copy's COMPONENTS stats (written to sim_<key>.json rows
in --dry-run). Values are percentages (x100) so the 2-decimal rounding keeps precision. Never committed to jobs/."""
import sys
p = sys.argv[1]; s = open(p).read()
r_old = '"carries": cars[:, j].mean(), "rushing_yards": cyds[:, j].mean(), "rushing_tds": ctds[:, j].mean()}'
q_old = '"carries": (qb_car * a).mean(), "rushing_yards": (qb_cyd * a).mean(), "rushing_tds": (qb_ctds * a).mean()}'
assert r_old in s and q_old in s
s = s.replace(r_old, r_old[:-1] + ', "p100_rush": 100 * (cyds[:, j] >= 100).mean(), "p100_rec": 100 * (ryds[:, i] >= 100).mean()}')
s = s.replace(q_old, q_old[:-1] + ', "p300_pass": 100 * ((pass_yds * a) >= 300).mean(), "p100_qbrush": 100 * ((qb_cyd * a) >= 100).mean()}')
open(p, "w").write(s)
