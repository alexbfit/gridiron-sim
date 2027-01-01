import sys,os,json,glob,gzip,csv
R='/home/user/gridiron-sim'; sys.path[:0]=[R+'/jobs']
import numpy as np,pandas as pd
from collections import defaultdict
from common import norm_name
from sports import props_nba as N
import props as F
D='/root/w/data/'
rng=np.random.default_rng(1)
NSD=dict(player_reception_yds=lambda m:4+.52*m+6,player_rush_yds=lambda m:5+.42*m+4,player_pass_yds=lambda m:70,player_receptions=lambda m:np.sqrt(1.3*max(m,.5)))
def nconv(st,pt,p):
    if p is None: return pt
    return max(0,pt+NSD[st](pt)*N.z_of(p))
def perbook(out,conv,stats):
    """{(name,stat):{book:estimate}} from each book's most balanced Over/Under rung"""
    ou=defaultdict(dict)
    for pl,mk,lab,pr,pt,b in out:
        s=stats.get(mk)
        if s and lab in('Over','Under') and pt not in(None,'') and pr not in(None,''): ou[(norm_name(pl),s,b,float(pt))][lab]=float(pr)
    best={}
    for (n,s,b,pt),d in ou.items():
        if len(d)<2: continue
        o,u=N.implied(d['Over']),N.implied(d['Under']);p=o/(o+u)
        k=(n,s,b)
        if k not in best or abs(p-.5)<abs(best[k][1]-.5): best[k]=(pt,p)
    r=defaultdict(dict)
    for (n,s,b),(pt,p) in best.items(): r[(n,s)][b]=conv(s,pt,p)
    return r
SHARP=('pinnacle','circasports','fanduel')
SOFT=('draftkings','williamhill_us','betmgm','fanatics','betrivers','bovada','betonlineag','fanduel')
def mk(r,extra,live,act,sl,sp):
    rows=[]
    for (n,s),b in r.items():
        if (n,s) not in live or (n,s) not in act: continue
        k=extra.get((n,s)); sh=[b[x] for x in SHARP if x in b]+([k] if k is not None else [])
        if len(sh)<2 or not('pinnacle' in b or 'circasports' in b): continue
        so=[b[x] for x in SOFT if x in b]
        if len(so)<3: continue
        bk=np.mean(so)
        rows.append(dict(sp=sp,slate=sl,n=n,stat=s,act=act[(n,s)],live=live[(n,s)],allbk=(bk+k)/2 if k is not None else bk,sharp=np.mean(sh),pin=b.get('pinnacle'),circa=b.get('circasports'),fd=b.get('fanduel'),soft=bk,nb=len(so)))
    return rows
def nba():
    b=pd.read_parquet(D+'player_box_2027.parquet'); b=b[pd.to_numeric(b.minutes,errors='coerce')>0]
    b=b.assign(d=b.game_date.astype(str).str[:10],k=b.athlete_display_name.map(norm_name))
    A=defaultdict(dict)
    for x in b.itertuples():
        for s,c in dict(pts='points',reb='rebounds',ast='assists',fg3='three_point_field_goals_made').items(): A[x.d][(x.k,s)]=float(getattr(x,c))
    S={k:v for k,v in N.MARKET_STAT.items() if v in('pts','reb','ast','fg3')}; out=[]
    for f in sorted(glob.glob(R+'/data/sports/nba/20*/props_raw.json')):
        d=json.load(open(f)); day=f.split('/')[-2]; o=[tuple(x) for x in d.get('odds_api_outcomes') or []]
        if not any(x[5]=='pinnacle' for x in o): continue
        kal=d['kalshi_means']; lv=N.merge_sources(N.collect_outcomes(o),kal)
        L={(n,s):v for n,r in lv.items() for s,v in r.items()}; K={(n,s):v for n,r in kal.items() for s,v in r.items()}
        out+=mk(perbook(o,N.line_to_mean,S),K,L,A[day],day,'nba')
    return pd.DataFrame(out)
