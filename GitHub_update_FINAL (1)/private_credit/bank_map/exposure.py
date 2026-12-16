# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.BANK_DIR)
import json,csv,collections,re
exec(open(_os.path.join(_H,'facilities.py')).read())
def num(x):
    try: return float(x)
    except: return None
ALIAS={'JPMorgan':'JPMorgan','Wells Fargo':'Wells Fargo','Bank of America':'Bank of America','BofA':'Bank of America','Citibank':'Citigroup','Citi':'Citigroup','Goldman Sachs':'Goldman Sachs','Morgan Stanley':'Morgan Stanley',
'U.S. Bank':'U.S. Bancorp','Truist':'Truist','Fifth Third':'Fifth Third (incl. Comerica)','KeyBank':'KeyCorp','Regions':'Regions','M&T':'M&T','Capital One':'Capital One','State Street':'State Street','BNY':'BNY','BNY Mellon':'BNY',
'Raymond James':'Raymond James','Stifel':'Stifel','Western Alliance':'Western Alliance','Webster':'Webster','Atlantic Union':'Atlantic Union','First National Bank of Pennsylvania':'F.N.B. Corp (First National Bank of PA)','Northwest':'Northwest Bancshares',
'RBC':'RBC','City National':'RBC','CIBC':'CIBC','BNP Paribas':'BNP Paribas','BNP':'BNP Paribas','Societe Generale':'Societe Generale','Société Générale':'Societe Generale','SMBC':'SMFG (SMBC)','MUFG':'MUFG','Mizuho':'Mizuho','Barclays':'Barclays','HSBC':'HSBC',
'Deutsche Bank':'Deutsche Bank','Standard Chartered':'Standard Chartered','Santander':'Santander','ICBC':'ICBC','Bank of Communications':'Bank of Communications','Chang Hwa':'Chang Hwa Bank','Taiwan Cooperative':'Taiwan Cooperative','Taiwan Business Bank':'Taiwan Business Bank',
'First Commercial':'First Financial Holding (First Commercial)','Mega International':'Mega Financial','Land Bank of Taiwan':'Land Bank of Taiwan (unlisted)','Apple Bank':'Apple Bank (unlisted)','ING':'ING','Natixis':'Natixis (BPCE)','UBS':'UBS','Zions':'Zions','Live Oak':'Live Oak','Valley National':'Valley National',
'Banc of California':'Banc of California','BankUnited':'BankUnited','EverBank':'EverBank (unlisted)'}
# --- pilot syndicates (full lender lists) ---
ARCC_REV=['JPMorgan']+['Bank of America','RBC','Truist','SMBC','Wells Fargo']+['MUFG','Mizuho','CIBC','Barclays','Regions','ICBC','Morgan Stanley','HSBC','Goldman Sachs','BNY','U.S. Bank','State Street','Deutsche Bank','Citibank','Atlantic Union','Chang Hwa','Land Bank of Taiwan','Northwest','Stifel','Apple Bank','Fifth Third','Taiwan Cooperative','Taiwan Business Bank','Bank of Communications','First Commercial','Santander','Mega International']
BXSL_REV=['Citibank','SMBC','MUFG','State Street','U.S. Bank','Wells Fargo','Barclays','Fifth Third','Goldman Sachs','JPMorgan','M&T','RBC','Truist','Societe Generale','Bank of America','CIBC','Raymond James','BNY Mellon','Stifel']
GBDC_REV=['JPMorgan','MUFG','SMBC','Truist','Wells Fargo','BNP Paribas','Goldman Sachs','Morgan Stanley','RBC','Societe Generale','Capital One','Regions','U.S. Bank','CIBC','Fifth Third','First National Bank of Pennsylvania','Apple Bank','Santander']
PILOT=[('ARCC','Revolving Credit Facility',5493,2028,ARCC_REV,6),('ARCC','SMBC Funding Facility',1100,563,['SMBC'],1),('ARCC','Revolving Funding Facility',2250,1234,['Wells Fargo','Bank of America','CIBC'],1),
('ARCC','BNP Funding Facility',1265,717,['BNP Paribas','Standard Chartered','Webster'],1),('BXSL','Revolving Credit Facility',2425,1447.5,BXSL_REV,1),('BXSL','Breckenridge Funding Facility',1175,652.6,['BNP Paribas','CIBC'],1),
('BXSL','Big Sky Funding Facility',650,585.9,['Bank of America'],1),('BXSL','Jackson Hole Funding Facility',500,22.4,['JPMorgan'],1),('BXSL','BXSL 2025-1 Funding Facility',400,34.8,['BNP Paribas'],1),
('GBDC','Revolving Credit Facility',1997.5,645.6,GBDC_REV,5),('MAIN','Corporate Credit Facility',1145,432,['Truist','Unidentified syndicate members'],1),('MAIN','SPV Credit Facility',600,86,['Truist','Unidentified syndicate members'],1),('PSEC','Revolving Credit Facility',2121.5,562.3,['KeyBank','Unidentified syndicate members'],1)]
# model latest quarter
R=json.load(open(_os.path.join(config.WORK_DIR,'bt_rows.json')))
L={o['ticker']:o for o in R if o['cq']=='2026-09-30'}
rows=[]  # bank allocations
LEAD_SHARE=float(__import__('os').environ.get('LEAD_SHARE','0.15'))
def alloc(bdc,fac,commit,drawn,lenders,n_agents,method):
    if commit is None: return []
    if lenders[-1]=='__PARTIAL__':
        L=lenders[:-1]; sh=[LEAD_SHARE]+[0.06]*(len(L)-1); rest=1-sum(sh)
        return [(bdc,fac,ALIAS.get(l,l),commit*w,(drawn or 0)*w,True) for l,w in zip(L,sh)]+[(bdc,fac,'Unidentified syndicate members',commit*rest,(drawn or 0)*rest,True)]
    if lenders[-1]=='Unidentified syndicate members':
        return [(bdc,fac,ALIAS.get(lenders[0],lenders[0]),commit*LEAD_SHARE,(drawn or 0)*LEAD_SHARE,True),(bdc,fac,'Unidentified syndicate members',commit*(1-LEAD_SHARE),(drawn or 0)*(1-LEAD_SHARE),True)]
    w=[1.5 if (method=='tiered' and i<n_agents) else 1.0 for i in range(len(lenders))]
    s=sum(w); return [(bdc,fac,ALIAS.get(l,l),commit*wi/s,(drawn or 0)*wi/s,len(lenders)>1) for l,wi in zip(lenders,w)]
