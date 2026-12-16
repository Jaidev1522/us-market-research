# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config; _sys.path.insert(0,_os.path.join(config.ROOT,'sec'))
_os.chdir(config.WORK_DIR)
from dedupe import dedupe
import csv,gzip,re,math,json,collections,datetime as dt
import numpy as np
import os
VENT={'HTGC','TRIN','TPVG','HRZN','RWAY'}
VARIANT=os.environ.get('VARIANT','core')
P4=config.SEC_DIR; BB=config.BBG_DIR if VARIANT=='core' else config.BBG_VENTURE_DIR
OUT='' if VARIANT=='core' else '_'+VARIANT
def num(x):
    try: return float(x)
    except: return None
D=lambda s: dt.date.fromisoformat(s[:10])
panel=[r for r in csv.DictReader(open(f'{P4}/panel.csv')) if VARIANT!='core' or r['ticker'] not in VENT]
mkt=collections.defaultdict(list)
for r in csv.DictReader(open(f'{BB}/mkt_monthly.csv')):
    if num(r['px']) is not None: mkt[r['ticker']].append((D(r['date']),num(r['px']),num(r['p_nav']),num(r['mkt_cap'])))
for t in mkt: mkt[t].sort()
navq=collections.defaultdict(dict)
for r in csv.DictReader(open(f'{BB}/nav_quarterly.csv')):
    navq[r['ticker']][D(r['date'])]=dict(nav=num(r['nav_ps']),na=num(r['net_assets']),ta=num(r['total_assets']))
divs=collections.defaultdict(list)
for r in csv.DictReader(open(f'{BB}/dividends.csv')):
    if 'Cash' in r['type']: divs[r['ticker']].append((D(r['ex_date']),float(r['amount'])))
INTERNAL={'MAIN','CSWC','PFX'}
BASE_NOTE={}
def cq(d):  # calendar quarter end on/after d
    q=(d.month-1)//3; m=3*q+3; y=d.year
    return (dt.date(y,m,31) if m in(3,12) else dt.date(y,m,30))
def nav_at(t,per):
    qe=cq(per); rows=navq.get(t,{})
    for k in sorted(rows,reverse=True):
        if k<=qe+dt.timedelta(days=5) and rows[k]['nav']: return rows[k],k
    return None,None
def mkt_after(t,day):
    for x in mkt.get(t,[]):
        if x[0]>=day: return x
    return None
# --- stressed bucket from positions (union of flags) ---
pat=re.compile(r'(\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}/\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2},? \d{4}|\b20[2-4]\d-\d{2}-\d{2})')
def strip(i): return ' '.join(pat.sub('',re.sub(r'\d+(\.\d+)?\s?%','',i)).split())
def load(t,per):
    try: return dedupe(list(csv.DictReader(gzip.open(f'{P4}/pos/{t}_{per}.csv.gz','rt'))))
    except: return []
def matd(p):
    m=p['maturity'] if p['maturity'] not in('','None') else None
    s=m or (pat.search(p['id']).group(0) if pat.search(p['id']) else None)
    if not s: return None
    for f in ('%Y-%m-%d','%m/%d/%Y','%m/%d/%y','%m/%Y','%b %d, %Y','%B %d, %Y'):
        try: return dt.datetime.strptime(s[:10] if f=='%Y-%m-%d' else s,f)
        except: pass
EQ=re.compile(r"(?i)member'?s interest|common (stock|units|equity)|preferred|warrant|\\bLP interest|\\bunits\\b|treasury|money market|short-term investment|cash equivalent|\\bfund\\b.*interest")
def isdebt(p):
    par=num(p['par']); fv=num(p['fv'])
    if not par or par<=0 or fv is None: return False
    if EQ.search(p['id']): return False
    return 0.02<=fv/par<=1.6
