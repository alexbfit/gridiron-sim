"""T3-165: 2026 wk 3-13 generation labs for the props-weight pick test (SEP4 follow-up). One lab dir per as-of 10k sim seed.
X[i]: b55 = stored as-of matrix (old .55 props blend means), f67 = propped players' means moved 2/3 toward props (= live .85 blend),
f100 = props only for propped players. Draws keep their shape (per-player rescale)."""
import os, sys, gzip, json, pickle, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RS = B + "/packed/resim"; C = B + "/cache/weekly"
for sd, suf in (("s7", ""), ("s11", "_s11"), ("s13", "_s13")):
    D = f"/home/user/lab26_{sd}"; os.makedirs(D, exist_ok=True)
    for W in range(3, 14):
        z = json.loads(gzip.decompress(open(f"{RS}/live10k_asof{suf}_c/sim_DK-2026-{W:02d}-main.json.gz", "rb").read()))
        pool = {str(k): v for k, v in pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"].items()}; X, P = {}, {}
        for p, s in zip(z["players"], z["scores"]):
            p = str(p)
            if p not in pool: continue
            x = np.asarray(s, np.float32); m = float(x.mean()); v = pool[p]; pr = v.get("props")
            hp = pr not in (None, "", 0) and pr == pr
            X[p] = {"b55": x}
            for f, k in ((2 / 3, "f67"), (1.0, "f100")): X[p][k] = (x * ((m + f * (float(pr) - m)) / max(m, .1))).astype(np.float32) if hp else x
            P[p] = dict(v)
        pickle.dump(dict(W=W, X=X, P=P, kind="2026"), open(f"{D}/lab_{W}.pkl", "wb"))
    print(sd, "done", flush=True)
