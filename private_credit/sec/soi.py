# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
from lxml import etree
import re, collections
X='http://www.xbrl.org/2003/instance'; L='http://www.xbrl.org/2003/linkbase'; XL='http://www.w3.org/1999/xlink'
DI='http://xbrl.org/2006/xbrldi'
def parse(path):
    r=etree.parse(path, etree.XMLParser(huge_tree=True)).getroot()
    ctx={}
    for c in r.iter('{%s}context'%X):
        dims={}
        for m in c.iter('{%s}explicitMember'%DI,'{%s}typedMember'%DI):
            dims[m.get('dimension')]= m.text if m.text and m.text.strip() else ''.join(m.itertext())
        ins=c.find('.//{%s}instant'%X); st=c.find('.//{%s}startDate'%X); en=c.find('.//{%s}endDate'%X)
        ctx[c.get('id')]=(dims, ins.text if ins is not None else None, (st.text,en.text) if st is not None else None)
    # footnotes
    noteof=collections.defaultdict(set)
    for fl in r.iter('{%s}footnoteLink'%L):
        locs={l.get('{%s}label'%XL): l.get('{%s}href'%XL).split('#')[-1] for l in fl.iter('{%s}loc'%L)}
        notes={n.get('{%s}label'%XL): ' '.join(''.join(n.itertext()).split()) for n in fl.iter('{%s}footnote'%L)}
        for a in fl.iter('{%s}footnoteArc'%L):
            f=a.get('{%s}from'%XL); t=a.get('{%s}to'%XL)
            if f in locs and t in notes: noteof[locs[f]].add(notes[t])
    facts=[]
    for el in r:
        cid=el.get('contextRef')
        if not cid or el.text is None: continue
        dims,inst,dur=ctx[cid]
        q=etree.QName(el)
        facts.append(dict(name=q.localname,ns=q.namespace,dims=dims,inst=inst,dur=dur,val=el.text.strip(),id=el.get('id'),scale=el.get('scale'),notes=noteof.get(el.get('id'),set())))
    return facts
def positions(facts, asof):
    P=collections.defaultdict(lambda: dict(notes=set()))
    for f in facts:
        d={k.split(':')[-1]:v for k,v in f['dims'].items()}
        if 'InvestmentIdentifierAxis' not in d or f['inst']!=asof: continue
        # keep only position-level contexts (identifier, optionally issuer/type/affiliation axes); skip consolidation splits
        if set(d)!={'InvestmentIdentifierAxis'}: continue
        key=d['InvestmentIdentifierAxis']
        p=P[key]
        p['notes']|=f['notes']
        try: v=float(f['val'])
        except: continue
        p[f['name']]=v
    return {k:p for k,p in P.items() if 'InvestmentOwnedAtCost' in p and 'InvestmentOwnedAtFairValue' in p}

