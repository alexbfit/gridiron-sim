"""Q212: patch a copy of jobs/simulate.py for re-sim arms (run in the workflow only; never committed to jobs/).
Arms: split = game SDs by |spread| (<7: TOTAL 13.1 / MARGIN 12.3; >=7: 11.3 / 13.8, real corr +.06 / -.21, same total variance);
bump = total + 1.1 (real totals beat the closing line by ~1.1-1.5 in 2024-26); splitbump = both."""
import sys, re
src, dst, arm = sys.argv[1:4]; s = open(src).read()
m_old = "margin = np.random.normal(spread, MARGIN_SD, N)"; t_old = "tot = np.maximum(np.random.normal(total, TOTAL_SD, N), 17)"
assert m_old in s and t_old in s
if "split" in arm:
    s = s.replace(m_old, "margin = np.random.normal(spread, 13.8 if abs(spread) >= 7 else 12.3, N)")
    s = s.replace(t_old, "tot = np.maximum(np.random.normal(total + (1.1 if 'bump' in '%s' else 0), 11.3 if abs(spread) >= 7 else 13.1, N), 17)" % arm)
elif arm == "bump":
    s = s.replace(t_old, "tot = np.maximum(np.random.normal(total + 1.1, TOTAL_SD, N), 17)")
open(dst, "w").write(s)
