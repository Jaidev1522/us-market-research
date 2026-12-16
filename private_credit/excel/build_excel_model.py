# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
import json,csv,re,collections,datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import ColorScaleRule,FormulaRule
DEAD={'BKCC','FCRD','LRFC','MRCC','OBDE'}
R=json.load(open(_os.path.join(config.WORK_DIR,'model_rows.json')))
last={}
for o in R:
    if o['ticker'] in DEAD: continue
    if o['ticker'] not in last or o['period']>last[o['ticker']]['period']: last[o['ticker']]=o
px={}
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'mkt_monthly.csv'))):
    if r['px'] and not r['px'].startswith('#') and (r['ticker'] not in px or r['date']>px[r['ticker']][0]): px[r['ticker']]=(r['date'],float(r['px']))
E=json.load(open(_os.path.join(config.BANK_DIR,'exposure.json')))
src=open(_os.path.join(_H,'bloomberg_pull_banks.py')).read()
BK=dict(eval(re.search(r'banks=(\[.*?\])\nctrl',src,re.S).group(1))); BK['BNY']='BNY US Equity'
BK.update({'BMO':'BMO US Equity','BOK Financial':'BOKF US Equity','Banc of California':'BANC US Equity','Bank OZK':'OZK US Equity','BankUnited':'BKU US Equity','Citizens Financial':'CFG US Equity','Credit Agricole':'ACA FP Equity','Cullen/Frost':'CFR US Equity','Dime Community':'DCOM US Equity','First Citizens':'FCNCA US Equity','First Financial Bankshares':'FFIN US Equity','Hancock Whitney':'HWC US Equity','ING':'INGA NA Equity','Live Oak':'LOB US Equity','Mitsubishi HC Capital':'8593 JT Equity','Texas Capital':'TCBI US Equity','Trustmark':'TRMK US Equity','UBS':'UBSG SW Equity','Valley National':'VLY US Equity','WSFS':'WSFS US Equity','Zions':'ZION US Equity'})
bm={};bq={};bc={}
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_monthly.csv'))):
    if r['mkt_cap_usd'] and not r['mkt_cap_usd'].startswith('#') and (r['bank'] not in bm or r['date']>bm[r['bank']]['date']): bm[r['bank']]=r
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_quarterly.csv'))):
    if r['cet1'] and not r['cet1'].startswith('#') and (r['bank'] not in bq or r['date']>bq[r['bank']]['date']): bq[r['bank']]=r
for r in csv.DictReader(open(_os.path.join(config.BBG_DIR,'banks_cds.csv'))):
    if r['cds_5y_bp'] and not r['cds_5y_bp'].startswith('#') and (r['bank'] not in bc or r['date']>bc[r['bank']]['date']): bc[r['bank']]=r
F='Arial'
def fl(x):
    try: return float(x)
    except: return None
BLUE=Font(name=F,color='0000FF'); BLK=Font(name=F); GRN=Font(name=F,color='008000'); HB=Font(name=F,bold=True,color='FFFFFF')
HF=PatternFill('solid',fgColor='1F3864'); YEL=PatternFill('solid',fgColor='FFFF00'); GREY=PatternFill('solid',fgColor='F2F2F2')
def hdr(ws,row,heads,widths=None):
    for j,h in enumerate(heads,1):
        c=ws.cell(row,j,h); c.font=HB; c.fill=HF; c.alignment=Alignment(wrap_text=True,vertical='top')
    ws.row_dimensions[row].height=45
    for j,w in enumerate(widths or [],1): ws.column_dimensions[L(j)].width=w
