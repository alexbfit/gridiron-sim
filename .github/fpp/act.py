import sys, csv, datetime as dt
sys.path.insert(0, "jobs"); sys.path.insert(0, "jobs/sports")
from sports.nba_minutes import actuals
rows = actuals(dt.date(2026, 12, 15), log=print)
print("@@ACT")
w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("@@END")
