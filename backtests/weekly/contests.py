"""Main-slate tournaments from the DraftKings lobby with their top-3 prizes. -> out/contests.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, re, html, time, urllib.request, sys
d = json.load(open(f'{OUT}/lobby.json'))
dgs = {g['DraftGroupId']: g for g in d['DraftGroups']}
main = next(i for i, g in dgs.items() if g.get('GameCount', 0) >= 9 and g.get('ContestStartTimeSuffix') is None and g['StartDateEst'].startswith('2026-12-06T13'))
skip = re.compile(r'satellite|supersat|qualifier|triple up|quintuple|double up|50/50|head to head|ticket', re.I)
C = {}
for c in d['Contests']:
    a = c.get('attr', {})
    if c.get('dg') != main or c.get('gameType') != 'Classic' or a.get('IsDoubleUp') or a.get('IsFiftyfifty') or a.get('IsH2h') or skip.search(c['n']) or c['a'] <= 0 or c['m'] < 100 or c['a'] > 27:
        continue
    k = (c['n'].strip(), c['a'], c['m'], c['mec'])
    if k not in C or c.get('nt', 0) > C[k].get('nt', 0): C[k] = c
out = []
for (name, fee, size, mec), c in sorted(C.items(), key=lambda kv: (kv[0][1], -kv[0][2])):
    try:
        s = urllib.request.urlopen(urllib.request.Request(f"https://www.draftkings.com/contest/detailspop?contestId={c['id']}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode('utf-8', 'ignore')
    except Exception as e:
        print('fail', name, type(e).__name__); continue
    t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', ' ', s, flags=re.S))); t = re.sub(r'\s+', ' ', t)
    pay = {}
    m = re.search(r'Prize Payouts Position Count Description (.*?)(?:Experience Badge|$)', t)
    if m:
        for a_, b_, v in re.findall(r'(\d+)(?:st|nd|rd|th)(?: - (\d+)(?:st|nd|rd|th))? \$([\d,]+(?:\.\d+)?)', m.group(1)):
            for r in range(int(a_), min(int(b_ or a_), 3) + 1):
                if r <= 3: pay[r] = float(v.replace(',', ''))
    paid = re.search(r'pays out the top ([\d,]+) finishing', t)
    out.append(dict(id=c['id'], name=name, fee=fee, size=size, max_entries=mec, pool=c['po'], entered=c.get('nt'), p1=pay.get(1), p2=pay.get(2), p3=pay.get(3),
                    paid=int(paid.group(1).replace(',', '')) if paid else None, single=mec == 1))
    print(f"${fee:<5} {size:>7,} max {mec:>3} pool ${c['po']:>10,.0f} | 1st {pay.get(1)} 2nd {pay.get(2)} 3rd {pay.get(3)} | {name}", flush=True)
    time.sleep(0.6)
json.dump(dict(draft_group=main, pulled="2026-12-01", contests=out), open(f'{OUT}/contests.json', 'w'), indent=1)