by=collections.defaultdict(list)
for r in panel: by[r['ticker']].append(r)
rows=[]
for t,rs in by.items():
    rs.sort(key=lambda r:r['period']); prev=[]
    for r in rs:
        per=D(r['period']); filed=D(r['filed'])
        P=load(t,r['period']) if r['status']=='ok' else []
        o=dict(ticker=t,period=per,cq=cq(per),filed=filed)
        nv,nvd=nav_at(t,per)
        o['nav_ps']=nv['nav'] if nv else None; o['net_assets']=nv['na'] if nv else None; o['total_assets']=nv['ta'] if nv else None
        m=mkt_after(t,filed)
        if m and o['nav_ps'] and (m[0]-filed).days<45:
            o['obs_date']=m[0]; o['px']=m[1]; o['p_nav']=m[1]/o['nav_ps']; o['mkt_cap']=m[3]
        # components
        o['NA']=num(r['na_cost']) if num(r['na_cost']) is not None else num(r['na_fv'])
        o['PIK']=num(r['pik_pos']) if num(r['pik_pos']) is not None else num(r['pik_inc_share'])
        okext=num(r['mat_ext']) is not None and num(r['mat_ext'])<=0.5
        okpik=num(r['new_pik']) is not None and num(r['new_pik'])<=0.5
        a=[x for x,g in ((num(r['new_pik']),okpik),(num(r['mat_ext']),okext)) if x is not None and g]
        o['AMEND']=min(sum(a),0.15) if a and (num(r['match_rate']) or 0)>=0.5 else None  # capped at ~p95: big values are mostly amend-and-extend refis
        o['LOW']=num(r['low90'])
        # stressed bucket ($M)
        sfv=None; src=None
        debt=[p for p in P if isdebt(p)]
        if debt:
            pv={p['id']:p for p in prev}; ps={strip(p['id']):p for p in prev}
            sfv=0
            for p in debt:
                fv=num(p['fv']); q=pv.get(p['id']) or ps.get(strip(p['id']))
                flag=p['nonaccrual']=='1' or fv/num(p['par'])<0.9
                if q and not flag:
                    if okpik and (num(p['pik_rate']) or 0)>0 and not (num(q['pik_rate']) or 0)>0: flag=True
                    d1,d0=(matd(p),matd(q)) if okext else (None,None)
                    if d1 and d0 and (d1-d0).days>90: flag=True
                sfv+=fv if flag else 0
            sfv/=1e6; src='positions'
            # add non-accrual FV reported in text if larger (flags often incomplete)
            if num(r['na_fv']) and num(r['tot_fv']) and num(r['na_fv'])<0.3:
                nafv=num(r['na_fv'])*num(r['tot_fv'])/1e6
                if nafv>sfv: sfv=nafv; src='text NA (larger)'
        elif num(r['na_fv']) is not None and o['total_assets']:
            sfv=num(r['na_fv'])*o['total_assets']; src='NA only (no loan detail)'
        if sfv is not None and o.get('net_assets') and sfv>0.6*o['net_assets']*1.0 and src=='positions':
            o['stressed_check']='review'
        o['stressed_fv']=sfv; o['stressed_src']=src
        if P: prev=P
        # dividends: trailing 12m regular+special cash before obs/filed date
        ref=o.get('obs_date',filed)
        dv=divs.get(t,[]); first=min((d_ for d_,_ in dv),default=None)
        o['div_12m']=sum(a for d_,a in dv if ref-dt.timedelta(days=365)<d_<=ref)
        # dividend history starts Dec 2021: annualize when the window is truncated
        if first and first>ref-dt.timedelta(days=365) and (ref-first).days>=80:
            o['div_12m']*=365/((ref-first).days+45); o['div_annualized']=1
        rows.append(o)
# --- z-scores per calendar quarter ---
comp=['NA','PIK','AMEND','LOW']
byq=collections.defaultdict(list)
for o in rows: byq[o['cq']].append(o)
for q,os_ in byq.items():
    for c in comp:
        v=[o[c] for o in os_ if o[c] is not None]
        if len(v)>=8:
            mu=np.mean(v); sd=np.std(v)
            for o in os_: o['z_'+c]=(o[c]-mu)/sd if o[c] is not None and sd>0 else None
    for o in os_:
        zs=[o.get('z_'+c) for c in comp if o.get('z_'+c) is not None]
        o['n_comp']=len(zs); o['stress_score']=float(np.mean(zs)) if len(zs)>=2 else None