wb=Workbook()
# ---------- README
rd=wb.active; rd.title='README'
lines=[("Private Credit Stress Monitor - refreshable model",'t'),
("Jaidev Singh Parhar. Data as of Q3 2026 filings; static prices as of 30 Nov 2026.",''),
("",''),("HOW TO REFRESH",'h'),
("1. Open this file on a Bloomberg terminal with the Bloomberg Excel add-in loaded.",''),
("2. Bloomberg tab > Refresh Workbook. Prices, market caps, P/TBV and CET1 update live (BDP formulas).",''),
("3. Scorecard re-ranks itself: P/NAV, market-implied markdown, gap, rank and quadrant all follow the live price.",''),
("4. Off the terminal, every live cell falls back to its static value (IFERROR), so the file still works.",''),
("5. Each quarter, after new 10-Q/10-Ks: rerun the Python pipeline (EDGAR -> panel -> model) and paste the new values into the blue columns of 'Stress inputs' and 'Scorecard'.",''),
("",''),("CONTROLS",'h'),
("Change the haircut and thresholds on the Controls tab (yellow cells). Everything downstream recalculates.",''),
("",''),("COLOUR CODE",'h'),
("Blue text = hard-coded input (from SEC filings or Bloomberg history). Black = formula. Green = pulled from another tab. Yellow fill = assumption you can change.",''),
("",''),("TABS",'h'),
("Controls - haircut, stress threshold, calm-window note.",''),
("Scorecard - live gap ranking for the 38 active BDCs (Part 1).",''),
("Stress inputs - the four stress measures per BDC; z-scores and the stress score are formulas.",''),
("Bank exposure - bank totals from the facility allocation, weighted by live BDC gaps (Part 2).",''),
("Allocations - every facility-to-bank allocation (equal and tiered split).",''),
("Back-test - 2022-26 results (static; from the Python back-test).",''),
("",''),("DEFINITIONS",'h'),
("Stress score = average of the cross-sectional z-scores of non-accruals, PIK, amendments and loans marked <90 (at least 2 of 4).",''),
("Supported markdown (SM) = haircut x stressed bucket fair value / net assets.",''),
("Market-implied markdown (MIM) = 1 - (P/NAV now / calm-period average P/NAV, Jan 2023-Jun 2025).",''),
("Gap = MIM - SM. Rank 1 = market most pessimistic relative to what the loan book supports.",''),
("",''),("NOTES",'h'),
("The live P/NAV uses today's price over the last reported NAV, so it differs from the back-test, which used the first month-end price after each filing.",''),
("Live market caps: Bloomberg returns CUR_MKT_CAP in full units of the trading currency; the model divides by 1,000,000 and converts with the live <CCY>USD Curncy rate (columns T-U). Any Bloomberg N/A reply falls back to the static value.",''),
("Bloomberg data is licensed: share results, not raw pulls.",'')]
for i,(t,k) in enumerate(lines,1):
    c=rd.cell(i,1,t); c.font=Font(name=F,bold=k in('t','h'),size=14 if k=='t' else 10)
rd.column_dimensions['A'].width=130
# ---------- Controls
ct=wb.create_sheet('Controls')
hdr(ct,1,['Control','Value','Note'],[34,12,80])
ctl=[('Haircut on stressed loans (h)',0.10,'Headline 10%. Try 5% (mild) or 30% (severe).','0.0%'),
     ('High-stress threshold (stress score)',0.5,'Used for "commitments to high-stress BDCs" on Bank exposure.','0.00'),
     ('Min. stress components',2,'Stress score needs at least this many of the 4 inputs.','0')]
for i,(a,v,n,fmt) in enumerate(ctl,2):
    ct.cell(i,1,a).font=BLK; c=ct.cell(i,2,v); c.font=BLUE; c.fill=YEL; c.number_format=fmt; ct.cell(i,3,n).font=BLK
