"""Q672 check: is the lab sim SD right for TD-dependent players? 2024-25 PA labs (t375b), propped RB/WR/TE, 'props' draws (= ext-sim 1.0 rescale).
TD share = 6 x -ln(1 - pATD) / mean (pATD = median book implied prob of anytime TD, 7 AM). z = (actual - mean) / sim SD; by TD-share tercile within mean bands."""
import glob, pickle, re, numpy as np, pandas as pd
from q623 import LABS
PH = "/home/user/gridiron-sim/data/props_hist"
pr = pd.concat([pd.read_csv(f"{PH}/props_2024_7am_full.csv.gz"), pd.read_csv(f"{PH}/props_2025_7am_core.csv.gz")])
pr = pr[(pr.market == "player_anytime_td") & (pr.label.astype(str).str.lower().isin(["yes", "over"]) | pr.label.isna())]
pr["p"] = np.where(pr.price > 0, 100 / (pr.price + 100), -pr.price / (-pr.price + 100)); pr["day"] = pd.to_datetime(pr.commence_time).dt.tz_convert("America/New_York").dt.date
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
pr["k"] = pr.player.map(norm); A = pr.groupby(["day", "k"]).p.median()
rows = []
for f in LABS:
    lab = pickle.load(open(f, "rb")); dt = pd.Timestamp(lab["date"]).date()
    for i, p in lab["P"].items():
        if p["pos"] not in ("RB", "WR", "TE") or not p.get("has_props"): continue
        x = np.asarray(lab["X"][i]["props"], float); s = np.asarray(lab["X"][i]["ss"], float); m = x.mean(); act = p.get("act_fix") if p.get("act_fix") is not None else p["act"]
        pa = A.get((dt, norm(p["name"])))
        if pa is None or m < 3 or act is None: continue
        rows.append(dict(yr=str(dt)[:4], date=str(dt), name=p["name"], pos=p["pos"], sal=p["salary"], m=m, sd=x.std(), p95=np.quantile(x, .95), p99=np.quantile(x, .99), ssd=s.std(), sm=s.mean(), act=float(act), patd=pa, tds=6 * -np.log(1 - min(pa, .95)) / m))
D = pd.DataFrame(rows); D.to_pickle("/home/user/q672/q672a.pkl"); print("rows", len(D), D.groupby("yr").size().to_dict())
D["z"] = (D.act - D.m) / D.sd; D["band"] = pd.cut(D.m, [3, 7, 10, 13, 30]); D["tq"] = D.groupby("band", observed=True).tds.transform(lambda v: pd.qcut(v, 3, labels=["lowTD", "midTD", "highTD"]))
D["hi95"] = D.act >= D.p95; D["hi99"] = D.act >= D.p99; D["boom"] = D.act >= np.maximum(15, 4 * D.sal / 1000)
print("TD share by tercile:", D.groupby("tq", observed=True).tds.mean().round(3).to_dict())
for yr in ("2024", "2025", "both"):
    q = D if yr == "both" else D[D.yr == yr]
    g = q.groupby("tq", observed=True).agg(n=("z", "size"), mean=("m", "mean"), simsd=("sd", "mean"), realsd=("act", lambda a: np.nan), zmean=("z", "mean"), zsd=("z", "std"), p95=("hi95", "mean"), p99=("hi99", "mean"), boom=("boom", "mean"))
    # real SD within band x tercile: residual SD around sim mean
    g["resid_sd"] = q.groupby("tq", observed=True).apply(lambda v: np.sqrt(((v.act - v.m) ** 2).mean()))
    g["sd_ratio"] = g.resid_sd / g.simsd; print(yr); print(g.drop(columns="realsd").round(3).to_string())
print("by band x tercile (both): resid SD / sim SD, P(>=p95)")
print(D.groupby(["band", "tq"], observed=True).apply(lambda v: pd.Series(dict(n=len(v), ratio=np.sqrt(((v.act - v.m) ** 2).mean()) / v.sd.mean(), p95=v.hi95.mean(), p99=v.hi99.mean()))).round(3).to_string())