def positions2(facts, asof):
    """Generic: group facts by full context dims; pick the dimension 'families' that make up the position list."""
    import itertools
    C=collections.defaultdict(lambda: dict(notes=set()))
    ORDER=[]
    total=None
    for f in facts:
        if f['inst']!=asof: continue
        if not f['dims']:
            if f['name']=='InvestmentOwnedAtFairValue':
                try: total=max(total or 0,float(f['val']))
                except: pass
            continue
        d={k.split(':')[-1]:v for k,v in f['dims'].items()}
        if any(k in d for k in ('ConsolidationItemsAxis','StatementBusinessSegmentsAxis','FairValueByFairValueHierarchyLevelAxis','FinancialInstrumentAxis','FairValueByMeasurementBasisAxis','MeasurementInputTypeAxis','ValuationTechniqueAxis','RangeAxis')): continue
        key=tuple(sorted(d.items()))
        if key not in C: ORDER.append(key)
        p=C[key]; p['notes']|=f['notes']
        if f['name']=='InvestmentMaturityDate': p['maturity']=f['val']
        try: p[f['name']]=float(f['val'])
        except: pass
    # side facts (PIK rate, par, maturity) that some filers tag in a different context than cost/FV: index by identifier value
    def nk(v):
        v=' '.join(v.split()); m=re.search(r'\s(\d+)$',v); n=m.group(1) if m else ''
        if m: v=v[:m.start()]
        parts=sorted(re.sub(r'\s\d+$','',p.strip()) for p in v.split('|'))
        return ('|'.join(parts),n)
    side=collections.defaultdict(dict)
    for k,p in C.items():
        idv=dict(k).get('InvestmentIdentifierAxis')
        if idv:
            for f_ in ('InvestmentInterestRatePaidInKind','InvestmentOwnedBalancePrincipalAmount','maturity'):
                if f_ in p: side[nk(idv)].setdefault(f_,p[f_])
    C={k:p for k,p in C.items() if 'InvestmentOwnedAtCost' in p and 'InvestmentOwnedAtFairValue' in p
       and not re.search(r'(?i)^(total|subtotal)\b|\bsubtotal\b|^investments$',' '.join(' '.join(v for _,v in k).split()))}
    for k,p in C.items():
        idv=dict(k).get('InvestmentIdentifierAxis')
        if idv:
            for f_,v in side.get(nk(idv),{}).items(): p.setdefault(f_,v)
    # drop hierarchical parent nodes: a member string that is a strict prefix of another member in the same family
    norm=lambda k:' '.join(' '.join(v for _,v in k).split())
    byfam=collections.defaultdict(list)
    for k in C: byfam[tuple(a for a,_ in k)].append(k)
    for fk,keys in byfam.items():
        ss=sorted((norm(k),k) for k in keys)
        strs=[x for x,_ in ss]
        import bisect
        drop=set()
        for i,(s1,k1) in enumerate(ss):
            j=i+1; kids=[]
            while j<len(ss) and strs[j].startswith(s1):
                kids.append(ss[j][1]); j+=1
            if kids:
                kfv=sum(C[k]['InvestmentOwnedAtFairValue'] for k in kids); pfv=C[k1]['InvestmentOwnedAtFairValue']
                if pfv and abs(kfv-pfv)<=0.05*abs(pfv)+1: drop.add(k1)
                elif kfv>pfv*1.5 and pfv>0: drop.add(k1)
        for k in drop: C.pop(k,None)
    fam=collections.defaultdict(list)
    for k in C: fam[tuple(a for a,_ in k)].append(k)
    # document-order prefix: if a family overshoots the total (e.g. a JV's schedule is appended), keep the leading rows that add up to the total
    if total:
        pos={k:i for i,k in enumerate(ORDER)}
        for fk in list(fam):
            keys=fam[fk]; s_=sum(C[k]['InvestmentOwnedAtFairValue'] for k in keys)
            if s_>1.03*total:
                ks=sorted(keys,key=lambda k:pos.get(k,0)); cum=0
                for i,k in enumerate(ks):
                    cum+=C[k]['InvestmentOwnedAtFairValue']
                    if abs(cum-total)<=0.01*total:
                        fam[fk]=ks[:i+1]; break
    # trim: if a family overshoots the total, drop obvious aggregate rows (name has 'total', or big rows with no par) largest first
    if total:
        for fk,keys in fam.items():
            s_=sum(C[k]['InvestmentOwnedAtFairValue'] for k in keys)
            if s_>1.03*total:
                cand=sorted([k for k in keys if re.search(r'(?i)\btotal\b',norm(k)) or not C[k].get('InvestmentOwnedBalancePrincipalAmount')],
                            key=lambda k:(-(1 if re.search(r'(?i)\btotal\b',norm(k)) else 0),-C[k]['InvestmentOwnedAtFairValue']))
                for k in cand:
                    if s_<=1.03*total: break
                    v=C[k]['InvestmentOwnedAtFairValue']
                    if s_-v>=0.80*total: keys.remove(k); s_-=v
    fams=[f for f in fam if len(fam[f])>=3]
    best=None
    if total:
        for r in (1,2,3):
            for combo in itertools.combinations(fams,r):
                keys=[k for f in combo for k in fam[f]]
                s_=sum(C[k]['InvestmentOwnedAtFairValue'] for k in keys)
                if 0.80*total<=s_<=1.03*total and (best is None or len(keys)>best[0][0]):
                    best=((len(keys),),keys,combo)
    if best is None:
        # fallback: identifier-only family, else largest family
        f0=[f for f in fams if f==('InvestmentIdentifierAxis',)] or sorted(fams,key=lambda f:-len(fam[f]))[:1]
        keys=[k for f in f0 for k in fam[f]]; combo=tuple(f0); recon=False
    else:
        keys,combo=best[1],best[2]; recon=True
    out={}
    for k in keys:
        name=' | '.join(v for _,v in k)
        out[' '.join(name.split())]=C[k]
    s=sum(C[k]['InvestmentOwnedAtFairValue'] for k in keys)
    return out, dict(total_fv=total, pos_fv=s, families=[list(c) for c in combo], reconciled=recon)
