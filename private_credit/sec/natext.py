# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import sys
import gzip,re,html
MON='January|February|March|April|May|June|July|August|September|October|November|December'
def plain(path):
    s=gzip.open(path,'rt',errors='ignore').read()
    s=html.unescape(s); s=re.sub(r'<[^>]+>',' ',s); s=html.unescape(s)
    return ' '.join(s.split())
def sentences_na(txt):
    out=[]
    for m in re.finditer(r'non-?\s?accrual',txt,re.I):
        sn=txt[max(0,m.start()-250):m.end()+300]
        if '%' in sn: out.append(sn.strip())
    return out
def asof_str(period):
    import datetime
    d=datetime.date.fromisoformat(period)
    return f"{d.strftime('%B')} {d.day}, {d.year}"
def extract(path,period):
    txt=plain(path); a=asof_str(period)
    res=[]
    for sn in sentences_na(txt):
        if a not in sn and len(re.findall(rf'(?:{MON}) \d+, \d{{4}}',sn))>0: 
            # sentence refers to other dates only -> only keep the part about our date
            pass
        pc=re.findall(r'(\d+(?:\.\d+)?)\s?%',sn)
        res.append((a in sn, pc[:4], sn[:300]))
    return res
if __name__=="__main__" and sys.argv[1]!="pct":
    import sys
    for k in sys.argv[1:]:
        print('==',k)
        for r in extract(f'inst_gz/{k}.xml.gz',k.split('_')[1])[:6]: print('  ',r)

NUM=r'(\d{1,2}(?:\.\d+)?)\s?%'
def na_pct(path,period,txt=None):
    txt=txt or plain(path); a=asof_str(period)
    best=None
    for m in re.finditer(re.escape(a),txt):
        w=txt[m.start():m.start()+520]
        # cut at next 'As of' for a different date
        nx=re.search(r'As of (?:%s) \d+, \d{4}'%MON,w[10:])
        if nx: w=w[:10+nx.start()]
        if not re.search(r'non-?\s?accrual',w,re.I): continue
        seg=w[re.search(r'non-?\s?accrual',w,re.I).start():]
        dual=re.match(r'[A-Za-z]+ \d+, \d{4},? and (?:%s) \d+, \d{4}'%MON,w)
        if dual:
            seg=re.sub(NUM+r'\s*and\s*'+NUM,lambda m:m.group(1)+'%',seg)
        cost=fv=None
        # "X% and Y% ... cost and fair value"
        m2=re.search(NUM+r'\s*and\s*'+NUM+r'[^%]{0,140}?(?:amortized\s)?cost[^%]{0,20}?(?:and|,)\s*(?:at\s)?fair value',seg,re.I)
        m3=re.search(r'fair value and (?:amortized\s)?cost[^%]{0,160}?'+NUM+r'\s*and\s*'+NUM,w,re.I)
        m4=re.search(r'cost basis of non-?\s?accrual (?:loans|investments|debt investments) was \$\s?([\d,\.]+)( million| billion)?[^$]{0,80}?fair value of non-?\s?accrual (?:loans|investments|debt investments) was \$\s?([\d,\.]+)( million| billion)?',w,re.I)
        m7=re.search(r'non-?\s?accrual status,? with (?:an aggregate |a total |a combined |a |an )?(?:amortized )?cost(?: basis)? of (?:approximately )?\$\s?([\d,\.]+)( million| billion)?,? and (?:a |an aggregate )?fair value of (?:approximately )?\$\s?([\d,\.]+)( million| billion)?',w,re.I)
        m4=m4 or m7
        m5=re.search(NUM+r'\s*and\s*'+NUM+r'[^%]{0,120}?at fair value and (?:amortized\s)?cost,? respectively',w,re.I)
        if not re.search(r'Credit Fund|Joint Venture|\bJV\b|SLF|Senior Loan Fund',w[:300]) and not re.search(r'(?i)\bno (?:loans?|investments?|loan investments|debt investments)[^.%]{0,60}?\bPIK\b',w[:300]) and re.search(r'\bno (?:loans?|investments?|loan investments|debt investments)[^.%]{0,60}?(?:were |was |placed |)on non-?\s?accrual',w[:300],re.I) or re.search(r'there were no (?:loans?|investments?)[^.%]{0,40}non-?\s?accrual',w[:300],re.I):
            return (0.0,0.0,w[:200])
        m6=re.search(r'(?:amortized\s)?cost and fair value[^%]{0,80}?'+NUM+r'\s*and\s*'+NUM,w,re.I)
        if m6 and not dual: return (float(m6.group(1)),float(m6.group(2)),w[:200])
        if dual: m2=m3=m5=None
        if m5: fv,cost=float(m5.group(1)),float(m5.group(2))
        elif m3: fv,cost=float(m3.group(1)),float(m3.group(2))
        elif m2: cost,fv=float(m2.group(1)),float(m2.group(2))
        elif m4:
            best=('$',m4.group(1),m4.group(2),m4.group(3),m4.group(4),w[:200]); continue
        else:
            mc=re.search(NUM+r'[^%]{0,90}?(?:amortized\s|at\s)?cost',seg,re.I)
            mf=re.search(NUM+r'[^%]{0,90}?fair value',seg[mc.end():] if mc else seg,re.I)
            if mc: cost=float(mc.group(1))
            if mf: fv=float(mf.group(1))
        if (cost is not None or fv is not None) and not re.search(r'Credit Fund|Joint Venture|\bJV\b|SLF|Senior Loan Fund',w[:300]):
            if best is None or best[0]=='$' or (cost is not None and best[0] is None): best=(cost,fv,w[:260])
    return best
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='pct':
    for k in sys.argv[2:]: print(k, na_pct(f'inst_gz/{k}.xml.gz',k.split('_')[1]))
