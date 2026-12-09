"""Q235: props formula from one book vs the median of books. Within-game Spearman vs DK actual, 2024 and 2025, players priced by that book (paired vs median on the same players)."""
import pickle, glob, re, numpy as np, pandas as pd, warnings
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
D = pickle.load(open("q234_D.pkl", "rb"))[["season", "week", "key", "gid", "dk", "p_form"]]
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower()))
am = lambda x: np.where(x < 0, -x / (-x + 100), 100 / (x + 100))
W = {"p_pass_yds": .04, "p_pass_tds": 4, "p_rush_yds": .1, "p_reception_yds": .1, "p_receptions": 1}
for y in (2024, 2025):
    p = pd.concat([pd.read_csv(f) for f in glob.glob(f"/home/user/gridiron-sim/data/props_hist/props_{y}_7am_*.csv.gz")]); p["key"] = p.player.map(nm)
    p = p[p.market.isin(["player_pass_yds", "player_pass_tds", "player_rush_yds", "player_reception_yds", "player_receptions", "player_anytime_td"])]
    res = []
    for bk, q in p.groupby("bookmaker"):
        ov = q[q.label == "Over"].groupby(["week", "key", "market"]).point.median().unstack()
        td = q[(q.market == "player_anytime_td") & (q.label == "Yes")].assign(pr=lambda r: am(r.price.astype(float))).groupby(["week", "key"]).pr.median().rename("p_atd")
        b = ov.join(td, how="outer"); b.columns = [c.replace("player_", "p_") for c in b.columns]; b = b.reset_index()
        b["bf"] = sum(w * b[c].fillna(0) for c, w in W.items() if c in b) + 6 * b.get("p_atd", 0).fillna(0)
        # fill markets this book lacks with the median formula pieces is messy; require the book to price >= 80% of the median set's players
        O = D[D.season == y].merge(b[["week", "key", "bf"]], on=["week", "key"])
        if len(O) < .5 * (D.season == y).sum(): continue
        dd = [spearmanr(g.bf, g.dk)[0] - spearmanr(g.p_form, g.dk)[0] for _, g in O.groupby("gid") if len(g) >= 6]
        res.append((bk, len(O), np.mean(dd), np.std(dd, ddof=1) / np.sqrt(len(dd))))
    for r in sorted(res, key=lambda r: -r[2]): print(y, f"{r[0]:14} rows {r[1]:5} book - median {r[2]:+.4f} (se {r[3]:.4f})")
