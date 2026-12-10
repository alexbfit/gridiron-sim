"""Real 2024 Showdown fields from the SaberSim leaderboard tar (92 contests over 18 games), joined to our props_synthk2_2024 games.
load() -> list of dict(cid, slate, NF, pts (sorted desc), pay (payout by sorted position), lu (n x 6 pid-index: CPT first),
ss (slate players), g (synthk2 key), map (our player k -> ss index), act (our 20 players' DK actuals solved from the field))."""
import os, csv, gzip, json, pickle, collections, re
import numpy as np
LB = "/home/user/sslb/leaderboards/nfl"; ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fields", "sabersim", "nfl")
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "sabersim")
NICK = {"ARI": "Cardinals", "ATL": "Falcons", "BAL": "Ravens", "BUF": "Bills", "CAR": "Panthers", "CHI": "Bears", "CIN": "Bengals", "CLE": "Browns", "DAL": "Cowboys", "DEN": "Broncos", "DET": "Lions", "GB": "Packers", "HOU": "Texans", "IND": "Colts", "JAX": "Jaguars", "KC": "Chiefs", "LV": "Raiders", "LAC": "Chargers", "LAR": "Rams", "MIA": "Dolphins", "MIN": "Vikings", "NE": "Patriots", "NO": "Saints", "NYG": "Giants", "NYJ": "Jets", "PHI": "Eagles", "PIT": "Steelers", "SF": "49ers", "SEA": "Seahawks", "TB": "Buccaneers", "TEN": "Titans", "WAS": "Commanders"}
def norm(s): return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s.lower()))
def load():
    fn = os.path.join(CACHE, "sd2024.pkl")
    if os.path.exists(fn): return pickle.load(open(fn, "rb"))
    P = os.path.join(ROOT, "players"); slates = {}; pid2slate = {}
    for f in os.listdir(P):
        if "showdown" not in f: continue
        rows = list(csv.DictReader(gzip.open(os.path.join(P, f), "rt"))); slates[f] = rows
        for i, r in enumerate(rows): pid2slate.setdefault(r["pid"], set()).add(f)
    G = pickle.load(open(os.path.join(os.path.dirname(CACHE), "showdown", "props_synthk2_2024.pkl"), "rb"))
    idx = {r["contest_id"] for r in csv.DictReader(open(os.path.join(ROOT, "contests_index.csv")))}
    out = []
    for f in sorted(os.listdir(LB)):
        cid = f.split("_")[1].split(".")[0]
        if cid in idx: continue
        d = json.load(gzip.open(os.path.join(LB, f))); L = d["lineups"]
        cnt = collections.Counter()
        for l in L[:300]:
            for p in (l["pids"] or []):
                if p: cnt.update(pid2slate.get(p.replace("CPT", ""), ()))
        if not cnt: continue
        s = cnt.most_common(1)[0][0]
        rows = slates[s]; pix = {r["pid"]: i for i, r in enumerate(rows)}
        lu, pts, pay = [], [], []
        for l in L:
            ids = l["pids"] or []
            if None in ids: continue
            cpt = [p for p in ids if p.endswith("CPT")]
            if len(cpt) != 1 or len(ids) != 6: continue
            try: row = [pix[cpt[0][:-3]]] + [pix[p] for p in ids if not p.endswith("CPT")]
            except KeyError: continue
            lu.append(row); pts.append(float(l["points"] or 0)); pay.append(float(l.get("payout") or 0))
        if len(lu) < 100: print('skip', cid, len(L), len(lu)); continue
        lu, pts, pay = np.array(lu), np.array(pts), np.array(pay); o = np.argsort(-pts, kind="stable"); lu, pts, pay = lu[o], pts[o], pay[o]
        # solve DK actuals per slate player from lineup totals (CPT counts 1.5x)
        U = np.unique(lu); col = {u: k for k, u in enumerate(U)}; M = np.zeros((len(lu), len(U)))
        for c in range(6): np.add.at(M, (np.arange(len(lu)), [col[u] for u in lu[:, c]]), 1.5 if c == 0 else 1.0)
        sol = np.linalg.lstsq(M, pts, rcond=None)[0]; act = {int(u): float(sol[col[u]]) for u in U}; err = float(np.abs(M @ sol - pts).max())
        date, teams = s.split("_")[0], s.split("_")[3].split("-")[-2:]
        out.append(dict(cid=cid, slate=s, date=date, teams=teams, NF=len(lu), pts=pts, pay=np.sort(pay)[::-1], lu=lu, ss=rows, act_ss=act, fit_err=err))
    # attach synthk2 game
    for z in out:
        best = None
        for g, v in G.items():
            tm = {p["team"] for p in v["pl"]}
            if set(z["teams"]) == tm: wk = int(g.split("_")[1]); best = g if best is None else best
        z["g"] = best
        if best is None: continue
        v = G[best]; m = {}
        byn = {norm(r["name"]): i for i, r in enumerate(z["ss"])}
        for k, p in enumerate(v["pl"]):
            if p["pos"] == "DST": cand = [i for i, r in enumerate(z["ss"]) if r["name"] == NICK.get(p["team"])]
            else: cand = [byn[norm(p["name"])]] if norm(p["name"]) in byn else []
            if cand: m[k] = cand[0]
        z["map"] = m
    pickle.dump(out, open(fn, "wb")); return out
if __name__ == "__main__":
    Z = load()
    for z in Z: print(z["cid"], z["slate"][:40], z["NF"], z["g"], len(z.get("map", {})), round(z["fit_err"], 2), z["pay"][:3].tolist(), flush=True)
