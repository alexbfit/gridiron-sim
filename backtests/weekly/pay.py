"""Full payout tables for the two contests Alex plays -> out/payouts.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, re, html, urllib.request, time
out = {}
for name, cid in (("play_action", 198386145), ("front_four", 198394909)):
    s = urllib.request.urlopen(urllib.request.Request(f"https://www.draftkings.com/contest/detailspop?contestId={cid}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode('utf-8', 'ignore')
    t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', ' ', s, flags=re.S))); t = re.sub(r'\s+', ' ', t)
    m = re.search(r'Prize Payouts Position Count Description (.*?)(?:Experience Badge|$)', t)
    tiers = [(int(a), int(b or a), float(v.replace(',', ''))) for a, b, v in re.findall(r'(\d+)(?:st|nd|rd|th)(?: - (\d+)(?:st|nd|rd|th))? \$([\d,]+(?:\.\d+)?)', m.group(1))]
    tot = sum((b - a + 1) * v for a, b, v in tiers)
    print(name, len(tiers), "tiers; paid to", tiers[-1][1], "; sum", tot); print(tiers[:8], tiers[-3:])
    out[name] = tiers; time.sleep(0.6)
json.dump(out, open(f'{OUT}/payouts.json', 'w'))
