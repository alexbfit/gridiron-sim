set -u
python .github/fpp/act.py; curl -s "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261216" | python -c "import json,sys;[print("GAME",e["shortName"],e["status"]["type"]["shortDetail"]) for e in json.load(sys.stdin)["events"]]"; exit 0
O="$RUNNER_TEMP/out"; mkdir -p "$O"
DK="$O/dk.csv"
python .github/fpp/status.py "$DK" || true
[ -s "$DK" ] || cp data/sports/nba/2026-12-15/DKSalaries_NBA_2026-12-15.csv "$DK"
source .github/fpp/args.sh
X=(); for n in "${EXCL[@]}"; do X+=(--exclude "$n"); done
python jobs/sports/nba_daily.py --date 2026-12-15 --dk "$DK" --out-dir "$O/r1" --n 20 --seed 7 --no-supabase "${X[@]}" > "$O/r1.log" 2>&1
tail -5 "$O/r1.log"
# drop unpropped (fallback) players
while IFS= read -r n; do X+=(--exclude "$n"); echo "excl fallback: $n"; done < <(python -c "
import csv;[print(r['name']) for r in csv.DictReader(open('$O/r1/projections.csv')) if r['source']=='fallback']")
python jobs/sports/nba_daily.py --date 2026-12-15 --dk "$DK" --out-dir "$O/r2" --n 20 --seed 7 --no-supabase "${X[@]}" > "$O/r2.log" 2>&1
echo "@@R2LOG"; tail -15 "$O/r2.log"
for f in README.md projections.csv lineups.csv projections_info.json; do echo "@@FILE $f"; cat "$O/r2/$f"; echo "@@END"; done
