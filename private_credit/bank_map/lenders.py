# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.BANK_DIR)
import re,json
CANON=[(r'TRUIST',"Truist"),(r'ING CAPITAL',"ING"),(r'MUFG|MITSUBISHI UFJ',"MUFG"),(r'SUMITOMO MITSUI TRUST',"Sumitomo Mitsui Trust (unlisted parent: SuMi Trust)"),(r'SUMITOMO MITSUI BANKING',"SMFG (SMBC)"),
(r'WELLS FARGO',"Wells Fargo"),(r'ROYAL BANK OF CANADA|CITY NATIONAL',"RBC"),(r'J\.?P\.? ?MORGAN',"JPMorgan"),(r'SANTANDER',"Santander"),(r'CANADIAN IMPERIAL|CIBC',"CIBC"),(r'GOLDMAN SACHS',"Goldman Sachs"),
(r'BANK OF AMERICA',"Bank of America"),(r'DEUTSCHE BANK',"Deutsche Bank"),(r'NATIXIS',"Natixis (BPCE)"),(r'INDUSTRIAL AND COMMERCIAL BANK OF CHINA',"ICBC"),(r'VALLEY NATIONAL',"Valley National"),
(r'STIFEL',"Stifel"),(r'MORGAN STANLEY',"Morgan Stanley"),(r'MIZUHO',"Mizuho"),(r'U\.?S\.? BANK',"U.S. Bancorp"),(r'CREDIT AGRICOLE',"Credit Agricole"),(r'TEXAS CAPITAL',"Texas Capital"),(r'REGIONS',"Regions"),
(r'PINNACLE|SYNOVUS',"Pinnacle Financial (Synovus)"),(r'HSBC',"HSBC"),(r'BARCLAYS',"Barclays"),(r'BNP',"BNP Paribas"),(r'CIT FINANCE|FIRST-CITIZENS|FIRST CITIZENS',"First Citizens"),(r'BANKUNITED',"BankUnited"),
(r'APPLE BANK',"Apple Bank (unlisted)"),(r'CITIBANK',"Citigroup"),(r'CITIZENS BANK',"Citizens Financial"),(r'FIFTH THIRD|COMERICA',"Fifth Third (incl. Comerica)"),(r'KEYBANK',"KeyCorp"),(r'BANK OF MONTREAL|\bBMO\b',"BMO"),
(r'BANK OZK',"Bank OZK"),(r'FROST',"Cullen/Frost"),(r'AMEGY|ZIONS',"Zions"),(r'HANCOCK WHITNEY',"Hancock Whitney"),(r'TRUSTMARK',"Trustmark"),(r'BOKF|BANK OF TEXAS',"BOK Financial"),(r'WOODFOREST',"Woodforest (unlisted)"),
(r'FIRST FINANCIAL BANK',"First Financial Bankshares"),(r'RAYMOND JAMES',"Raymond James"),(r'WESTERN ALLIANCE',"Western Alliance"),(r'CAPITAL ONE',"Capital One"),(r'STANDARD CHARTERED',"Standard Chartered"),
(r'MITSUBISHI HC',"Mitsubishi HC Capital"),(r'DIME COMMERCIAL',"Dime Community"),(r'WILMINGTON SAVINGS',"WSFS"),(r'KEYBANK',"KeyCorp")]
def canon(n):
    u=n.upper()
    for p,c in CANON:
        if re.search(p,u): return c
    return None
J=json.load(open('exhibits2.json'))
J['CSWC']=dict(date='2026-09-02',url='https://www.sec.gov/Archives/edgar/data/17313/000001731326000136/a4arcreditagreementcswc_in.htm',lenders=['ING CAPITAL LLC','APPLE BANK','HANCOCK WHITNEY BANK','RAYMOND JAMES BANK','TEXAS CAPITAL BANK','ZIONS BANCORPORATION, N.A., dba AMEGY BANK','MITSUBISHI HC CAPITAL AMERICA, INC.','ROYAL BANK OF CANADA','DIME COMMERCIAL BANK','WILMINGTON SAVINGS FUND SOCIETY, FSB'])
J['FSK']=dict(date='2024-08-06',url='https://www.sec.gov/Archives/edgar/data/1422183/000162828024035234/fskkr-amendmentno4tocredit.htm',lenders=['JPMORGAN CHASE BANK, N.A.','ING CAPITAL LLC','SUMITOMO MITSUI BANKING CORPORATION','BANK OF MONTREAL','TRUIST BANK'],partial=True)
# facility mapping and agent first
FAC={'OBDC':('Revolving Credit Facility','Truist'),'OTF':('Revolving Credit Facility','Truist'),'GSBD':('Revolving Credit Facility','Truist'),'TSLX':('Revolving Credit Facility','Truist'),
'MSDL':('Truist Credit Facility','Truist'),'OCSL':('Syndicated Facility','ING'),'MFIC':('Senior Secured Facility','JPMorgan'),'MAIN':('Corporate Credit Facility','Truist'),'PFLT':('Truist Credit Facility (Funding I)','Truist'),
'CSWC':('Corporate Credit Facility','ING'),'FSK':('Senior Secured Revolving Credit Facility','JPMorgan'),'BBDC':('February 2019 Credit Facility','ING')}
SYN={}
for t,(fac,agent) in FAC.items():
    h=J.get(t)
    if not h: continue
    L=[]
    for n in h['lenders']:
        c=canon(n)
        if c and c not in L: L.append(c)
    if agent in L: L.remove(agent)
    L=[agent]+L
    SYN[(t,fac)]=dict(lenders=L,url=h['url'],date=h['date'],partial=h.get('partial',False) or len(L)<6)
    print(t,fac,len(L),SYN[(t,fac)]['partial'],L)
json.dump({f'{k[0]}|{k[1]}':v for k,v in SYN.items()},open('syndicates.json','w'),indent=0)
