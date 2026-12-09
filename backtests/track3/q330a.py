import json,re,pandas as pd,numpy as np,unicodedata
raw=json.load(open('/tmp/claude-tool-results/408b7dbd-0c2e-50b8-b4cd-6b749171e450/toolu_01AXw6A2pXYcsdPUR6FAe5QN-cce0e84a.json'))[0]['text']
s=re.search(r'string_agg\\":\\"(.*?)\\"\}',raw).group(1)
rows=[r.split('|') for r in s.split(';')]
c=['week','name','pos','team','sal','mean','tgt','rec','ryd','rtd','car','cyd','ctd']
S=pd.DataFrame(rows,columns=c)
for k in c:
    if k not in('name','pos','team'): S[k]=S[k].astype(float)
def nk(x):
    x=unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower(); x=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',x); return re.sub('[^a-z]','',x)
S['k']=S.name.map(nk)
A=pd.read_csv('s26.csv.gz',low_memory=False); A=A[A.season_type=='REG']
A['k']=A.player_display_name.map(nk)
A=A[['k','week','targets','receptions','receiving_yards','receiving_tds','carries','rushing_yards','rushing_tds','fantasy_points_ppr']]
M=S.merge(A,on=['k','week'],how='left')
print(len(S), M.targets.notna().sum())
M=M[M.targets.notna()].copy()
M['dk']=M.fantasy_points_ppr+3*(M.receiving_yards>=100)+3*(M.rushing_yards>=100)
M['tier']=pd.cut(M.sal,[0,5000,6500,99999],labels=['lo','mid','hi'])
M.to_pickle('q330.pkl')
g=M.groupby(['pos','tier'],observed=True)
out=pd.DataFrame({'n':g.size(),'sim':g['mean'].mean(),'act':g.dk.mean(),
 'tgt':g.tgt.mean(),'tgtA':g.targets.mean(),'ryd':g.ryd.mean(),'rydA':g.receiving_yards.mean(),
 'rtd':g.rtd.mean(),'rtdA':g.receiving_tds.mean(),'car':g.car.mean(),'carA':g.carries.mean(),'cyd':g.cyd.mean(),'cydA':g.rushing_yards.mean(),'ctd':g.ctd.mean(),'ctdA':g.rushing_tds.mean()})
pd.set_option('display.width',250); print(out.round(2))
