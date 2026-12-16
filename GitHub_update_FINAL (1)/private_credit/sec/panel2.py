# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
from dedupe import dedupe
import csv,gzip,json,re,collections,datetime as dt
R=list(csv.DictReader(open('panel_raw.csv')))
by=collections.defaultdict(list)
for r in R: by[r['ticker']].append(r)
num=lambda x: float(x) if x not in ('',None,'None') else None
pat=re.compile(r'(\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}/\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2},? \d{4}|\b20[2-4]\d-\d{2}-\d{2})')
def mat(p):
    m=p['maturity'] if p['maturity'] not in('','None') else None
    if m: return m[:10]
    x=pat.search(p['id'])
    return x.group(0) if x else None
def strip_mat(i): return ' '.join(pat.sub('',re.sub(r'\d+(\.\d+)?\s?%','',i)).split())
def load(t,per):
    try: return dedupe(list(csv.DictReader(gzip.open(f'pos/{t}_{per}.csv.gz','rt'))))
    except: return []
def todate(s):
    for f in ('%Y-%m-%d','%m/%d/%Y','%m/%d/%y','%m/%Y','%b %d, %Y','%B %d, %Y','%b. %d, %Y'):
        try: return dt.datetime.strptime(s.replace(',',', ').replace(',  ',', ') if '%d,' in f else s,f)
        except: pass
    return None
def quarterize(entries,period):
    """entries: [name,start,end,val] lists; return 3-month value ending at period for the first available name"""
    for name in ('InterestIncomeOperatingPaidInKind','InterestAndDividendIncomeOperatingPaidInKind','PaidInKindInterest','GrossInvestmentIncomeOperating','InvestmentIncomeInterestAndDividend'):
        d={(a,b):float(v) for n,a,b,v in entries if n==name and b==period}
        if not d: continue
        for (a,b),v in d.items():
            if (dt.date.fromisoformat(b)-dt.date.fromisoformat(a)).days<100: return name,v,None
        return name,None,d   # only YTD available
    return None,None,None

EQ=re.compile(r"(?i)member'?s interest|common (stock|units|equity)|preferred|warrant|\bLP interest|\bunits\b|treasury|money market|short-term investment|cash equivalent|\bfund\b.*interest")
def isdebt(p,num):
    par=num(p['par']); fv=num(p['fv'])
    if not par or par<=0 or fv is None: return False
    if EQ.search(p['id']): return False
    r=fv/par
    return 0.02<=r<=1.6
out=[]
haspik={t:any((num(p['pik_rate']) or 0)>0 for r in rows if r['status']=='ok' for p in load(t,r['period'])) for t,rows in by.items()}
for t,rows in by.items():
    rows.sort(key=lambda r:r['period'])
    prevP=None; ytd={}
    for r in rows:
        o=dict(r)
        P=load(t,r['period']) if r['status']=='ok' else []
        debt=[p for p in P if isdebt(p,num)]
        if debt and prevP:
            prev={p['id']:p for p in prevP}; prevs={strip_mat(p['id']):p for p in prevP}
            dfv=sum(num(p['fv']) for p in debt); matched=0; newpik=0; ext=0; extbase=0
            for p in debt:
                q=prev.get(p['id']) or prevs.get(strip_mat(p['id']))
                if not q: continue
                matched+=num(p['fv'])
                if (num(p['pik_rate']) or 0)>0 and not (num(q['pik_rate']) or 0)>0: newpik+=num(p['fv'])
                m1,m0=mat(p),mat(q)
                if m1 and m0:
                    extbase+=num(p['fv'])
                    d1,d0=todate(m1),todate(m0)
                    if d1 and d0 and (d1-d0).days>90: ext+=num(p['fv'])
            o['match_rate']=matched/dfv if dfv else None
            o['new_pik']=newpik/matched if matched else None
            o['mat_ext']=ext/extbase if extbase>0.3*dfv else None
        prevP=P if P else prevP if False else P
        # PIK income share (quarter)
        if r['status']=='ok':
            pi=json.loads(r['pik_inc'] or '[]'); ti=json.loads(r['tii'] or '[]')
            n1,v1,y1=quarterize(pi,r['period']); n2,v2,y2=quarterize(ti,r['period'])
            # derive quarter from YTD minus previous YTD
            def q_from(n,v,y,key):
                if v is not None: return v
                if y:
                    (a,b),val=max(y.items(),key=lambda kv:kv[0][0]*-1) if False else sorted(y.items(),key=lambda kv:kv[0][0])[0]
                    pv=ytd.get((key,n,a))
                    ytd[(key,n,a)]=val
                    return val-pv if pv is not None else None
                return None
            for key,(n,v,y) in (('pik',(n1,v1,y1)),('tii',(n2,v2,y2))):
                if y:
                    for (a,b),val in y.items(): ytd_key=(key,n,a)
            pq=q_from(n1,v1,y1,'pik'); tq=q_from(n2,v2,y2,'tii')
            o['pik_inc_q']=pq; o['tii_q']=tq
            o['pik_inc_share']=pq/tq if pq is not None and tq else None
        if not haspik[t]: o['pik_pos']=None; o['new_pik']=None
        out.append(o)
keys=['ticker','period','form','filed','status','n_pos','tot_cost','tot_fv','pos_cov','debt_share','na_cost','na_fv','na_src','low90','low80','pik_pos','pik_inc_share','new_pik','mat_ext','match_rate']
with open('panel.csv','w',newline='') as g:
    w=csv.DictWriter(g,fieldnames=keys,extrasaction='ignore'); w.writeheader(); w.writerows(out)
ok=[o for o in out if o['status']=='ok']
for k in ['na_cost','low90','pik_pos','pik_inc_share','new_pik','mat_ext','match_rate']:
    v=[o[k] for o in ok if o.get(k) not in (None,'')]
    print(k,len(v), 'median %.3f'%sorted(map(float,v))[len(v)//2] if v else '')
