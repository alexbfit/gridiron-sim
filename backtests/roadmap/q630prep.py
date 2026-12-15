"""Q630: where boom direction comes from. On top of the Q627 usage oracle (mu_u = props x o / o_prev, o = opportunities), add ONE actual component:
  rnutd   + actual TD points minus expected TD points at the player's prior TD pts per opportunity (6/TD rush+rec, 4/pass TD)
  rnuypo  + actual yardage points (0.1 rush+rec yd, 0.04 pass yd) minus prior yardage points per opportunity x actual opportunities
  rnuscr  x team actual points / team prior-season-average points (clipped .5-1.8): game script / team total
Prior = the player's (team's) earlier games that season (>= 2), else no change. DST unchanged. Writes /home/user/q623/mu_<cid>_<arm>.pkl."""
import glob, os, pickle, re, datetime as D, numpy as np
from scipy.stats import spearmanr
S = pickle.load(open("/home/user/q623/pstats.pkl", "rb")); SC = pickle.load(open("/home/user/q623/sched2.pkl", "rb"))
norm = lambda n: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", (n or "").lower()))
wk, tp = {}, {}
for i in range(len(SC["week"])):
    if SC["game_type"][i] != "REG": continue
    wk.setdefault(str(SC["gameday"][i])[:10], (SC["season"][i], SC["week"][i]))
    if SC["home_score"][i] is not None:
        tp[(SC["home_team"][i], SC["season"][i], SC["week"][i])] = SC["home_score"][i]; tp[(SC["away_team"][i], SC["season"][i], SC["week"][i])] = SC["away_score"][i]
g = lambda k, i: S[k][i] or 0
rec = {}
for i in range(len(S["week"])):
    if S["season_type"][i] != "REG": continue
    qb = S["position"][i] == "QB"
    o = g("attempts", i) + g("carries", i) if qb else g("carries", i) + g("targets", i)
    td = 4 * g("passing_tds", i) + 6 * (g("rushing_tds", i) + g("receiving_tds", i))
    yd = .04 * g("passing_yards", i) + .1 * (g("rushing_yards", i) + g("receiving_yards", i))
    rec[(norm(S["player_display_name"][i]), S["season"][i], S["week"][i])] = (o, td, yd)
TEAMFIX = {"JAX": "JAX", "LAR": "LA", "WSH": "WAS", "JAC": "JAX"}
def week_of(dt):
    if dt in wk: return wk[dt]
    for k in range(1, 4):
        for s in (-1, 1):
            x = (D.date.fromisoformat(dt) + D.timedelta(days=s * k)).isoformat()
            if x in wk: return wk[x]
    return (None, None)
out = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"])
    if not os.path.exists(f"/home/user/q516/draws_b/draws_{cid}.npz"): continue
    se, w = week_of(str(lab["date"])[:10]); keys = list(lab["P"]); mu = {a: {} for a in ("rnutd", "rnuypo", "rnuscr")}; MU = pickle.load(open(f"/home/user/q623/mu_{cid}_rnusage.pkl", "rb"))
    for k in keys:
        p = lab["P"][k]; base = MU[k]; v = {a: base for a in mu}
        if p["pos"] != "DST" and se is not None:
            n = norm(p["name"]); a = rec.get((n, se, w)); prev = [rec[(n, se, j)] for j in range(1, w) if (n, se, j) in rec]
            if a is not None and len(prev) >= 2:
                po = sum(x[0] for x in prev)
                if po > 0:
                    v["rnutd"] = base + a[1] - sum(x[1] for x in prev) / po * a[0]
                    v["rnuypo"] = base + a[2] - sum(x[2] for x in prev) / po * a[0]
            t = TEAMFIX.get(p["team"], p["team"]); ta = tp.get((t, se, w)); tprev = [tp[(t, se, j)] for j in range(1, w) if (t, se, j) in tp]
            if ta is not None and len(tprev) >= 2 and np.mean(tprev) > 0: v["rnuscr"] = base * float(np.clip(ta / np.mean(tprev), .5, 1.8))
        for a_ in mu: mu[a_][k] = max(v[a_], 0.1)
    for a_ in mu: pickle.dump(mu[a_], open(f"/home/user/q623/mu_{cid}_{a_}.pkl", "wb"))
    P = lab["P"]; act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys]); pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); rel = pm >= 3
    out.append([spearmanr(np.array([MU[k] for k in keys])[rel], act[rel]).correlation] + [spearmanr(np.array([mu[a_][k] for k in keys])[rel], act[rel]).correlation for a_ in mu])
print("rho usage / +TD / +YPO / +script:", np.round(np.mean(out, 0), 3), "slates", len(out))
