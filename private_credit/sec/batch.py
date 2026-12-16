# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
import json,os,re,sys,time,gzip,io,csv,urllib.request,threading,traceback
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'.')
from soi import parse, positions2
UA={'User-Agent':config.UA,'Accept-Encoding':'gzip'}
C=json.load(open(_os.path.join(_H,'ciks.json')))
lock=threading.Lock(); last=[0.0]
def get(u):
    for k in range(4):
        with lock:
            w=0.13-(time.time()-last[0])
            if w>0: time.sleep(w)
            last[0]=time.time()
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120)
            b=r.read()
            if r.headers.get('Content-Encoding')=='gzip': b=gzip.decompress(b)
            return b
        except Exception as e:
            time.sleep(2+3*k); err=e
    raise err
def filings(t):
    s=json.load(open(f'raw/sub_{t}.json'))['filings']['recent']
    out=[]
    for i,f in enumerate(s['form']):
        if f in('10-Q','10-K','10-KT') and '2021-12-31'<=s['reportDate'][i]<='2026-09-30':
            out.append(dict(t=t,form=f,filed=s['filingDate'][i],period=s['reportDate'][i],acc=s['accessionNumber'][i],xbrl=s['isXBRL'][i]))
    # keep latest filing per period (amendments)
    d={}
    for f in sorted(out,key=lambda x:x['filed']): d[f['period']]=f
    return list(d.values())
os.makedirs('pos',exist_ok=True); os.makedirs('inst_gz',exist_ok=True); os.makedirs('sum',exist_ok=True)
def work(f):
    t=f['t']; key=f"{t}_{f['period']}"
    if os.path.exists(f'sum/{key}.json'): return
    res=dict(f)
    try:
        if not f['xbrl']:
            res['status']='no_xbrl'
        else:
            base=f"https://www.sec.gov/Archives/edgar/data/{C[t]}/{f['acc'].replace('-','')}/"
            idx=json.loads(get(base+'index.json'))
            names=[i['name'] for i in idx['directory']['item']]
            inst=[n for n in names if n.endswith('_htm.xml')] or [n for n in names if n.endswith('.xml') and not re.search(r'_(cal|def|lab|pre)\.xml$|FilingSummary|MetaLinks',n)]
            if not inst: res['status']='no_instance'
            else:
                gzp=f'inst_gz/{key}.xml.gz'
                if not os.path.exists(gzp):
                    with gzip.open(gzp,'wb') as g: g.write(get(base+inst[0]))
                p=f'/tmp/{key}.xml'; open(p,'wb').write(gzip.open(gzp).read())
                F=parse(p); os.remove(p)
                P,meta=positions2(F,f['period']); res['meta']=meta
                # company-level facts (no dims)
                co=[]
                for x in F:
                    if not x['dims'] and x['name'] in ('InvestmentOwnedAtCost','InvestmentOwnedAtFairValue','StockholdersEquity','AssetsNet','NetAssetValuePerShare',
                        'InterestIncomeOperatingPaidInKind','InterestAndDividendIncomeOperatingPaidInKind','DividendIncomeOperatingPaidInKind','PaidInKindInterest',
                        'GrossInvestmentIncomeOperating','InvestmentIncomeInterestAndDividend','InterestIncomeOperating','NetInvestmentIncome'):
                        co.append([x['name'],x['inst'],x['dur'][0] if x['dur'] else None,x['dur'][1] if x['dur'] else None,x['val']])
                res['co']=co; res['n_pos']=len(P); res['status']='ok'
                with gzip.open(f'pos/{key}.csv.gz','wt',newline='') as g:
                    w=csv.writer(g); w.writerow(['id','cost','fv','par','pik_rate','rate','spread','nonaccrual','maturity','notes'])
                    for k,p in P.items():
                        notes=' || '.join(sorted(p['notes']))
                        nac=any(re.search(r'non-?\s?accru',n,re.I) and len(n)<350 for n in p['notes'])
                        w.writerow([' '.join(k.split()),p.get('InvestmentOwnedAtCost'),p.get('InvestmentOwnedAtFairValue'),p.get('InvestmentOwnedBalancePrincipalAmount') or p.get('InvestmentOwnedUnderlyingFaceAmountAtMarketValue'),
                            p.get('InvestmentInterestRatePaidInKind'),p.get('InvestmentInterestRate'),p.get('InvestmentBasisSpreadVariableRate'),
                            int(nac),p.get('maturity'),notes[:500]])
    except Exception as e:
        res['status']='error'; res['err']=repr(e)[:300]
    json.dump(res,open(f'sum/{key}.json','w'))
    print(key,res['status'],res.get('n_pos'),flush=True)
if __name__=='__main__':
    tick=sys.argv[1:] or list(C)
    jobs=[f for t in tick for f in filings(t)]
    print(len(jobs),'filings')
    with ThreadPoolExecutor(6) as ex: list(ex.map(work,jobs))
