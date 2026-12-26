from run import *
import math
from scipy.stats import norm
def model(a):
    return values(a['ps'],a['us'],a['ts'],a['w'],a['m'])
def true(a):
    return values(a['p'],a['u'],a['t'],a['wt'],a['m'])
def realized(a):
    y,wt,m,approve=[a[x] for x in ('y','wt','m','approve')]
    return (~m)*y*wt,approve*y*wt
def score(lhat0,lhat1,l0,l1,k):
    d0=l0-lhat0; d1=l1-lhat1; inc=d1-d0
    return d0.sum()+inc[top(inc,k)].sum()
def getscore(a,k,kind):
    n0,_,n1,_=model(a)
    if kind=='expected':
        t0,_,t1,_=true(a)
    else:t0,t1=realized(a)
    return score(n0,n1,t0,t1,k)
def quantile(scores,alpha=.1):
    rank=math.ceil((len(scores)+1)*(1-alpha))
    return np.sort(scores)[rank-1] if rank<=len(scores) else np.inf
def wilson(k,n):
    z=norm.ppf(.975);p=k/n;d=1+z*z/n
    return ((p+z*z/(2*n)-z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)))/d,(p+z*z/(2*n)+z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)))/d)
def main():
    rng=np.random.default_rng(28300)
    for j in range(100):
        n=8;k=3;h0,h1,l0,l1=[rng.normal(size=n) for _ in range(4)]
        vals=[sum(np.where(q,l1-h1,l0-h0)) for q in itertools.product([0,1],repeat=n) if sum(q)<=k]
        assert np.isclose(score(h0,h1,l0,l1,k),max(vals))
    margins={}
    cal=[]
    for seed in range(28001,28400):
        a=generate(seed,120,'noisy')
        for k in (12,24,48):
            for kind in ('expected','realized'):
                cal.append(dict(seed=seed,k=k,kind=kind,score=getscore(a,k,kind)))
    cal=pd.DataFrame(cal);cal.to_csv(P/'calibration_scores.csv',index=False)
    for (k,kind),z in cal.groupby(['k','kind']):
        margins[(k,kind)]=max(0,quantile(z.score.to_numpy()))
    print('margins per 100:',{str(x):round(y/1.2,4) for x,y in margins.items()},flush=True)
    cert=[];rows=[]
    for sc in ['noisy','shifted','authority_error']:
     for seed in range(29001,29201):
        a=generate(seed,120,sc);nom=model(a);t0,tC0,t1,tC1=true(a);r=robust(*[a[x] for x in ('pl','ph','ul','tl')],a['w'],a['m'])
        for k in (12,24,48):
         for kind in ('expected','realized'):
            s=getscore(a,k,kind)
            cert.append(dict(scenario=sc,seed=seed,k=k,kind=kind,score=s,margin=margins[(k,kind)],covered=s<=margins[(k,kind)]+1e-8))
        for cap in (30,40,50):
          B=cap*1.2
          for name,val,margin in [('Nominal',nom,0),('Box',r[:4],0),('Calibrated',nom,margins[(24,'expected')])]:
            q,st=solve(*val,24,B-margin)
            rec=dict(scenario=sc,seed=seed,cap=cap,method=name,status=st,feasible=q is not None,margin_per100=margin/1.2)
            if q is not None:
                rec.update(evalq(a,q,B))
                rec['bound_loss']=100*(np.where(q,val[2],val[0]).sum()+margin)/120
                rec['issued_violation']=bool(rec['cap_violation'])
                rec['realized_violation']=float(rec['realized_loss']>cap+1e-7)
                rec['registered_bypass']=int(rec['registered_bypass'])
                assert rec['bound_loss']<=cap+1e-5
            else:rec['issued_violation']=False
            rows.append(rec)
    c=pd.DataFrame(cert);c.to_csv(P/'calibration_coverage_raw.csv',index=False)
    a=[]
    for (sc,k,kind),x in c.groupby(['scenario','k','kind']):
        count=int(x.covered.sum());lo,hi=wilson(count,len(x))
        a.append(dict(scenario=sc,k=k,kind=kind,coverage=count/len(x),lo=lo,hi=hi,n=len(x),margin_per100=margins[(k,kind)]/1.2))
    cov=pd.DataFrame(a);cov.to_csv(P/'calibration_coverage.csv',index=False)
    d=pd.DataFrame(rows);d.to_csv(P/'calibration_raw.csv',index=False)
    d['bound_loss']=d['bound_loss'].astype(float)
    summary=d.groupby(['scenario','cap','method']).agg(feasible_rate=('feasible','mean'),issued_violation_rate=('issued_violation','mean'),conditional_violation_rate=('cap_violation','mean'),expected_completion=('expected_completion','mean'),expected_loss=('expected_loss','mean'),realized_loss=('realized_loss','mean'),realized_violation_rate=('realized_violation','mean'),bound_loss=('bound_loss','mean'),n=('seed','size')).reset_index()
    summary.to_csv(P/'calibration_summary.csv',index=False)
    wide=d.pivot(index=['scenario','cap','seed'],columns='method',values='feasible');valid=wide[wide.all(axis=1)].index
    common=d.set_index(['scenario','cap','seed']).loc[d.set_index(['scenario','cap','seed']).index.isin(valid)].reset_index()
    common.groupby(['scenario','cap','method']).agg(n=('seed','size'),expected_completion=('expected_completion','mean'),expected_loss=('expected_loss','mean'),cap_violation=('cap_violation','mean')).to_csv(P/'calibration_common_feasible.csv')
    print('coverage\n',cov[cov.k==24].to_string(index=False),flush=True)
    print('summary\n',summary.round(4).to_string(index=False),flush=True)
    print('statuses',d.status.value_counts().to_dict(),flush=True)
if __name__=='__main__':main()