NM={'player_reception_yds':'receiving_yards','player_rush_yds':'rushing_yards','player_receptions':'receptions','player_pass_yds':'passing_yards'}
def nflact(y):
    s=pd.read_parquet(D+f'stats_player_week_{y}.parquet'); sn=pd.read_parquet(D+f'snap_counts_{y}.parquet'); A=defaultdict(dict)
    for x in sn[sn.offense_snaps>0].itertuples():
        for m in NM: A[x.week][(norm_name(x.player),m)]=0.
    for x in s[s.season_type=='REG'].to_dict('records'):
        for m,c in NM.items(): A[x['week']][(norm_name(x['player_display_name']),m)]=float(x[c] or 0)
    return A
def nfl(out_by_wk,y):
    A=nflact(y);out=[]
    for w,o in out_by_wk.items():
        L={(n,m):v for n,(l,_) in F.collect(iter(o)).items() for m,v in l.items() if m in NM}
        out+=mk(perbook(o,nconv,{m:m for m in NM}),{},L,A[w],f'{y}-{w}',f'nfl{y}')
    return pd.DataFrame(out)
def live26():
    r={}
    for w in(15,16):
        f=glob.glob(R+f'/data/props_live/nfl/DK-2026-{w}-main/*T1202Z.json.gz')[0]; r[w]=[tuple(x[2:]) for x in json.load(gzip.open(f))['outcomes']]
    return nfl(r,2026)
def report(d,title):
    print('\n##',title,'n',len(d),'slates',d.slate.nunique()); res=[]
    for s,g in [('ALL',d)]+list(d.groupby('stat')):
        sc=g.groupby('stat').act.transform(lambda a:max(a.std(),1e-6)); cl=(g.slate+g.stat.map(lambda x:'')+'|'+g.n).values
        row=dict(stat=s,n=len(g)); w=1/sc
        for c in('live','allbk','sharp','pin','fd','circa'):
            m=g[c].notna(); e=(g.act-g[c])[m]*w[m]; l=(g.act-g.live)[m]*w[m]
            row[c]=f"{(e.abs().mean()/l.abs().mean()-1)*100:+.2f}%/{((e**2).mean()/(l**2).mean()-1)*100:+.2f}%" 
        # slope: does reality move toward sharp when it differs from live / allbk?
        for base in('live','allbk'):
            for c in('sharp','pin'):
                m=g[c].notna(); x=((g[c]-g[base])*w)[m].values; y=((g.act-g[base])*w)[m].values
                x=x-pd.Series(x).groupby(g.stat[m].values).transform('mean').values; y=y-pd.Series(y).groupby(g.stat[m].values).transform('mean').values
                b=(x*y).sum()/(x*x).sum(); c_=pd.Series(x*(y-b*x)).groupby(cl[m.values]).sum(); se=np.sqrt((c_**2).sum())/(x*x).sum()
                row[f'b_{c}|{base}']=f'{b:+.2f}({se:.2f})'
        res.append(row)
    print(pd.DataFrame(res).to_string(index=False))
    for c in('sharp','pin'):
        q=d[d[c].notna()].copy(); q['gap']=(q[c]-q.allbk)/q.groupby('stat').act.transform('std'); q=q[q.act!=q.allbk]
        t=q.gap.abs().quantile(.8); q=q[q.gap.abs()>=t]; mid=(q[c]+q.allbk)/2; h=((q.act>mid)==(q.gap>0)); print(f'  top-20% disagreements {c} vs allbook: closer {h.mean():.3f} n={len(q)} se {.5/np.sqrt(len(q)):.3f}, mean gap {q.gap.abs().mean():.3f} sd')
if __name__=='__main__':
    a=nba(); report(a,'NBA live 12/17-12/31'); b=live26(); report(b,'NFL live wk15-16'); a.to_pickle('/root/w/nba.pkl'); b.to_pickle('/root/w/nfl26.pkl')