H="Controls!$B$2"; THR="Controls!$B$3"; MINC="Controls!$B$4"
# ---------- Stress inputs
si=wb.create_sheet('Stress inputs')
tick=sorted(last)
n=len(tick); r0=2; r1=r0+n-1
heads=['Ticker','Period end','Non-accrual % (cost)','PIK %','Amendment proxy % (cap 15%)','Marked <90 %','z NA','z PIK','z Amend','z <90','Components','Stress score']
hdr(si,1,heads,[9,12,12,10,12,11,9,9,9,9,11,11])
for i,t in enumerate(tick):
    r=r0+i; o=last[t]
    si.cell(r,1,t).font=BLK
    c=si.cell(r,2,dt.date.fromisoformat(o['period'])); c.font=BLUE; c.number_format='yyyy-mm-dd'
    for j,k in enumerate(['NA','PIK','AMEND','LOW']):
        c=si.cell(r,3+j,o.get(k)); c.font=BLUE; c.number_format='0.0%'
    for j in range(4):
        x=f'{L(3+j)}{r}'; col=f'${L(3+j)}${r0}:${L(3+j)}${r1}'
        c=si.cell(r,7+j,f'=IF(ISNUMBER({x}),({x}-AVERAGE({col}))/STDEVP({col}),"")'); c.number_format='0.00'; c.font=BLK
    si.cell(r,11,f'=COUNT(G{r}:J{r})').font=BLK
    c=si.cell(r,12,f'=IF(K{r}>={MINC},AVERAGE(G{r}:J{r}),"")'); c.number_format='0.00'; c.font=BLK
r=r1+2
si.cell(r,1,'Source: SEC EDGAR XBRL schedules of investments and filing text (10-Q/10-K for the period shown); Python pipeline, Dec 2026. z-scores are across the BDCs in this tab, as in the model.').font=Font(name=F,italic=True,size=9)
si.freeze_panes='B2'
# ---------- Scorecard
sc=wb.create_sheet('Scorecard',1)
heads=['Ticker','Bloomberg ID','Static price (30 Nov 2026)','Price (live)','NAV / share','NAV date','P/NAV','Calm baseline P/NAV','Market-implied markdown','Stressed bucket ($M FV)','Net assets ($M)','Supported markdown','GAP','Rank (1 = largest gap)','Stress score','Quadrant','Internally managed']
hdr(sc,1,heads,[9,16,12,11,10,12,9,11,12,12,12,12,10,10,10,30,10])
R0=2; R1=R0+n-1
for i,t in enumerate(tick):
    r=R0+i; o=last[t]
    sc.cell(r,1,t).font=BLK
    sc.cell(r,2,f'{t} US Equity').font=BLUE
    c=sc.cell(r,3,px[t][1]); c.font=BLUE; c.number_format='$0.00'
    c=sc.cell(r,4,f'=IFERROR(IF(ISNUMBER(BDP(B{r},"PX_LAST")),BDP(B{r},"PX_LAST"),C{r}),C{r})'); c.number_format='$0.00'; c.font=BLK
    c=sc.cell(r,5,o.get('nav_ps')); c.font=BLUE; c.number_format='$0.00'
    c=sc.cell(r,6,dt.date.fromisoformat(o['period'])); c.font=BLUE; c.number_format='yyyy-mm-dd'
    c=sc.cell(r,7,f'=IF(AND(ISNUMBER(D{r}),E{r}>0),D{r}/E{r},"")'); c.number_format='0.00x'
    c=sc.cell(r,8,o.get('base_calm')); c.font=BLUE; c.number_format='0.00x'
    if o.get('base_note','').startswith('first'): c.comment=Comment('Listed after the calm window: average of first 3 months of trading (rule 27).','JP')
    c=sc.cell(r,9,f'=IF(AND(ISNUMBER(G{r}),ISNUMBER(H{r})),1-G{r}/H{r},"")'); c.number_format='0.0%'
    c=sc.cell(r,10,o.get('stressed_fv')); c.font=BLUE; c.number_format='#,##0;(#,##0);-'
    c=sc.cell(r,11,o.get('net_assets')); c.font=BLUE; c.number_format='#,##0'
    c=sc.cell(r,12,f'=IF(AND(ISNUMBER(J{r}),K{r}>0),{H}*J{r}/K{r},"")'); c.number_format='0.0%'
    c=sc.cell(r,13,f'=IF(AND(ISNUMBER(I{r}),ISNUMBER(L{r})),I{r}-L{r},"")'); c.number_format='0.0%'; c.font=Font(name=F,bold=True)
    c=sc.cell(r,14,f'=IF(ISNUMBER(M{r}),RANK(M{r},$M${R0}:$M${R1},0),"")'); c.number_format='0'
    c=sc.cell(r,15,f"=IFERROR(INDEX('Stress inputs'!$L${r0}:$L${r1},MATCH(A{r},'Stress inputs'!$A${r0}:$A${r1},0)),\"\")"); c.font=GRN; c.number_format='0.00'
    c=sc.cell(r,16,f'=IF(AND(ISNUMBER(O{r}),ISNUMBER(I{r})),IF(O{r}>MEDIAN($O${R0}:$O${R1}),"High stress","Low stress")&" / "&IF(I{r}>MEDIAN($I${R0}:$I${R1}),"market worried","market calm"),"")')
    sc.cell(r,17,'Yes' if t in('MAIN','CSWC','PFX') else 'No').font=BLUE
