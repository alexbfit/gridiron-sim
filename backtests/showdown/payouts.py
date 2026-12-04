import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, re, html, urllib.request
cid = 198416490
s = urllib.request.urlopen(urllib.request.Request(f"https://www.draftkings.com/contest/detailspop?contestId={cid}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode('utf-8', 'ignore')
t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', ' ', s, flags=re.S))); t = re.sub(r'\s+', ' ', t)
i = t.find('Prize Payouts'); print(t[:300]); print(t[i:i+400])
m = re.search(r'Prize Payouts Position Count Description (.*?)(?:Experience Badge|$)', t)
tiers = [(int(a), int(b or a), float(v.replace(',', ''))) for a, b, v in re.findall(r'(\d+)(?:st|nd|rd|th)(?: - (\d+)(?:st|nd|rd|th))? \$([\d,]+(?:\.\d+)?)', m.group(1))]
print(len(tiers), tiers[:6], tiers[-4:], sum((b-a+1)*v for a,b,v in tiers))
json.dump(tiers, open('payouts.json', 'w'))