# --- supported markdown ---
H={'5%':0.05,'10%':0.10,'30%':0.30}
for o in rows:
    for k,h in H.items():
        o['SM_'+k]=h*o['stressed_fv']/o['net_assets'] if o['stressed_fv'] is not None and o['net_assets'] else None
# --- market-implied markdown, Method A ---
for t in by:
    ms=mkt.get(t,[]); nv=navq.get(t,{})
    # monthly P/NAV using Bloomberg ratio for baselines
    pn=[(d_,x[2]) for x in ms for d_ in [x[0]] if x[2]]
    b1=[v for d_,v in pn if dt.date(2023,1,1)<=d_<=dt.date(2025,6,30)]
    base1=float(np.mean(b1)) if len(b1)>=6 else None
    if base1 is None and pn:   # listed after the calm window (OTF): first 3 months after listing
        f3=sorted(pn)[:3]; base1=float(np.mean([v for _,v in f3])) if len(f3)==3 else None
        BASE_NOTE[t]='first 3 months after listing'
    for o in rows:
        if o['ticker']!=t: continue
        o['base_calm']=base1; o['base_note']=BASE_NOTE.get(t,'Jan 2023-Jun 2025 avg')
        if o.get('p_nav') and base1: o['MIM_A_calm']=1-o['p_nav']/base1
        ref=o.get('obs_date')
        if ref:
            tr=[v for d_,v in pn if ref-dt.timedelta(days=730)<=d_<ref-dt.timedelta(days=20)]
            if len(tr)>=12:
                o['base_trail']=float(np.mean(tr)); o['MIM_A_trail']=1-o['p_nav']/o['base_trail']
# --- Method B: cross-sectional regression each quarter ---
for q,os_ in byq.items():
    X=[];Y=[];idx=[]
    for o in os_:
        if o.get('p_nav') and o.get('nav_ps') and o.get('mkt_cap') and o.get('net_assets') and o.get('total_assets'):
            dy=o['div_12m']/o['nav_ps'] if o['nav_ps'] else 0
            X.append([1,dy,1 if o['ticker'] in INTERNAL else 0,math.log(o['mkt_cap']),o['total_assets']/o['net_assets']]); Y.append(o['p_nav']); idx.append(o)
    if len(Y)>=15:
        X=np.array(X);Y=np.array(Y); b,*_=np.linalg.lstsq(X,Y,rcond=None)
        fit=X@b
        for o,f in zip(idx,fit): o['pnav_fit_B']=float(f); o['MIM_B']=1-o['p_nav']/f
        for o in os_: o['_B']=b.tolist()
# --- gaps ---
for o in rows:
    for mk in ('MIM_A_calm','MIM_A_trail','MIM_B'):
        for k in H:
            if o.get(mk) is not None and o.get('SM_'+k) is not None: o[f'GAP_{mk[4:]}_{k}']=o[mk]-o['SM_'+k]
# rank by headline gap per quarter
for q,os_ in byq.items():
    g=[o for o in os_ if o.get('GAP_A_calm_10%') is not None]
    for i,o in enumerate(sorted(g,key=lambda o:-o['GAP_A_calm_10%'])): o['rank_gap']=i+1; o['n_rank']=len(g)
json.dump([{k:(str(v) if isinstance(v,dt.date) else v) for k,v in o.items()} for o in rows],open(f'model_rows{OUT}.json','w'))
print(len(rows))
ok=[o for o in rows if o.get('GAP_A_calm_10%') is not None]; print('with headline gap',len(ok))
for k in ['stress_score','SM_10%','MIM_A_calm','MIM_A_trail','MIM_B','GAP_A_calm_10%']:
    v=[o[k] for o in rows if o.get(k) is not None]; print(k,len(v),'median %.3f p10 %.3f p90 %.3f'%(np.median(v),np.percentile(v,10),np.percentile(v,90)))
