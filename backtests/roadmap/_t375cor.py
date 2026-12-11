import numpy as np
def cor(a, b):
    pa, pb = sorted([a["pos"], b["pos"]])
    if "DST" in (pa, pb):
        d, o = (a, b) if a["pos"] == "DST" else (b, a)
        if o["pos"] == "DST": return -.05
        if o["team"] == d["team"]: return .10 if o["pos"] == "RB" else -.02
        return -.35 if o["pos"] == "QB" else -.15
    if a["team"] == b["team"]:
        if {a["pos"], b["pos"]} == {"QB", "WR"}: return .39 if min(a["rk"], b["rk"]) == 0 else .34
        return {("QB", "TE"): .27, ("QB", "RB"): .06, ("RB", "WR"): .03, ("WR", "WR"): .02, ("TE", "WR"): .02, ("RB", "TE"): .03}.get((pa, pb), .0)
    if pa == pb == "QB": return .15
    if "QB" in (pa, pb) and ({pa, pb} & {"WR", "TE"}): return .09
    if (pa, pb) == ("RB", "WR"): return .05
    if pa == pb == "RB": return -.13
    return .03
