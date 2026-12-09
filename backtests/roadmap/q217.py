"""Q217: why no Showdown edge? Projection quality on the 53 real 2024 Showdown games: our props_synthk2 means vs SaberSim's projection
vs actual (DK solved from the real boards), within-game Spearman and Pearson, top-5 hit (are the game's 5 best scorers in each source's
top 8), and the same within-slate numbers for the classic t375 lab for comparison (SS proj; ours not available there)."""
import os, sys, pickle, glob, numpy as np
from scipy.stats import spearmanr, pearsonr
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
Z = [z for z in pickle.load(open("../cache/sabersim/sd2024.pkl", "rb")) if z.get("g")]; seen = set(); R = []
for z in Z:
    if z["g"] in seen: continue
    seen.add(z["g"]); v = G[z["g"]]; ss = z["ss"]; o, s, a = [], [], []
    for k, i in z["map"].items():
        if not ss[i]["proj"] or i not in z["act_ss"]: continue
        o.append(v["pl"][k]["proj"]); s.append(float(ss[i]["proj"])); a.append(z["act_ss"][i])
    o, s, a = map(np.array, (o, s, a)); m = (o > 1) | (s > 1); o, s, a = o[m], s[m], a[m]
    top = set(np.argsort(-a)[:5]); hit = lambda p: len(top & set(np.argsort(-p)[:8])) / 5
    R.append((spearmanr(o, a)[0], spearmanr(s, a)[0], pearsonr(o, a)[0], pearsonr(s, a)[0], hit(o), hit(s), hit((o + s) / 2), len(a)))
R = np.array(R); print(f"Showdown games {len(R)} (players/game ~{R[:, 7].mean():.0f})")
print(f"  Spearman ours {R[:, 0].mean():.3f}  SS {R[:, 1].mean():.3f};  Pearson ours {R[:, 2].mean():.3f}  SS {R[:, 3].mean():.3f}")
print(f"  top-5 scorers inside each source's top 8: ours {R[:, 4].mean():.2f}  SS {R[:, 5].mean():.2f}  blend {R[:, 6].mean():.2f}")
C = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]
    by = {}
    for k, p in P.items():
        if p["proj"] == p["proj"] and p["proj"] > 1: by.setdefault(p["game"], []).append((p["proj"], p.get("act_fix", p["act"])))
    for g, l in by.items():
        if len(l) >= 15: l = np.array(l); C.append((spearmanr(l[:, 0], l[:, 1])[0], pearsonr(l[:, 0], l[:, 1])[0]))
C = np.array(C); print(f"Classic lab, SS proj within single games ({len(C)} games): Spearman {C[:, 0].mean():.3f}  Pearson {C[:, 1].mean():.3f}")