for row in sc.iter_rows(min_row=R0,max_row=R1):
    for c in row:
        if c.font.color is None or c.font.color.rgb in (None,'FF000000'):
            if not c.font.bold: c.font=Font(name=F,color=c.font.color.rgb if c.font.color else None) if False else (c.font if c.font.name==F and c.font.color else Font(name=F,bold=c.font.bold))
sc.conditional_formatting.add(f'M{R0}:M{R1}',ColorScaleRule(start_type='min',start_color='63BE7B',mid_type='percentile',mid_value=50,mid_color='FFFFFF',end_type='max',end_color='F8696B'))
sc.conditional_formatting.add(f'P{R0}:P{R1}',FormulaRule(formula=[f'LEFT(P{R0},28)="High stress / market calm"'],fill=PatternFill('solid',fgColor='FCE4D6')))
r=R1+2
for k,t in enumerate(['Sort or filter by Rank to see the largest gaps. Quadrant "High stress / market calm" = complacent: losses the market is not pricing (back-test: worst 12m returns).',
                      'Sources: prices, NAV history and baselines from Bloomberg (BDP/BDH); NAV per share, stressed bucket and net assets from the latest 10-Q/10-K (SEC EDGAR).',
                      'Blank gap = no price after the latest filing, or no stress data (e.g. PFX, OTF before its baseline existed).']):
    sc.cell(r+k,1,t).font=Font(name=F,italic=True,size=9)
sc.freeze_panes='C2'
sc.auto_filter.ref=f'A1:Q{R1}'
# ---------- Allocations
al=wb.create_sheet('Allocations')
heads=['Split method','BDC','Facility','Bank','Commitment ($M)','Drawn ($M)','BDC gap','Gap available (1/0)','Commitment x gap','BDC stress score','Stress available (1/0)','Commitment x stress','High-stress commitment','Complacent commitment']
hdr(al,1,heads,[10,8,34,30,12,11,9,9,12,10,9,12,12,12])
A=E['alloc']; a0=2; a1=a0+len(A)-1
SCT=f"Scorecard!$A${R0}:$A${R1}"
for i,(m,b,f,bank,cm,drn) in enumerate(A):
    r=a0+i
    for j,v in enumerate([m,b,f,bank],1): al.cell(r,j,v).font=BLUE
    c=al.cell(r,5,round(cm,3)); c.font=BLUE; c.number_format='#,##0.0'
    c=al.cell(r,6,round(drn or 0,3)); c.font=BLUE; c.number_format='#,##0.0'
    c=al.cell(r,7,f'=IFERROR(INDEX(Scorecard!$M${R0}:$M${R1},MATCH(B{r},{SCT},0)),"")'); c.font=GRN; c.number_format='0.0%'
    al.cell(r,8,f'=IF(ISNUMBER(G{r}),1,0)')
    c=al.cell(r,9,f'=IF(H{r}=1,E{r}*G{r},0)'); c.number_format='#,##0.0'
    c=al.cell(r,10,f'=IFERROR(INDEX(Scorecard!$O${R0}:$O${R1},MATCH(B{r},{SCT},0)),"")'); c.font=GRN; c.number_format='0.00'
    al.cell(r,11,f'=IF(ISNUMBER(J{r}),1,0)')
    c=al.cell(r,12,f'=IF(K{r}=1,E{r}*J{r},0)'); c.number_format='#,##0.0'
    c=al.cell(r,13,f'=IF(AND(K{r}=1,N(J{r})>{THR}),E{r},0)'); c.number_format='#,##0.0'
    c=al.cell(r,14,f'=IF(IFERROR(LEFT(INDEX(Scorecard!$P${R0}:$P${R1},MATCH(B{r},{SCT},0)),25),"")="High stress / market cal",E{r},0)'); c.number_format='#,##0.0'
