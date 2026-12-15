"""Q400 part 1: give Early Only labs (2024-25, same date as a T3-75 main lab) the main lab's joint draws for each matched player: X[i]['pp'] = props, X[i]['mx'] = 50/50 (main 'avg'), X[i]['sm'] = main ss. Unmatched players keep their own ss draws. Atomic in-place rewrite; sets lab['q400'] = True."""
import glob, pickle, os
M = {str(pickle.load(open(g, "rb"))["date"]): g for g in glob.glob("/home/user/t375b/labs/lab_*.pkl")}
n = 0
for g in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    e = pickle.load(open(g, "rb"))
    if not any(k in e.get("kind", "") for k in ("Early", "Sun-Mon")) or str(e["date"]) not in M or e.get("q400"): continue
    m = pickle.load(open(M[str(e["date"])], "rb")); key = {(p["name"], p["team"]): i for i, p in m["P"].items()}; hit = 0
    for i, p in e["P"].items():
        j = key.get((p["name"], p["team"]))
        if j is not None: e["X"][i]["pp"], e["X"][i]["mx"], e["X"][i]["sm"] = m["X"][j]["props"], m["X"][j]["avg"], m["X"][j]["ss"]; hit += 1
        else: e["X"][i]["pp"] = e["X"][i]["mx"] = e["X"][i]["sm"] = e["X"][i]["ss"]
    e["q400m"] = round(hit / len(e["P"]), 3); e["q400"] = True; pickle.dump(e, open(g + ".tmp", "wb")); os.replace(g + ".tmp", g); n += 1
print("patched", n)
