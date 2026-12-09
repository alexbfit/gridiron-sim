import numpy as np, pandas as pd
from scipy.stats import spearmanr
def wg(df, col, act="dk"):
    out = []
    for g, x in df.groupby(["season", "week", "game_id"]):
        x = x[[col, act]].dropna()
        if len(x) >= 6: out.append(spearmanr(x[col], x[act]).statistic)
    return np.nanmean(out)
def report(df, cols, by="season"):
    res = []
    for s, x in df.groupby(by):
        r = {by: s, "n": len(x)}
        for c in cols:
            r[c + "_wg"] = round(wg(x, c), 4); r[c + "_r"] = round(x[[c, "dk"]].corr().iloc[0, 1], 4)
            r[c + "_mae"] = round((x[c] - x.dk).abs().mean(), 3); r[c + "_bias"] = round((x[c] - x.dk).mean(), 2)
        res.append(r)
    return pd.DataFrame(res)
