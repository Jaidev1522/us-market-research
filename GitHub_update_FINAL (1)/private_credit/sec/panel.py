# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
from dedupe import dedupe
import json,glob,gzip,csv,re,collections

EQ=re.compile(r"(?i)member'?s interest|common (stock|units|equity)|preferred|warrant|\bLP interest|\bunits\b|treasury|money market|short-term investment|cash equivalent|\bfund\b.*interest")
def isdebt(p,num):
    par=num(p['par']); fv=num(p['fv'])
    if not par or par<=0 or fv is None: return False
    if EQ.search(p['id']): return False
    r=fv/par
    return 0.02<=r<=1.6
rows=[]
for f in sorted(glob.glob('sum/*.json')):
    s=json.load(open(f)); t,per=s['t'],s['period']; key=f'{t}_{per}'
    r=dict(ticker=t,period=per,form=s['form'],filed=s['filed'],status=s['status'])
    if s['status']!='ok':
        try: th=json.load(open(f'natxt_html/{key}.json'))
        except: th=None
        if th and th[0] not in('err','$') and th[0] is not None and th[0]<30:
            r['na_cost']=th[0]/100; r['na_fv']=th[1]/100 if th[1] is not None and th[1]<30 else None; r['na_src']='filing text (HTML)'
        rows.append(r); continue
    m=s.get('meta',{}); co=s.get('co',[])
    tc=[float(v) for n,i,a,b,v in co if n=='InvestmentOwnedAtCost' and i==per]; tf=[float(v) for n,i,a,b,v in co if n=='InvestmentOwnedAtFairValue' and i==per]
    tot_cost=max(tc) if tc else None; tot_fv=max(tf) if tf else m.get('total_fv')
    r.update(tot_cost=tot_cost,tot_fv=tot_fv,n_pos=s.get('n_pos'))
    P=dedupe(list(csv.DictReader(gzip.open(f'pos/{key}.csv.gz','rt')))) if s.get('n_pos') else []
    num=lambda x: float(x) if x not in ('',None,'None') else None
    if len(P)>=10:
        pfv=sum(num(p['fv']) or 0 for p in P); pcost=sum(num(p['cost']) or 0 for p in P)
        r['pos_cov']=pfv/tot_fv if tot_fv else None
        debt=[p for p in P if isdebt(p,num)]
        dfv=sum(num(p['fv']) for p in debt)
        if dfv>0:
            r['low90']=sum(num(p['fv']) for p in debt if num(p['fv'])/num(p['par'])<0.9)/dfv
            r['low80']=sum(num(p['fv']) for p in debt if num(p['fv'])/num(p['par'])<0.8)/dfv
            r['pik_pos']=sum(num(p['fv']) for p in debt if (num(p['pik_rate']) or 0)>0)/dfv
            r['debt_share']=dfv/pfv if pfv else None
        na=[p for p in P if p['nonaccrual']=='1']
        if na and pcost:
            r['na_cost_pos']=sum(num(p['cost']) or 0 for p in na)/pcost; r['na_fv_pos']=sum(num(p['fv']) or 0 for p in na)/pfv
    # text
    try: tx=json.load(open(f'natxt/{key}.json'))
    except: tx=None
    if tx and tx[0]=='$':
        def money(a,u):
            x=float(a.strip(',.').replace(',',''))
            return x*(1e6 if u==' million' else 1e9 if u==' billion' else 1)
        c=money(tx[1],tx[2]); v=money(tx[3],tx[4])
        for sc in (1,1e3):
            if tot_cost and 0<=c*sc/tot_cost<0.6 and c*sc/tot_cost>0.0005 if c else False:
                r['na_cost_txt']=c*sc/tot_cost; r['na_fv_txt']=v*sc/tot_fv if tot_fv else None; break
        if c==0: r['na_cost_txt']=0; r['na_fv_txt']=0
    elif tx and tx[0]!='err':
        if tx[0] is not None: r['na_cost_txt']=tx[0]/100
        if tx[1] is not None: r['na_fv_txt']=tx[1]/100
    try: th=json.load(open(f'natxt_html/{key}.json'))
    except: th=None
    # pick
    if r.get('na_cost_txt') is not None and r['na_cost_txt']<0.3: r['na_cost']=r['na_cost_txt']; r['na_fv']=r.get('na_fv_txt') if (r.get('na_fv_txt') or 0)<0.3 else None; r['na_src']='text'
    elif r.get('na_fv_txt') is not None and r.get('na_cost_pos') is not None and r['na_fv_txt']<=1.5*r['na_cost_pos']+0.005: r['na_cost']=r['na_cost_pos']; r['na_fv']=r['na_fv_txt']; r['na_src']='positions (cost) + text (FV)'
    elif r.get('na_cost_pos') is not None: r['na_cost']=r['na_cost_pos']; r['na_fv']=r['na_fv_pos']; r['na_src']='positions'
    elif th and th[0] not in('err','$') and th[0] is not None and th[0]<30:
        r['na_cost']=th[0]/100; r['na_fv']=th[1]/100 if th[1] is not None and th[1]<30 else None; r['na_src']='filing text (HTML)'

    # PIK income (company level): store raw durations for later quarterization
    r['pik_inc']=json.dumps([[n,a,b,v] for n,i,a,b,v in co if n in('InterestIncomeOperatingPaidInKind','InterestAndDividendIncomeOperatingPaidInKind','PaidInKindInterest','DividendIncomeOperatingPaidInKind')])
    r['tii']=json.dumps([[n,a,b,v] for n,i,a,b,v in co if n in('GrossInvestmentIncomeOperating','InvestmentIncomeInterestAndDividend')])
    rows.append(r)
keys=['ticker','period','form','filed','status','n_pos','tot_cost','tot_fv','pos_cov','debt_share','na_cost','na_fv','na_src','na_cost_txt','na_fv_txt','na_cost_pos','na_fv_pos','low90','low80','pik_pos','pik_inc','tii']
with open('panel_raw.csv','w',newline='') as g:
    w=csv.DictWriter(g,fieldnames=keys,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
ok=[r for r in rows if r['status']=='ok']
print('filings',len(rows),'xbrl',len(ok))
for k in ['na_cost','low90','pik_pos']: print(k, sum(1 for r in ok if r.get(k) is not None))
print(collections.Counter(r.get('na_src') for r in ok))