al.cell(a1+2,1,'Allocation rules: full lender list = equal split (tiered: agent x1.5); partial list = agent 15%, other named 6%, rest unidentified; $300M+ syndicated revolver with no list = agent 15%, rest unidentified; SPV/funding facility = 100% agent. Source: 10-Q/10-K debt notes and credit-agreement signature pages (SEC EDGAR).').font=Font(name=F,italic=True,size=9)
al.freeze_panes='C2'; al.auto_filter.ref=f'A1:N{a1}'
# ---------- Bank exposure
be=wb.create_sheet('Bank exposure',2)
heads=['Bank','Bloomberg ID','BDCs lent to','Commitments, equal split ($M)','Commitments, tiered split ($M)','Drawn, equal ($M)','Commitment-weighted BDC gap','Commitment-weighted stress score','Commitments to high-stress BDCs ($M)','Commitments to complacent BDCs ($M)','Static mkt cap ($M)','Mkt cap (live, $M)','Static P/TBV','P/TBV (live)','Tangible equity ($M)','Commitments as % of tangible equity','Static CET1 (%)','CET1 (live, %)','5y CDS (bp, static)','Trading currency (live)','FX to USD (live)']
hdr(be,1,heads,[30,16,8,12,12,11,11,11,12,12,12,12,9,9,12,11,9,9,9,10,10])
tab=sorted(E['table'],key=lambda x:-x['commit_eq'])
b0=2; b1=b0+len(tab)-1
AR=lambda col:f'Allocations!${col}${a0}:${col}${a1}'
for i,tb in enumerate(tab):
    r=b0+i; bank=tb['bank']; bid=BK.get(bank)
    be.cell(r,1,bank).font=BLUE
    if bid: be.cell(r,2,bid).font=BLUE
    c=be.cell(r,3,tb['n_bdcs']); c.font=BLUE
    c=be.cell(r,4,f'=SUMIFS({AR("E")},{AR("D")},A{r},{AR("A")},"equal")'); c.number_format='#,##0'
    c=be.cell(r,5,f'=SUMIFS({AR("E")},{AR("D")},A{r},{AR("A")},"tiered")'); c.number_format='#,##0'
    c=be.cell(r,6,f'=SUMIFS({AR("F")},{AR("D")},A{r},{AR("A")},"equal")'); c.number_format='#,##0'
    c=be.cell(r,7,f'=IFERROR(SUMIFS({AR("I")},{AR("D")},A{r},{AR("A")},"equal")/SUMIFS({AR("E")},{AR("D")},A{r},{AR("A")},"equal",{AR("H")},1),"")'); c.number_format='0.0%'
    c=be.cell(r,8,f'=IFERROR(SUMIFS({AR("L")},{AR("D")},A{r},{AR("A")},"equal")/SUMIFS({AR("E")},{AR("D")},A{r},{AR("A")},"equal",{AR("K")},1),"")'); c.number_format='0.00'
    c=be.cell(r,9,f'=SUMIFS({AR("M")},{AR("D")},A{r},{AR("A")},"equal")'); c.number_format='#,##0;(#,##0);-'
    c=be.cell(r,10,f'=SUMIFS({AR("N")},{AR("D")},A{r},{AR("A")},"equal")'); c.number_format='#,##0;(#,##0);-'
    m=bm.get(bank); q=bq.get(bank); d=bc.get(bank)
    c=be.cell(r,11,fl(m['mkt_cap_usd']) if m else None); c.font=BLUE; c.number_format='#,##0'
    c=be.cell(r,12,f'=IF(B{r}="",K{r},IFERROR(IF(AND(ISNUMBER(BDP(B{r},"CUR_MKT_CAP")),ISNUMBER(U{r})),BDP(B{r},"CUR_MKT_CAP")/1000000*U{r},K{r}),K{r}))'); c.number_format='#,##0'
    c=be.cell(r,13,fl(m['p_tbv']) if m else None); c.font=BLUE; c.number_format='0.00x'
    c=be.cell(r,14,f'=IF(B{r}="",M{r},IFERROR(IF(ISNUMBER(BDP(B{r},"PX_TO_TANG_BV_PER_SH")),BDP(B{r},"PX_TO_TANG_BV_PER_SH"),M{r}),M{r}))'); c.number_format='0.00x'
    c=be.cell(r,15,f'=IF(AND(ISNUMBER(L{r}),L{r}>0,ISNUMBER(N{r})),IF(N{r}>0,L{r}/N{r},""),"")'); c.number_format='#,##0'
    c=be.cell(r,16,f'=IF(ISNUMBER(O{r}),D{r}/O{r},"")'); c.number_format='0.0%'
    c=be.cell(r,17,fl(q['cet1']) if q else None); c.font=BLUE; c.number_format='0.0'
    c=be.cell(r,18,f'=IF(B{r}="",Q{r},IFERROR(IF(ISNUMBER(BDP(B{r},"BS_TIER1_COM_EQUITY_RATIO")),BDP(B{r},"BS_TIER1_COM_EQUITY_RATIO"),Q{r}),Q{r}))'); c.number_format="0.0"
    c=be.cell(r,20,f'=IF(B{r}="","",IFERROR(UPPER(BDP(B{r},"CRNCY")),""))')
    c=be.cell(r,21,f'=IF(T{r}="USD",1,IFERROR(IF(ISNUMBER(BDP(T{r}&"USD Curncy","PX_LAST")),BDP(T{r}&"USD Curncy","PX_LAST"),""),""))'); c.number_format='0.0000'
    c=be.cell(r,19,fl(d['cds_5y_bp']) if d else None); c.font=BLUE; c.number_format='0'
