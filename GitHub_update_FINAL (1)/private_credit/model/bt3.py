# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.WORK_DIR)
V='' if _os.environ.get('VARIANT','core')=='core' else '_'+_os.environ['VARIANT']
# Robustness: BDC-clustered bootstrap, survivors only, post-2022 only
import json,collections,numpy as np
R=json.load(open(f'bt_rows{V}.json')); DEAD={'BKCC','FCRD','LRFC','MRCC','OBDE'}
rng=np.random.default_rng(7)
def spread(rows,sk,ok):
    byq=collections.defaultdict(list)
    for o in rows: byq[o['cq']].append(o)
    d=[]
    for q,os_ in byq.items():
        v=sorted([o for o in os_ if o.get(sk) is not None and o.get(ok) is not None],key=lambda o:o[sk])
        if len(v)<9: continue
        k=len(v)//3; d.append(np.mean([o[ok] for o in v[-k:]])-np.mean([o[ok] for o in v[:k]]))
    return float(np.mean(d)) if d else None
def boot(rows,sk,ok,B=400):
    by=collections.defaultdict(list)
    for o in rows: by[o['ticker']].append(o)
    T=list(by); est=[]
    for _ in range(B):
        samp=[]
        for i,t in enumerate(rng.choice(T,len(T))):
            samp+= [dict(o,ticker=f'{t}#{i}') for o in by[t]]
        s=spread(samp,sk,ok)
        if s is not None: est.append(s)
    return np.percentile(est,[5,95]), float(np.mean(np.array(est)>0))
res=[]
tests=[('stress_score','ev_nav5'),('stress_score','rel_tr_12m'),('stress_score','div_cut_12m'),('GAP_A_calm_10%','rel_tr_12m'),('GAP_A_calm_10%','ev_nav5'),('MIM_A_calm','rel_tr_12m'),('GAP_A_trail_10%','rel_tr_12m'),('GAP_B_10%','rel_tr_12m')]
variants={'All':R,'Survivors only':[o for o in R if o['ticker'] not in DEAD],'2023+ only':[o for o in R if o['cq']>='2023']}
for sk,ok in tests:
    for vn,rows in variants.items():
        s=spread(rows,sk,ok)
        ci,pp=boot(rows,sk,ok) if vn=='All' else ((None,None),None)
        res.append(dict(signal=sk,outcome=ok,variant=vn,spread=s,ci5=ci[0],ci95=ci[1],share_pos=pp))
        print(f"{sk:16} {ok:12} {vn:15} {s:+.3f}",'' if ci[0] is None else f"90% CI [{ci[0]:+.3f},{ci[1]:+.3f}] P(>0)={pp:.2f}")
json.dump(res,open(f'bt3{V}.json','w'))
