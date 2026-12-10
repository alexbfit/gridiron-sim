"""Q435 part 1: Thu-Mon labp labs (2024-25) get the Sunday (lab date + 3 days) main lab's draws for matched players: X['pp'] = props, X['mx'] = 50/50 (main avg), X['sm'] = main ss. Unmatched (TNF / MNF / non-main) keep their own ss. Atomic rewrite; lab['q435'] = match share."""
import glob, pickle, os, datetime as dt
M = {str(pickle.load(open(g, "rb"))["date"])[:10]: g for g in glob.glob("/home/user/t375b/labs/lab_*.pkl")}
n = 0
for g in sorted(glob.glob("/home/user/labp/lab_*.pkl")):
    e = pickle.load(open(g, "rb"))
    if "Thu-Mon" not in e.get("kind", "") or e.get("q435") is not None: continue
    sun = (dt.date.fromisoformat(str(e["date"])[:10]) + dt.timedelta(days=3)).isoformat()
    if sun not in M: continue
    m = pickle.load(open(M[sun], "rb")); key = {(p["name"], p["team"]): i for i, p in m["P"].items()}; hit = 0
    for i, p in e["P"].items():
        j = key.get((p["name"], p["team"]))
        if j is not None: e["X"][i]["pp"], e["X"][i]["mx"], e["X"][i]["sm"] = m["X"][j]["props"], m["X"][j]["avg"], m["X"][j]["ss"]; hit += 1
        else: e["X"][i]["pp"] = e["X"][i]["mx"] = e["X"][i]["sm"] = e["X"][i]["ss"]
    e["q435"] = round(hit / len(e["P"]), 3); e["q400"] = True; pickle.dump(e, open(g + ".tmp", "wb")); os.replace(g + ".tmp", g); n += 1; print(e["date"], sun, e["q435"])
print("patched", n)