r=b1+1
be.cell(r,1,'Total').font=Font(name=F,bold=True)
for col in 'DEFIJ':
    c=be.cell(r,'ABCDEFGHIJ'.index(col)+1,f'=SUM({col}{b0}:{col}{b1})'); c.font=Font(name=F,bold=True); c.number_format='#,##0'
be.conditional_formatting.add(f'P{b0}:P{b1}',ColorScaleRule(start_type='min',start_color='FFFFFF',end_type='max',end_color='F8696B'))
for k,t in enumerate(['Read small lenders (e.g. Stifel) from the tiered column: an equal split overstates their share (rule 28).',
    'Unidentified syndicate members = the part of syndicated facilities whose lenders are not disclosed. Unassigned = facilities with no agent found.',
    'Live columns use BDP on the terminal and fall back to the static Bloomberg values (Nov 2026 market data; Q3 2026 CET1; Nov 2026 CDS). Banks with no static value were added in the full map and fill only on the terminal.']):
    be.cell(b1+3+k,1,t).font=Font(name=F,italic=True,size=9)
be.freeze_panes='B2'
# ---------- Back-test (static)
bt=wb.create_sheet('Back-test')
res=json.load(open(_os.path.join(config.WORK_DIR,'bt_results.json'))); b2=json.load(open(_os.path.join(config.WORK_DIR,'bt2.json'))); b3=json.load(open(_os.path.join(config.WORK_DIR,'bt3.json'))); b3v=json.load(open(_os.path.join(config.WORK_DIR,'bt3_venture.json')))
bt.cell(1,1,'Back-test 2022-2026 (static results from the Python back-test; 43 BDCs, about 13-18 quarters)').font=Font(name=F,bold=True,size=12)
hdr(bt,3,['Signal','Outcome','Top third','Bottom third','All BDCs','Top minus bottom'],[34,34,11,11,11,13])
keep=['Stress score alone','Gap (headline: A calm − SM 10%)','Market-implied markdown alone (A)']
outs=['NAV falls ≥5% within 4 qtrs','Regular dividend cut within 12m','12m total return vs median BDC']
r=4
for s_ in keep:
    for oc in outs:
        x=[q for q in res if q['signal']==s_ and q['outcome']==oc][0]
        vals=[s_,oc,x['top'],x['bottom'],x['base']]
        for j,v in enumerate(vals,1):
            c=bt.cell(r,j,v); c.font=BLUE if j>2 else BLK
            if j>2: c.number_format='0.0%'
        c=bt.cell(r,6,f'=C{r}-D{r}'); c.number_format='0.0%'
        r+=1
