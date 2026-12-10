import numpy as np
from t3lib import select
def q4(L, sc, Pl, N=4, n=20):   # roadmap Q563: k3 kept-50 order then the rest of the k3 order, at most N entries per QB
    order = list(select(L, sc, 50)); seen = set(order); order += [j for j in np.argsort(-sc) if j not in seen]; cnt, out = {}, []
    for j in order:
        q = next((i for i in L[j] if Pl[i]["pos"] == "QB"), None)
        if cnt.get(q, 0) >= N: continue
        cnt[q] = cnt.get(q, 0) + 1; out.append(j)
        if len(out) == n: break
    return np.array(out)
