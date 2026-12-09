"""Q240/Q247 analysis (v2: prize in entry-fee units, legal sets only: 150 in 150-max, 20 in 20-max): Showdown prize per entry by rank band, ours (near97 u2) vs the field, 53 real 2024 contests, halves a/b pooled."""
import pickle, csv, os, numpy as np, sdload
FEE = {r["contest_id"]: float(r["entry_fee"]) for r in csv.DictReader(open("/home/user/lb/contests_index.csv"))}
BANDS = [("1st", lambda r, N: r == 0), ("2-10", lambda r, N: (r >= 1) & (r < 10)), ("11-top0.5%", lambda r, N: (r >= 10) & (r < .005 * N)),
         ("0.5-1%", lambda r, N: (r >= .005 * N) & (r < .01 * N)), ("1-5%", lambda r, N: (r >= .01 * N) & (r < .05 * N)), ("5-25%", lambda r, N: (r >= .05 * N) & (r < .25 * N)), ("rest", lambda r, N: r >= .25 * N)]
for n in (150, 20):
    us = {b: [0, 0.0] for b, _ in BANDS}; fd = {b: [0, 0.0] for b, _ in BANDS}; fees = 0; nus = 0; nfd = 0; tie_loss = 0.0
    for h in "ab":
        R = pickle.load(open(f"{sdload.CACHE}/q240_ours+{h}.pkl", "rb"))[f"{n} base u2"]
        MX = {r['contest_id']: r['max_per_user'] for r in csv.DictReader(open('/home/user/lb/contests_index.csv'))}
        for x in R:
            if MX[str(x['cid'])] != str(n): continue
            N = x["NF"]; fA = np.asarray(x["fA"]); pay = np.concatenate([x["pay"], np.zeros(len(fA) + 10)]); fee = FEE[str(x["cid"])]
            # field per-entry prize with tie split
            r0 = np.searchsorted(-fA, -fA - 0.005, side="left"); r1 = np.searchsorted(-fA, -fA + 0.005, side="right"); cp = np.concatenate([[0], np.cumsum(pay)])
            fp = (cp[r1] - cp[r0]) / (r1 - r0) / fee
            for b, f in BANDS:
                m = f(r0, N); fd[b][0] += m.sum(); fd[b][1] += fp[m].sum()
                m2 = f(np.asarray(x["above"]), N); us[b][0] += m2.sum(); us[b][1] += np.asarray(x["pz"])[m2].sum() / fee
            full = pay[np.asarray(x["above"])]; tie_loss += (full - np.asarray(x["pz"]))[np.asarray(x["tie"]) > 0].sum() / fee
            fees += n; nus += n; nfd += len(fA)
    print(f"\n== n {n} in {n}-max rooms (units = entry fees): our return per entry {sum(v[1] for v in us.values())/nus:.3f} (ROI {sum(v[1] for v in us.values())/nus-1:+.1%}); field return per entry {sum(v[1] for v in fd.values())/nfd:.3f}")
    print(f"{'band':11} {'our rate':>9} {'field rate':>10} {'x':>5} | {'our $/hit':>9} {'field $/hit':>11} | {'our $/entry':>11} {'field $/entry':>13}")
    for b, _ in BANDS:
        ur, fr = us[b][0] / nus, fd[b][0] / nfd; uh = us[b][1] / max(us[b][0], 1); fh = fd[b][1] / max(fd[b][0], 1)
        print(f"{b:11} {ur:9.4%} {fr:10.4%} {ur/max(fr,1e-9):5.2f} | {uh:9.2f} {fh:11.2f} | {us[b][1]/nus:11.3f} {fd[b][1]/nfd:13.3f}")
    print(f"tie-split cost to us: {tie_loss/2:.1f} fees per half-set ({tie_loss/sum(v[1] for v in us.values()):.1%} of prize)")
