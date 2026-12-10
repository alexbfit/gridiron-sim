import pickle, sys, os
R = os.path.expanduser('~/nbapbp/res')
for arm in sys.argv[1:]:
    res = pickle.load(open(f'{R}/{arm}.pkl.part', 'rb'))
    for sd in (1, 2, 3):
        pickle.dump({sid: v[sd] for sid, v in res.items() if sd in v}, open(f'{R}/{arm}_s{sd}.pkl.part', 'wb'))
