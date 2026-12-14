"""Find today's NBA Classic draft group whose CSV holds a given player id; write it to the path given."""
import sys
from pathlib import Path
sys.path.insert(0, "jobs"); sys.path.insert(0, "jobs/sports")
from fetch_dk_salaries import CSV, fetch, list_groups, lobby
from fetch_dk import classic_type_id, describe
pid, out = sys.argv[1], sys.argv[2]
data = lobby("NBA"); groups = list_groups("NBA", data); classic = classic_type_id("NBA", data)
print(describe(groups))
for g in groups:
    if g["contest_type"] != classic: continue
    t = fetch(CSV.format(ct=classic, dg=g["id"])).decode("utf-8-sig")
    if pid in t:
        print("MATCH group", g["id"], g["games"], "games"); Path(out).write_text(t if t.endswith("\n") else t + "\n"); break
else:
    sys.exit("no group with that player id")
