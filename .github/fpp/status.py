"""Print latest player status for tonight's slate: DK draft group CSV (if reachable) + ESPN injuries. Writes fresh DK CSV if fetched."""
import json, sys, urllib.request, csv, io
out = sys.argv[1]
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=30) as r: return r.read()
    except Exception as e:
        print("FAIL", u, e); return None
t = get("https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=70&draftGroupId=158260")
if t and b"Name + ID" in t:
    s = t.decode("utf-8-sig"); open(out, "w").write(s if s.endswith("\n") else s + "\n")
    print("DK CSV fresh OK")
    for r in csv.DictReader(io.StringIO(s)):
        if (r.get("Status") or "").strip(): print("DK", r["Name"], r["TeamAbbrev"], r["Salary"], r["Status"])
d = get("https://api.draftkings.com/draftgroups/v1/draftgroups/158260/draftables")
if d:
    try:
        seen = set()
        for x in json.loads(d).get("draftables", []):
            k = x.get("displayName")
            if k in seen: continue
            seen.add(k)
            st = x.get("status") or ""
            if st and st.upper() not in ("NONE", ""): print("DKAPI", k, x.get("teamAbbreviation"), st)
    except Exception as e: print("DKAPI parse", e)
j = get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries")
if j:
    for team in json.loads(j).get("injuries", []):
        nm = team.get("displayName", "")
        if not any(w in nm for w in ("Spurs", "Cavaliers", "Nuggets", "Trail Blazers")): continue
        for i in team.get("injuries", []):
            a = i.get("athlete", {})
            print("ESPN", nm, "|", a.get("displayName"), "|", i.get("status"), "|", i.get("date"), "|", (i.get("shortComment") or "")[:140])
