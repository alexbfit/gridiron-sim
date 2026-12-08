"""T3-72 (Q158/Q159 on 2024-25): per position, predict actual DK points from data available without SaberSim: props-implied
projection (synthv proj, 7am props), real DK salary and SaberSim's pre-lock ownership proj_own_mme (public ownership
projections exist elsewhere) -- vs props alone and SS alone. Fit 2024, test 2025; also fit 2024-25, test the 2026 builder
setting (our blend instead of props) in T3-71 style later."""
import os, sys, pickle, csv, gzip, io, re, unicodedata, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fields", "sabersim", "nfl")
def nk(s): s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower(); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s); return " ".join(s.split())
idx = [r for r in csv.DictReader(open(f"{R}/millionaire_index.csv")) if "Main" in r["slate_dir"]]; rows = []
for yr, d1 in ((2024, datetime.date(2024, 9, 8)), (2025, datetime.date(2025, 9, 7))):
    data = pickle.load(open(f"{C}/synthv_{yr}.pkl", "rb"))
    for wk, d in sorted(data.items()):
        day = str(d1 + datetime.timedelta(days=7 * (wk - 1))); cand = [r for r in idx if r["date"] == day]
        if not cand: continue
        ss = {(nk(p["name"]), p["team"]): p for p in csv.DictReader(io.TextIOWrapper(gzip.open(f"{R}/players/{os.path.basename(cand[0]['slate_dir'])}.csv.gz"), encoding="utf-8")) if p["proj"]}
        for i, p in d["P"].items():
            s = ss.get((nk(p["name"]), p["team"]))
            if s is None or p["proj"] < 3: continue
            rows.append(dict(yr=yr, wk=wk, pos=p["pos"], props=p["proj"], ss=float(s["proj"]), sal=float(s["salary"]) / 1000, own=float(s["proj_own_mme"] or 0), act=p["act"]))
print("rows", len(rows), {y: sum(r["yr"] == y for r in rows) for y in (2024, 2025)})
F = lambda S, k: np.array([[1, r["props"], r["sal"], r["own"]][:k] for r in S])
tr = [r for r in rows if r["yr"] == 2024]; te = [r for r in rows if r["yr"] == 2025]; pr = {1: [], 2: [], 3: [], 4: []}; base = []
for pos in ("QB", "RB", "WR", "TE"):
    a, b = [r for r in tr if r["pos"] == pos], [r for r in te if r["pos"] == pos]
    for k in (2, 3, 4):
        beta = np.linalg.lstsq(F(a, k), np.array([r["act"] for r in a]), rcond=None)[0]; pr[k] += list(F(b, k) @ beta)
        if k == 4: print(pos, "actual ~ 1 + props + salary + own:", np.round(beta, 3))
    base += b
act_ = np.array([r["act"] for r in base]); c = lambda x: np.corrcoef(act_, x)[0, 1]
print(f"2025 test (n {len(base)}): corr props {c([r['props'] for r in base]):.3f} | SS {c([r['ss'] for r in base]):.3f} | fit props {c(pr[2]):.3f} | +salary {c(pr[3]):.3f} | +salary+own {c(pr[4]):.3f} | avg(props, SS) {c([(r['props']+r['ss'])/2 for r in base]):.3f}")
