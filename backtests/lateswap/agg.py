import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('lateswap')
import json, numpy as np, collections
WK = [3, 4, 5, 6, 8, 10, 11]
D = {w: json.load(open(f'{OUT}/ls_{w}.json')) for w in WK}
se = lambda x: float(np.std(x) / len(x) ** .5) if len(x) > 1 else float('nan')
print("== OUR 50 LINEUPS AS PLAYED (per week, 7 weeks)")
pol = list(D[11]['lineups'][0]['pol'].keys())
base = None
for p in pol:
    rows = []
    for w in WK:
        R = [r['pol'][p] for r in D[w]['lineups']]; H = [r['pol']['hold'] for r in D[w]['lineups']]
        ch = [i for i, r in enumerate(R) if r['changed'] > 0]
        rows.append(dict(pts=np.mean([r['pts'] for r in R]), prize=np.sum([r['prize'] for r in R]), ev=np.sum([r['ev'] for r in R]),
                         t1=sum(r['pct'] >= .99 for r in R), t10=sum(r['pct'] >= .9 for r in R), ch=len(ch),
                         pos=np.mean([H[i]['rank'] - R[i]['rank'] for i in ch]) if ch else 0.0, up=sum(R[i]['rank'] < H[i]['rank'] for i in ch), dn=sum(R[i]['rank'] > H[i]['rank'] for i in ch),
                         rown=np.mean([r['real_late'] for r in R])))
    if p == 'hold': base = rows
    dp = [a['pts'] - b['pts'] for a, b in zip(rows, base)]; dz = [a['prize'] - b['prize'] for a, b in zip(rows, base)]; de = [a['ev'] - b['ev'] for a, b in zip(rows, base)]
    tch = sum(r['ch'] for r in rows); up = sum(r['up'] for r in rows); dn = sum(r['dn'] for r in rows)
    print(f"{p:48} changed {tch:3d} (up {up:3d} / down {dn:3d}) lateOwn {np.mean([r['rown'] for r in rows]):5.1f} | pts {np.mean(dp):+5.2f} ±{se(dp):.2f} wks+ {sum(x>0 for x in dp)}/7 | top1 {np.mean([r['t1'] for r in rows]):.2f} top10 {np.mean([r['t10'] for r in rows]):.2f} | real$ {np.mean([r['prize'] for r in rows]):6.0f} ({np.mean(dz):+.0f}) | sim$ {np.mean(de):+.1f} wks+ {sum(x>0 for x in de)}/7")
print()
print("== REAL FIELD ENTRIES, by where they stood at the swap point (250 sampled per group per week)")
fpol = list(D[11]['field'][0]['pol'].keys())
for st in ("ahead99", "ahead97", "ahead90", "mid50", "behind"):
    print(f"-- {st}")
    for p in fpol:
        wk = []
        for w in WK:
            F = [r for r in D[w]['field'] if r['stratum'] == st]
            R = [r['pol'][p] for r in F]; H = [r['pol']['hold'] for r in F]
            ch = [i for i, r in enumerate(R) if r['changed'] > 0]
            if not ch: continue
            wk.append(dict(n=len(ch), dpts=np.mean([R[i]['pts'] - H[i]['pts'] for i in ch]), dpct=100 * np.mean([R[i]['pct'] - H[i]['pct'] for i in ch]),
                           up=np.mean([R[i]['rank'] < H[i]['rank'] for i in ch]), dprize=np.mean([R[i]['prize'] - H[i]['prize'] for i in ch]), hprize=np.mean([H[i]['prize'] for i in ch]),
                           dev=np.mean([R[i]['ev'] - H[i]['ev'] for i in ch]), hev=np.mean([H[i]['ev'] for i in ch]), dsd=100 * np.mean([R[i]['ssd'] - H[i]['ssd'] for i in ch]),
                           dp1=100 * np.mean([R[i]['p1'] - H[i]['p1'] for i in ch]), hp1=100 * np.mean([H[i]['p1'] for i in ch]),
                           t1h=np.mean([H[i]['pct'] >= .99 for i in ch]), t1p=np.mean([R[i]['pct'] >= .99 for i in ch]), drown=np.mean([R[i]['real_late'] - H[i]['real_late'] for i in ch])))
        if not wk: continue
        m = lambda k: np.mean([x[k] for x in wk])
        print(f"   {p:28} n {sum(x['n'] for x in wk):4d} ownΔ {m('drown'):+6.1f} | REAL pts {m('dpts'):+5.2f} ±{se([x['dpts'] for x in wk]):.2f} (wks+ {sum(x['dpts']>0 for x in wk)}/{len(wk)}) pctile {m('dpct'):+5.2f} moved up {100*m('up'):3.0f}% top1% {100*m('t1h'):4.1f}→{100*m('t1p'):4.1f} prize ${m('hprize'):6.2f}→{m('hprize')+m('dprize'):6.2f} | SIM ev ${m('hev'):6.2f}→{m('hev')+m('dev'):6.2f} (wks+ {sum(x['dev']>0 for x in wk)}/{len(wk)}) p(top1%) {m('hp1'):4.1f}→{m('hp1')+m('dp1'):4.1f} spreadΔ {m('dsd'):+.2f}")