r+=1; bt.cell(r,1,'Robustness: top minus bottom third, 12m return or event rate').font=Font(name=F,bold=True)
r+=1; hdr(bt,r,['Signal','Outcome','All (43)','Bootstrap 5th pct','Bootstrap 95th pct','Survivors only','2023+ only','With venture lenders (48)'])
nm={'stress_score':'Stress score','GAP_A_calm_10%':'Gap (headline)','MIM_A_calm':'Market discount alone','GAP_A_trail_10%':'Gap (trailing baseline)','GAP_B_10%':'Gap (regression)'}
on={'ev_nav5':'NAV falls ≥5% within 4 qtrs','div_cut_12m':'Dividend cut within 12m','rel_tr_12m':'12m return vs median BDC'}
for x in [q for q in b3 if q['variant']=='All']:
    r+=1
    sv=[q for q in b3 if q['signal']==x['signal'] and q['outcome']==x['outcome']]
    g=lambda v:[q['spread'] for q in sv if q['variant']==v][0]
    vv=[q['spread'] for q in b3v if q['signal']==x['signal'] and q['outcome']==x['outcome'] and q['variant']=='All'][0]
    for j,v in enumerate([nm[x['signal']],on[x['outcome']],x['spread'],x['ci5'],x['ci95'],g('Survivors only'),g('2023+ only'),vv],1):
        c=bt.cell(r,j,v); c.font=BLUE if j>2 else BLK
        if j>2: c.number_format='0.0%'
r+=2; bt.cell(r,1,'Quadrants (split at each quarter\'s median)').font=Font(name=F,bold=True)
r+=1; hdr(bt,r,['Quadrant','Observations','NAV falls ≥5% (4q)','Dividend cut (12m)','Avg NAV change (4q)','12m return vs median'])
for k,v in b2['quad'].items():
    r+=1
    for j,x in enumerate([k,v['n'],v['nav5'],v['divcut'],v['navchg'],v['rel12']],1):
        c=bt.cell(r,j,x); c.font=BLUE if j>1 else BLK
        if j>2: c.number_format='0.0%'
r+=2
for t in ['Source: Python back-test on SEC EDGAR stress data and Bloomberg prices/NAV/dividends, Dec 2026. Bootstrap resamples whole BDCs (400 draws).',
          'Caveat: the calm baseline (Jan 2023-Jun 2025) overlaps the test period; the trailing-baseline gap avoids look-ahead and is much weaker.']:
    bt.cell(r,1,t).font=Font(name=F,italic=True,size=9); r+=1
# fonts default Arial
for ws in wb:
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None and c.font.name!=F:
                c.font=Font(name=F,bold=c.font.bold,italic=c.font.italic,color=c.font.color,size=c.font.size)
wb.save(_os.path.join(config.WORK_DIR,'BDC_Stress_Monitor_model.xlsx')); print('ok',n,len(tab),len(A))
