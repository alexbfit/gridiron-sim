"""T3-131 (Q360): late-scratch exposure in classic. 2026 wk 3-13 live pools (seeds 7/11/13), k3 + 35% kept 150 / 50 / entered 20:
share of lineups holding a player who did not play (nflverse weekly roster status != ACT, or ACT with no stat row and act == 0), split by
the player's pre-lock tag (P status) and how many points the slot cost vs his projection."""
import os, sys, re, unicodedata, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
def nk(x): x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower(); x = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", x); return re.sub("[^a-z]", "", x)
Sx = pd.read_csv("/home/user/nfv/s26.csv.gz", low_memory=False); Sx = Sx[Sx.season_type == "REG"]
played = {(w, nk(n)) for w, n in zip(Sx.week, Sx.player_display_name)}   # any stat row = played (weekly roster status is unreliable in 2026: T3-131)
rows = []; tags = []
for W in range(3, 14):
    b, P, M = week(W)
    dnp = {i for i, p in P.items() if p["pos"] != "DST" and (p.get("act") or 0) == 0 and (W, nk(p["name"])) not in played}
    for i in dnp: tags.append((W, P[i]["name"], P[i].get("status") or "", P[i].get("proj") or 0))
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        k150 = select(L, k3, 150); k50 = select(L, k3, 50)
        for n_, kept in ((150, k150), (50, k50), (20, k50[0:40:2])):
            hit = [any(i in dnp for i in L[j]) for j in kept]
            lost = [sum(P[i].get("proj") or 0 for i in L[j] if i in dnp) for j in kept]
            rows.append((W, s, n_, np.mean(hit), np.mean(lost)))
D = pd.DataFrame(rows, columns=["W", "s", "n", "frac", "lost"])
print(D.groupby("n")[["frac", "lost"]].mean().round(3))
print(D[D.n == 20].groupby("W")[["frac"]].mean().round(2).T)
T = pd.DataFrame(tags, columns=["W", "name", "tag", "proj"]); print("inactive pool players with proj >= 5 by pre-lock tag:", T[T.proj >= 5].tag.value_counts().to_dict())
