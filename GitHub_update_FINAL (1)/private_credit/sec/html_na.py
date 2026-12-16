# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
import json,glob,os,sys,csv,re,html,gzip
sys.path.insert(0,'.')
from batch import get,C
import natext
from concurrent.futures import ThreadPoolExecutor
os.makedirs('htm',exist_ok=True); os.makedirs('natxt_html',exist_ok=True)
P={r['ticker']+'_'+r['period']:r for r in csv.DictReader(open('panel.csv'))}
todo=[k for k,r in P.items() if r['status']!='ok' or not r['na_cost']]
def prim(t,per):
    s=json.load(open(f'raw/sub_{t}.json'))['filings']['recent']
    i=[k for k,f in enumerate(s['form']) if f in('10-Q','10-K','10-KT') and s['reportDate'][k]==per][-1]
    return f"https://www.sec.gov/Archives/edgar/data/{C[t]}/{s['accessionNumber'][i].replace('-','')}/{s['primaryDocument'][i]}"
def work(k):
    out=f'natxt_html/{k}.json'
    if os.path.exists(out): return
    t,per=k.split('_')
    try:
        p=f'htm/{k}.txt.gz'
        if not os.path.exists(p):
            x=get(prim(t,per)).decode('utf-8','ignore')
            x=html.unescape(re.sub(r'<[^>]+>',' ',x)); x=' '.join(html.unescape(x).split())
            with gzip.open(p,'wt') as g: g.write(x)
        txt=gzip.open(p,'rt').read()
        r=natext.na_pct(None,per,txt)
    except Exception as e: r=('err',repr(e)[:200])
    json.dump(r,open(out,'w')); print(k,str(r)[:80],flush=True)
print(len(todo))
with ThreadPoolExecutor(5) as ex: list(ex.map(work,todo))
