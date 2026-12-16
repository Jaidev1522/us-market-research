# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.WORK_DIR)
V='' if _os.environ.get('VARIANT','core')=='core' else '_'+_os.environ['VARIANT']
import json,collections,numpy as np,math
R=json.load(open(f'bt_rows{V}.json'))
byq=collections.defaultdict(list)
for o in R: byq[o['cq']].append(o)
def tstat(sk,ok,h):
    d=[]
    for q,os_ in sorted(byq.items()):
        v=sorted([o for o in os_ if o.get(sk) is not None and o.get(ok) is not None],key=lambda o:o[sk])
        if len(v)<9: continue
        k=len(v)//3; d.append(np.mean([o[ok] for o in v[-k:]])-np.mean([o[ok] for o in v[:k]]))
    d=np.array(d); n_eff=max(len(d)/h,1)
    return d.mean(), d.mean()/(d.std(ddof=1)/math.sqrt(n_eff)) if len(d)>2 else None, len(d)
out={}
for sk in ['stress_score','GAP_A_calm_10%','MIM_A_calm','GAP_A_trail_10%','GAP_B_10%']:
    for ok,h in [('ev_nav5',4),('div_cut_12m',4),('nav_chg_4q',4),('rel_tr_12m',4),('rel_tr_6m',2)]:
        m,t,n=tstat(sk,ok,h); out[f'{sk}|{ok}']=(m,t,n); print(f'{sk:16} {ok:12} top-bottom {m:+.3f} t~{t:+.2f} (overlap-adj) quarters {n}')
# quadrants: stress above/below median x market markdown above/below median (per quarter)
Q=collections.defaultdict(list)
for q,os_ in byq.items():
    v=[o for o in os_ if o.get('stress_score') is not None and o.get('MIM_A_calm') is not None]
    if len(v)<9: continue
    ms=np.median([o['stress_score'] for o in v]); mm=np.median([o['MIM_A_calm'] for o in v])
    for o in v:
        lab=('High stress' if o['stress_score']>ms else 'Low stress')+' / '+('market worried' if o['MIM_A_calm']>mm else 'market calm')
        o['quad']=lab; Q[lab].append(o)
quad={}
for lab,os_ in sorted(Q.items()):
    f=lambda k:[o[k] for o in os_ if o.get(k) is not None]
    quad[lab]=dict(n=len(os_),nav5=np.mean(f('ev_nav5')),divcut=np.mean(f('div_cut_12m')),navchg=np.mean(f('nav_chg_4q')),rel12=np.mean(f('rel_tr_12m')))
    print(lab,{k:(round(v,3) if isinstance(v,float) else v) for k,v in quad[lab].items()})
json.dump(dict(t=out,quad=quad),open(f'bt2{V}.json','w'),default=float)
json.dump(R,open(f'bt_rows{V}.json','w'))
