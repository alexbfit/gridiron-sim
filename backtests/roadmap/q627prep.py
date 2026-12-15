"""Q627: usage-oracle means. For QB/RB/WR/TE: r = actual opportunities (RB/WR/TE carries + targets; QB pass attempts + carries) / the player's mean
over his earlier games that season (>= 2 games; else r = 1), clipped to [0.3, 2.5]; mu = props x r (efficiency and TD rate per opportunity stay at
props). DST unchanged. Writes /home/user/q623/mu_<cid>_rnusage.pkl (used by genlab_orc meth rnusage and q623 scoring)."""
import glob, os, pickle, re, numpy as np
from scipy.stats import spearmanr
S = pickle.load(open("/home/user/q623/pstats.pkl", "rb")); SC = pickle.load(open("/home/user/q623/sched.pkl", "rb"))
wk = {}
for se, w, gd, gt in zip(SC["season"], SC["week"], SC["gameday"], SC["game_type"]):
    if gt == "REG": wk.setdefault(str(gd)[:10], (se, w))
norm = lambda n: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", (n or "").lower()))
opp = {}
for i in range(len(S["week"])):
    if S["season_type"][i] != "REG": continue
    pos = S["position"][i]; o = (S["attempts"][i] or 0) + (S["carries"][i] or 0) if pos == "QB" else (S["carries"][i] or 0) + (S["targets"][i] or 0)
    opp[(norm(S["player_display_name"][i]), S["season"][i], S["week"][i])] = o
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); dt = str(lab["date"])[:10]
    if not os.path.exists(f"/home/user/q516/draws_b/draws_{cid}.npz"): continue
    se, w = wk.get(dt, (None, None))
    if se is None:
        import datetime as D
        for k in range(1, 4):
            for s_ in (-1, 1):
                x = (D.date.fromisoformat(dt) + D.timedelta(days=s_ * k)).isoformat()
                if x in wk and se is None: se, w = wk[x]
    mu, hit, keys = {}, 0, list(lab["P"])
    for k in keys:
        p = lab["P"][k]; pm = float(np.mean(lab["X"][k]["props"])); r = 1.0
        if p["pos"] != "DST" and se is not None:
            n = norm(p["name"]); a = opp.get((n, se, w)); prev = [opp[(n, se, j)] for j in range(1, w) if (n, se, j) in opp]
            if a is not None and len(prev) >= 2 and np.mean(prev) > 0: r = float(np.clip(a / np.mean(prev), 0.3, 2.5)); hit += 1
        mu[k] = max(pm * r, 0.1)
    pickle.dump(mu, open(f"/home/user/q623/mu_{cid}_rnusage.pkl", "wb"))
    P = lab["P"]; act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys]); pmv = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); rel = pmv >= 3
    rows.append((cid, dt, se, w, hit, spearmanr(pmv[rel], act[rel]).correlation, spearmanr(np.array([mu[k] for k in keys])[rel], act[rel]).correlation))
for r in rows: print(r)
print("mean rho props %.3f usage %.3f" % (np.mean([r[5] for r in rows]), np.mean([r[6] for r in rows])))
