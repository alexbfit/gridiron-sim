set -u
O="$RUNNER_TEMP/o"; mkdir -p "$O"
qx() { python - "$1" "$2" <<'PY'
import csv,sys
dk,proj=sys.argv[1:3]
for r in csv.DictReader(open(dk,encoding='utf-8-sig')):
    if (r.get('Status') or '').strip().upper() in ('Q','GTD','D','DOUBTFUL'): print(r['Name'])
try:
    for r in csv.DictReader(open(proj)):
        if r.get('source')=='fallback': print(r['name'])
except FileNotFoundError: pass
PY
}
for spec in "main 158376" "turbo 158380" "night 158381"; do set -- $spec; S=$1; G=$2
  python jobs/sports/nba_daily.py --date 2026-12-16 --group $G --out-dir "$O/$S.1" --n 20 --seed 7 --no-supabase > "$O/$S.1.log" 2>&1 || tail -20 "$O/$S.1.log"
  DK=$(ls "$O/$S.1"/DKSalaries*.csv | head -1)
  X=(); while IFS= read -r n; do [ -n "$n" ] && X+=(--exclude "$n"); done < <(qx "$DK" "$O/$S.1/projections.csv")
  echo "@@EXCL $S: ${X[*]}"
  python jobs/sports/nba_daily.py --date 2026-12-16 --dk "$DK" --out-dir "$O/$S" --n 20 --seed 7 --no-supabase "${X[@]}" > "$O/$S.log" 2>&1 || tail -20 "$O/$S.log"
  grep -E "builder|projected|lineups \(" "$O/$S.log"
  python - "$O/$S/projections.csv" <<'PY'
import csv,sys
bad=[r['name'] for r in csv.DictReader(open(sys.argv[1])) if r['team']==r['opp']]
print("SELF-OPP", bad)
PY
  echo "@@TXT $S"; sed -n '/^#1 /,/^$/p' "$O/$S/lineups.txt" | head -22
  echo "@@CSV $S"; cat "$O/$S/lineups.csv"; echo "@@END"
  cp "$DK" "$O/$S.dk.csv"; echo "@@DK $S"; cat "$DK"; echo "@@END"
done
python jobs/sports/nba_showdown.py --date 2026-12-16 --group 158385 --out-dir "$O/sd1" --n 5 > "$O/sd1.log" 2>&1 || tail -30 "$O/sd1.log"
ls "$O/sd1"
SAL=$(ls "$O/sd1"/salaries.csv 2>/dev/null | head -1)
X=(); while IFS= read -r n; do [ -n "$n" ] && X+=(--exclude "$n"); done < <(python - "$SAL" <<'PY'
import csv,sys
s=set()
for r in csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')):
    if (r.get('Status') or '').strip().upper() in ('Q','GTD','D'): s.add(r['Name'])
print("\n".join(s))
PY
)
echo "@@EXCL sd: ${X[*]}"
python jobs/sports/nba_showdown.py --date 2026-12-16 --sal-file "$SAL" --out-dir "$O/sd" --n 5 "${X[@]}" > "$O/sd.log" 2>&1 || tail -30 "$O/sd.log"
tail -5 "$O/sd.log"; ls "$O/sd"
for f in "$O"/sd/*.md "$O"/sd/*.csv; do echo "@@SD $f"; cat "$f"; echo "@@END"; done
