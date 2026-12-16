# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.BANK_DIR)
import json,re,sys,os
sys.path.insert(0,_os.path.join(config.ROOT,'sec'))
from batch import get,C
from sig import text,LEND
T={'OBDC':'Truist','OTF':'Truist','GSBD':'Truist','TSLX':'Truist','MSDL':'Truist','OCSL':'ING','MFIC':'JPMorgan','MAIN':'Truist','PNNT':'Truist','PFLT':'Truist','GLAD':'KeyBank','CGBD':'JPMorgan','BBDC':'ING'}
out=json.load(open('exhibits2.json')) if os.path.exists('exhibits2.json') else {}
for t,agent in T.items():
    if t in out: continue
    s=json.load(open(_os.path.join(config.SEC_DIR,'raw',f'sub_{t}.json')))['filings']['recent']
    fl=[(s['form'][i],s['filingDate'][i],s['accessionNumber'][i]) for i in range(len(s['form'])) if s['form'][i] in('8-K','10-Q','10-K') and s['filingDate'][i]>='2023-06-01']
    hit=None; checked=0
    for form,fd,acc in fl:
        try: idx=get(f"https://www.sec.gov/Archives/edgar/data/{C[t]}/{acc.replace('-','')}/{acc}-index.htm").decode('utf-8','ignore')
        except: continue
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>',idx,re.S):
            if not re.search(r'>\s*EX-10',row): continue
            m=re.search(r'href="([^"]+\.htm)"',row)
            if not m: continue
            u='https://www.sec.gov'+m.group(1); checked+=1
            try: x=text(u)
            except: continue
            head=x[:6000]
            if re.search(agent,head,re.I) and re.search(r'(?i)credit agreement|revolving credit',head) and not re.search(r'(?i)advisory agreement|administration agreement',head[:800]):
                names=[]
                for mm in LEND.finditer(x):
                    n=mm.group(1).strip(' ,')
                    if len(n)>=4 and not re.search(r'(?i)^(the|each|such|any|a|an)\b|borrower|company|guarantor',n) and n.upper() not in [z.upper() for z in names]: names.append(n)
                hit=dict(date=fd,form=form,url=u,lenders=names,title=' '.join(head[:300].split()))
                break
            if checked>40: break
        if hit or checked>40: break
    out[t]=hit; json.dump(out,open('exhibits2.json','w'),indent=0)
    print(t,checked,(hit or {}).get('date'),len((hit or {}).get('lenders',[])),(hit or {}).get('lenders',[])[:30],flush=True)
