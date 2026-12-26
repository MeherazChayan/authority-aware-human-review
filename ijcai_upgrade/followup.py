from run import *
rows=[]
for sc in ['exact','noisy','biased','shifted','authority_error']:
  for seed in range(27001,27041):
    a=generate(seed,120,sc);p,u,t,w,m=[a[x] for x in ('ps','us','ts','w','m')]
    pcontained=(a['p']>=a['pl']-1e-12)&(a['p']<=a['ph']+1e-12)
    ucontained=a['u']>=a['ul']-1e-12;tcontained=a['t']>=a['tl']-1e-12
    ccontained=w==a['wt']
    rows.append(dict(scenario=sc,seed=seed,p_coverage=pcontained.mean(),u_lower_coverage=ucontained.mean(),t_lower_coverage=tcontained.mean(),joint_point_coverage=(pcontained&ucontained&tcontained&ccontained).mean(),joint_batch_coverage=(pcontained&ucontained&tcontained&ccontained).all()))
pd.DataFrame(rows).to_csv(P/'coverage.csv',index=False)
rows=[]
for seed in range(27201,27241):
  a=generate(seed,120,'noisy');p,u,t,w,m=[a[x] for x in ('ps','us','ts','w','m')]
  r=robust(*[a[x] for x in ('pl','ph','ul','tl')],w,m)
  l0,s0,l1,s1=r[:4];k=24;B=l0.sum()+.35*(l1-l0)[top(l0-l1,k)].sum()
  for method,vals in [('Nominal-cap',values(p,u,t,w,m)),('Robust-cap',r[:4])]:
    q,st=solve(*vals,k,B)
    if st==0:
      # single shared corner maximizes unsafe loss for every allocation.
      loss=np.where(q,l1,l0).sum()
      rows.append(dict(seed=seed,method=method,loss=100*loss/120,cap=100*B/120,violation=loss>B+1e-7))
    else:rows.append(dict(seed=seed,method=method,status=st))
pd.DataFrame(rows).to_csv(P/'corner_stress.csv',index=False)
rows=[]
for n in [120,500,2000,10000]:
  for seed in [27301,27302,27303]:
    a=generate(seed,n,'noisy');w,m=a['w'],a['m'];r=robust(*[a[x] for x in ('pl','ph','ul','tl')],w,m);k=n//5
    start=time.perf_counter()
    for i in range(30): q=top(r[4],k)
    rows.append(dict(n=n,seed=seed,method='Minimax-cost',runtime_s=(time.perf_counter()-start)/30,status=0))
    if n<=2000:
      l0,s0,l1,s1=r[:4];B=l0.sum()+.35*(l1-l0)[top(l0-l1,k)].sum()
      start=time.perf_counter();q,st=solve(*r[:4],k,B)
      rows.append(dict(n=n,seed=seed,method='Robust-cap',runtime_s=time.perf_counter()-start,status=st))
pd.DataFrame(rows).to_csv(P/'scaling.csv',index=False)
print(pd.read_csv(P/'coverage.csv').groupby('scenario').mean(numeric_only=True).to_string())
print(pd.read_csv(P/'corner_stress.csv').groupby('method').mean(numeric_only=True).to_string())
print(pd.read_csv(P/'scaling.csv').groupby(['n','method']).agg({'runtime_s':'median','status':'max'}).to_string())
