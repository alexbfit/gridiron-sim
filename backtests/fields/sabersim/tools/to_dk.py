"""Convert SaberSim leaderboard json.gz + slate players.csv into DK contest-standings csv.gz (lab format)."""
import gzip,json,csv,sys,os,collections
SLOTS=['QB','RB','RB','WR','WR','WR','TE','FLEX','DST']
def convert(lbpath,slatedir,out):
    d=json.load(gzip.open(lbpath))
    P={p['pid']:p for p in csv.DictReader(open(slatedir+'/players.csv'))}
    L=d['lineups']; n=len(L)
    cnt=collections.Counter(); bad=0
    for l in L:
        for i in set(l['pids']): cnt[i]+=1
    users=collections.Counter(l['username'] for l in L); seen=collections.Counter()
    plist=sorted(cnt,key=lambda i:-cnt[i])
    with gzip.open(out,'wt',newline='') as f:
        w=csv.writer(f); w.writerow(['Rank','EntryId','EntryName','TimeRemaining','Points','Lineup','','Player','Roster Position','%Drafted','FPTS'])
        for k,l in enumerate(sorted(L,key=lambda l:l['rank'])):
            u=l['username']; seen[u]+=1
            nm=f"{u} ({seen[u]}/{users[u]})" if users[u]>1 else u
            parts=[]
            for s,i in zip(SLOTS,l['pids']):
                p=P.get(i); 
                if p is None: bad+=1
                parts.append((s,p['name'] if p else i))
            lu=' '.join(f"{s} {x}" for s,x in sorted(parts,key=lambda t:t[0]))
            row=[l['rank'],l['id'],nm,0,l['points'],lu,'']
            if k<len(plist):
                p=P.get(plist[k],{})
                row+= [p.get('name',plist[k]),p.get('position',''),f"{100*cnt[plist[k]]/n:.2f}%",p.get('act.dk_actual','')]
            else: row+=['','','','']
            w.writerow(row)
    return n,bad
if __name__=='__main__':
    print(convert(*sys.argv[1:4]))
