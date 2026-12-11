import csv,os,glob,gzip,json,collections
cols=['dfs_id','pid','name','team','opp','position','roster_pos','price','proj.dk_points','proj.dk_std','proj.dk_25_percentile','proj.dk_50_percentile','proj.dk_75_percentile','proj.dk_85_percentile','proj.dk_95_percentile','proj.dk_99_percentile','act.dk_actual','gid']
out=['dk_id','pid','name','team','opp','pos','roster_pos','salary','proj','proj_std','p25','p50','p75','p85','p95','p99','actual','gid','proj_own_mme','proj_own_se','actual_own_milly','milly_contest_id']
idx=list(csv.DictReader(open('/home/user/conv/fields/index.csv')))
big={}
for x in idx:
    if x['slate_dir'] not in big or int(x['entries'])>int(big[x['slate_dir']]['entries']): big[x['slate_dir']]=x
n=0
for d in sorted(glob.glob('nfl/*/*_dk_*')):
    f=d+'/players.csv'
    if not os.path.exists(f): continue
    rows=list(csv.DictReader(open(f)))
    try: src=json.load(gzip.open(d+'/bundle.json.gz')).get('sources') or {}
    except Exception: src={}
    mme=(src.get('flagship_many_entry') or {}).get('ownerships',{}); se=(src.get('flagship_single_entry') or {}).get('ownerships',{})
    act={};cid=''
    if d in big:
        cid=big[d]['contest_id']; L=json.load(gzip.open(f'leaderboards/nfl/contest_{cid}.json.gz'))['lineups']
        c=collections.Counter(i for l in L for i in set(l['pids'])); act={k:100*v/len(L) for k,v in c.items()}
    o='/home/user/conv/players/'+os.path.basename(d)+'.csv.gz'
    with gzip.open(o,'wt',newline='') as g:
        w=csv.writer(g); w.writerow(out)
        for r in rows:
            p=r['pid']; w.writerow([r.get(c,'') for c in cols]+[mme.get(p,''),se.get(p,''),(f"{act[p]:.3f}" if p in act else (0 if act else '')),cid])
    n+=1
print(n)
