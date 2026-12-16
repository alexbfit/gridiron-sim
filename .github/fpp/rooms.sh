python - <<'PY'
import sys; sys.path.insert(0,"jobs"); sys.path.insert(0,"jobs/sports")
from fetch_dk_salaries import lobby, list_groups
d=lobby("NBA")
for g in list_groups("NBA", d): print("GROUP", g)
PY
python jobs/sports/nba_rooms.py --date 2026-12-16 --out-dir "$RUNNER_TEMP/r" && cat "$RUNNER_TEMP/r/rooms.md"
