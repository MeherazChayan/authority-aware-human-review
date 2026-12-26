from calibration import *
groups=['noisy','shifted','authority_error']
margin={g:max(0,quantile(np.array([getscore(generate(s,120,g),24,'expected') for s in range(31001,31400)]))) for g in groups}
family=max(margin.values());print('margins/100', {g:round(x/1.2,3) for g,x in margin.items()},flush=True)
rows=[];cov=[]
for g in groups:
 for seed in range(32001,32151):
    a=generate(seed,120,g);s=getscore(a,24,'expected');nom=model(a)
    cov.append(dict(group=g,seed=seed,single_covered=s<=margin['noisy'],family_covered=s<=family))
    for cap in (30,40,50):
      for name,m in [('Single-calibration',margin['noisy']),('Family-calibration',family)]:
        q,st=solve(*nom,24,cap*1.2-m)
        row=dict(group=g,seed=seed,cap=cap,method=name,margin=m/1.2,status=st,feasible=q is not None,issued_violation=0.)
        if q is not None:
          row.update(evalq(a,q,cap*1.2));row['issued_violation']=float(row['cap_violation'])
        rows.append(row)
d=pd.DataFrame(rows);d.to_csv(P/'family_raw.csv',index=False)
d.groupby(['group','cap','method']).agg(feasible_rate=('feasible','mean'),issued_violation_rate=('issued_violation','mean'),conditional_violation=('cap_violation','mean'),expected_completion=('expected_completion','mean'),expected_loss=('expected_loss','mean')).to_csv(P/'family_summary.csv')
pd.DataFrame(cov).to_csv(P/'family_coverage.csv',index=False)
(P/'family_margins.json').write_text(json.dumps({g:v/1.2 for g,v in margin.items()}|{'family':family/1.2},indent=2))
print(pd.DataFrame(cov).groupby('group').mean(numeric_only=True).to_string())
print(pd.read_csv(P/'family_summary.csv').round(4).to_string(index=False))