facrows=[]
for b,f,c,dr,lend,na in PILOT: facrows.append((b,f,lend,na,c,dr,'Syndicated, lead share assumed (rule 23)' if lend[-1]=='Unidentified syndicate members' else ('Full list' if len(lend)>1 else 'Sole lender'),'Pilot (checked vs filings)'))
for b,f,ag,c,dr,disc,oth,src,conf in F:
    lead=re.sub(r'\s*\(verify\)','',ag)
    if c is None and dr: c=dr; conf=conf+' | commitment set = drawn (lower bound)'
    if lead.startswith('Verify') or lead.startswith('Unassigned'): lend=['Unassigned (agent not identified)']
    else: lend=[lead]
    syn= c is not None and c>=300 and not re.search(r'(?i)SPV|funding|asset facility|Natixis|BNP|UBS|Live Oak|Valley|Callowhill',f)
    if syn and not lend[0].startswith('Unassigned'):
        facrows.append((b,f,lend+['Unidentified syndicate members'],1,c,dr,'Syndicated, lead share assumed (rule 23)',conf))
    else:
        facrows.append((b,f,lend,1,c,dr,'Lead only (rule 7)',conf))
SYN=json.load(open('syndicates.json'))
fr2=[]
for b,f,lend,na,c,dr,kind,conf in facrows:
    k=f'{b}|{f}'
    if k in SYN:
        LL=SYN[k]['lenders']
        if SYN[k]['partial']: lend=LL+['__PARTIAL__']; kind=f"Partial lender list ({len(LL)} named, signature pages {SYN[k]['date']})"
        else: lend=LL; kind=f"Full lender list ({len(LL)} banks, signature pages {SYN[k]['date']})"
        na=1
    fr2.append((b,f,lend,na,c,dr,kind,conf))
