# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.WORK_DIR)
import json,csv,collections,datetime as dt,math
import numpy as np
from scipy.stats import spearmanr
import os
VOUT='' if os.environ.get('VARIANT','core')=='core' else '_'+os.environ['VARIANT']
R=json.load(open(f'model_rows{VOUT}.json'))
BB=config.BBG_DIR if os.environ.get('VARIANT','core')=='core' else config.BBG_VENTURE_DIR
def num(x):
    try: return float(x)
    except: return None
D=lambda s: dt.date.fromisoformat(s[:10])
navq=collections.defaultdict(dict)
for r in csv.DictReader(open(f'{BB}/nav_quarterly.csv')):
    if num(r['nav_ps']): navq[r['ticker']][D(r['date'])]=num(r['nav_ps'])
px=collections.defaultdict(list)
for r in csv.DictReader(open(f'{BB}/mkt_monthly.csv')):
    if num(r['px']): px[r['ticker']].append((D(r['date']),num(r['px'])))
divs=collections.defaultdict(list)
for r in csv.DictReader(open(f'{BB}/dividends.csv')):
    if 'Cash' in r['type']: divs[r['ticker']].append((D(r['ex_date']),float(r['amount']),r['freq'],r['type']))
MULT={'Monthly':12,'Quarter':4}
def add_q(d,n):
    m=d.month+3*n; y=d.year+(m-1)//12; m=(m-1)%12+1
    import calendar; return dt.date(y,m,calendar.monthrange(y,m)[1])
def nav_at(t,q):
    rows=navq.get(t,{})
    for k in rows:
        if abs((k-q).days)<=5: return rows[k]
    return None
def px_at(t,d):
    for x in px.get(t,[]):
        if x[0]>=d and (x[0]-d).days<=35: return x
    return None
def reg_rate(t,a,b):
    """annualized regular dividend rates for ex-dates in (a,b]"""
    return [(d,amt*MULT[f]) for d,amt,f,ty in sorted(divs.get(t,[])) if ty=='Regular Cash' and f in MULT and a<d<=b]
last_obs=max(D(x[0].isoformat()) for v in px.values() for x in v)
NA={(o['ticker'],o['cq']):o.get('NA') for o in R}
for o in R:
    t=o['ticker']; q=D(o['cq']); obs=D(o['obs_date']) if o.get('obs_date') else None
    n0=nav_at(t,q)
    for h in (2,4):
        n1=nav_at(t,add_q(q,h))
        o[f'nav_chg_{h}q']=n1/n0-1 if n0 and n1 else None
    # NA change over next 2 quarters (percentage points)
    na0=o.get('NA'); na2=NA.get((t,add_q(q,2).isoformat()))
    o['na_chg_2q']=na2-na0 if na0 is not None and na2 is not None else None
    if obs:
        p0=px_at(t,obs)
        for m in (6,12):
            end=obs+dt.timedelta(days=int(30.5*m)); p1=None
            if end<=last_obs:
                c=[x for x in px.get(t,[]) if x[0]<=end+dt.timedelta(days=3)]
                p1=c[-1] if c else None
                if p1 and (end-p1[0]).days>40: p1=None   # stopped trading (acquired/delisted)
            dv=sum(a for d,a,f,ty in divs.get(t,[]) if obs<d<=end)
            o[f'tr_{m}m']=(p1[1]+dv)/p0[1]-1 if p0 and p1 else None
        # dividend cut within 12 months
        if obs+dt.timedelta(days=365)<=last_obs+dt.timedelta(days=31):
            before=reg_rate(t,obs-dt.timedelta(days=400),obs)
            after=reg_rate(t,obs,obs+dt.timedelta(days=365))
            if before and after: o['div_cut_12m']=1 if min(r for _,r in after)<0.98*before[-1][1] else 0
            elif before and not after: o['div_cut_12m']=None
# relative returns: minus cross-sectional median that quarter
byq=collections.defaultdict(list)
for o in R: byq[o['cq']].append(o)
for q,os_ in byq.items():
    for m in (6,12):
        v=[o[f'tr_{m}m'] for o in os_ if o.get(f'tr_{m}m') is not None]
        if len(v)>=8:
            med=float(np.median(v))
            for o in os_:
                if o.get(f'tr_{m}m') is not None: o[f'rel_tr_{m}m']=o[f'tr_{m}m']-med
    # events
    for o in os_:
        o['ev_nav5']=None if o.get('nav_chg_4q') is None else int(o['nav_chg_4q']<=-0.05)
        o['ev_na1']=None if o.get('na_chg_2q') is None else int(o['na_chg_2q']>=0.01)
json.dump(R,open(f'bt_rows{VOUT}.json','w'))
SIGNALS=[('GAP_A_calm_10%','Gap (headline: A calm − SM 10%)'),('GAP_A_trail_10%','Gap (A trailing − SM 10%)'),('GAP_B_10%','Gap (B regression − SM 10%)'),
         ('GAP_A_calm_30%','Gap (A calm − SM 30%)'),('MIM_A_calm','Market-implied markdown alone (A)'),('stress_score','Stress score alone'),('SM_10%','Supported markdown alone (10%)')]
OUT=[('ev_nav5','NAV falls ≥5% within 4 qtrs',1),('div_cut_12m','Regular dividend cut within 12m',1),('ev_na1','Non-accruals up ≥1pt within 2 qtrs',1),
     ('nav_chg_4q','NAV change, next 4 qtrs',0),('rel_tr_12m','12m total return vs median BDC',0),('rel_tr_6m','6m total return vs median BDC',0)]
res=[]
for sk,sl in SIGNALS:
    for ok,ol,isev in OUT:
        hits=[];tops=[];bots=[];allv=[];sp=[]
        rows=[]
        for q,os_ in byq.items():
            v=[o for o in os_ if o.get(sk) is not None and o.get(ok) is not None]
            if len(v)<9: continue
            v.sort(key=lambda o:o[sk]); n=len(v); k=n//3
            bot=v[:k]; top=v[-k:]
            tops+= [o[ok] for o in top]; bots+=[o[ok] for o in bot]; allv+=[o[ok] for o in v]
            rho=spearmanr([o[sk] for o in v],[o[ok] for o in v]).correlation
            if not math.isnan(rho): sp.append(rho)
            rows+=v
        if not allv: continue
        r=dict(signal=sl,outcome=ol,n_obs=len(allv),n_quarters=len(sp),top=np.mean(tops),bottom=np.mean(bots),base=np.mean(allv),avg_spearman=np.mean(sp) if sp else None,
               pooled_spearman=spearmanr([o[sk] for o in rows],[o[ok] for o in rows]).correlation)
        if isev:
            r['lift']=r['top']/r['base'] if r['base'] else None
            ev=sum(allv); r['coverage']=sum(tops)/ev if ev else None
        res.append(r)
json.dump(res,open(f'bt_results{VOUT}.json','w'),default=float)
for r in res:
    if r['signal'].startswith('Gap (headline') or r['signal'] in('Stress score alone','Market-implied markdown alone (A)'):
        print(f"{r['signal'][:28]:28} | {r['outcome'][:34]:34} n={r['n_obs']:3} top={r['top']:.3f} bot={r['bottom']:.3f} base={r['base']:.3f} lift={r.get('lift') or 0:.2f} cov={r.get('coverage') or 0:.2f} rho_q={r['avg_spearman'] if r['avg_spearman'] is not None else 0:.2f}")