facrows=fr2
out={}
ALLOC=[]
for method in ('equal','tiered'):
    E=collections.defaultdict(lambda: collections.defaultdict(float))
    for b,f,lend,na,c,dr,kind,conf in facrows:
        for bdc,fac,bank,cm,drn,synd in alloc(b,f,c,dr,lend,na,method):
            ALLOC.append((method,bdc,fac,bank,cm,drn))
            o=L.get(bdc,{})
            e=E[bank]; e['commit']+=cm; e['drawn']+=drn; e['n_bdcs_set']=0
            e.setdefault('bdcs_list',0)
            g=o.get('GAP_A_calm_10%'); s=o.get('stress_score')
            if g is not None: e['gap_w']+=cm*g; e['gap_den']+=cm
            if s is not None: e['stress_w']+=cm*s; e['stress_den']+=cm
            if o.get('quad')=='High stress / market calm': e['complacent']+=cm
            if s is not None and s>0.5: e['high_stress']+=cm
            E[bank].setdefault('_b',set()) if False else None
    out[method]=E
# bdc lists per bank
bl=collections.defaultdict(set)
for b,f,lend,na,c,dr,kind,conf in facrows:
    if c is None: continue
    for l in lend:
        if l!='__PARTIAL__': bl[ALIAS.get(l,l)].add(b)
# bank metrics
bm={}; 
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_monthly.csv'))):
    if num(r['p_tbv']) and num(r['mkt_cap_usd']): bm[r['bank']]=(r['date'],num(r['p_tbv']),num(r['mkt_cap_usd']))
bq={}
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_quarterly.csv'))):
    if num(r['cet1']): bq[r['bank']]=(r['date'],num(r['cet1']))
cds={}
_cd=list(csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_cds.csv'))))
_cnt=collections.Counter((r['date'],r['cds_5y_bp']) for r in _cd)
for r in _cd:
    if _cnt[(r['date'],r['cds_5y_bp'])]<3: cds[r['bank']]=(r['date'],num(r['cds_5y_bp']))
table=[]
for bank in sorted(out['equal'],key=lambda b:-out['equal'][b]['commit']):
    e=out['equal'][bank]; t=out['tiered'][bank]
    m=bm.get(bank); te=m[2]/m[1] if m else None
    table.append(dict(bank=bank,n_bdcs=len(bl[bank]),bdcs=', '.join(sorted(bl[bank])),commit_eq=e['commit'],commit_tier=t['commit'],drawn_eq=e['drawn'],
        gap_wavg=e['gap_w']/e['gap_den'] if e['gap_den'] else None,stress_wavg=e['stress_w']/e['stress_den'] if e['stress_den'] else None,
        high_stress=e['high_stress'],complacent=e['complacent'],tang_eq=te,expo_pct_te=e['commit']/te if te else None,p_tbv=m[1] if m else None,
        cet1=bq.get(bank,(None,None))[1],cds=cds.get(bank,(None,None))[1]))
json.dump(dict(table=table,alloc=ALLOC,facrows=[list(f) for f in facrows]),open('exposure.json','w'),default=str)
tot=sum(t['commit_eq'] for t in table)
print('banks',len(table),'total commit',round(tot))
for t in table[:25]:
    print(f"{t['bank'][:30]:30} n={t['n_bdcs']:2} commit {t['commit_eq']:7.0f} tier {t['commit_tier']:7.0f} gap {t['gap_wavg'] if t['gap_wavg'] is not None else float('nan'):6.3f} stress {t['stress_wavg'] if t['stress_wavg'] is not None else float('nan'):6.2f} hs {t['high_stress']:6.0f} compl {t['complacent']:5.0f} %TE {100*t['expo_pct_te'] if t['expo_pct_te'] else float('nan'):6.2f} PTBV {t['p_tbv'] or 0:4.2f} CET1 {t['cet1'] or 0:4.1f} CDS {t['cds'] or 0:5.0f}")
