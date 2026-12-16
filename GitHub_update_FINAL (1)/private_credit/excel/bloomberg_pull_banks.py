# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
# Writes an Excel workbook of BDH/BDP formulas; open it on a Bloomberg terminal, let it fill, save it.
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
banks=[("JPMorgan","JPM US Equity"),("Wells Fargo","WFC US Equity"),("Bank of America","BAC US Equity"),("Citigroup","C US Equity"),
("Goldman Sachs","GS US Equity"),("Morgan Stanley","MS US Equity"),("U.S. Bancorp","USB US Equity"),("Truist","TFC US Equity"),
("Fifth Third (incl. Comerica)","FITB US Equity"),("Comerica (pre-merger history)","CMA US Equity"),("KeyCorp","KEY US Equity"),("Regions","RF US Equity"),
("M&T","MTB US Equity"),("Capital One","COF US Equity"),("State Street","STT US Equity"),("BNY","BK US Equity"),
("Raymond James","RJF US Equity"),("Stifel","SF US Equity"),("Western Alliance","WAL US Equity"),("Webster","WBS US Equity"),
("Atlantic Union","AUB US Equity"),("F.N.B. Corp (First National Bank of PA)","FNB US Equity"),("Northwest Bancshares","NWBI US Equity"),
("RBC","RY CN Equity"),("CIBC","CM CN Equity"),("BNP Paribas","BNP FP Equity"),("Societe Generale","GLE FP Equity"),
("SMFG (SMBC)","8316 JT Equity"),("MUFG","8306 JT Equity"),("Mizuho","8411 JT Equity"),("Barclays","BARC LN Equity"),
("HSBC","HSBA LN Equity"),("Deutsche Bank","DBK GR Equity"),("Standard Chartered","STAN LN Equity"),("Santander","SAN SM Equity"),
("ICBC","1398 HK Equity"),("Bank of Communications","3328 HK Equity"),("Chang Hwa Bank","2801 TT Equity"),("Taiwan Cooperative","5880 TT Equity"),
("Taiwan Business Bank","2834 TT Equity"),("First Financial Holding (First Commercial)","2892 TT Equity"),("Mega Financial","2886 TT Equity")]
ctrl=[("US HY OAS (Bloomberg)","LF98OAS Index"),("US IG OAS (Bloomberg)","LUACOAS Index"),("VIX","VIX Index"),("BDC ETF (BIZD)","BIZD US Equity"),
("KBW Bank Index","BKX Index"),("KBW Regional Bank Index","KRX Index"),("S&P 500","SPX Index"),("2y Treasury yield","USGG2YR Index"),
("10y Treasury yield","USGG10YR Index"),("SOFR","SOFRRATE Index")]
wb=Workbook(); hdr=Font(bold=True); fill=PatternFill("solid",fgColor="F3F3F3")
r=wb.active; r.title="README"
for i,t in enumerate(["Bank + market-controls pull (Part 2 and Method B)","",
"1. Open on the Bloomberg PC; let formulas fill (Bloomberg tab > Refresh if needed).",
"2. FIRST check Fields!B3 (CET1 field). On the terminal run FLDS for JPM US Equity, search 'CET1' and put the mnemonic that shows a value (~15%) in Fields!B3. Same for B4 (total capital ratio) if you want it.",
"3. Banks_CDS tab: column C asks Bloomberg for each bank's 5y CDS ticker. Blank/N.A. is fine for banks without CDS.",
"4. Save a values-only copy and upload it.","",
"Tabs: Banks_Monthly (price USD, P/TBV, mkt cap USD), Banks_Quarterly (CET1, tangible book/share, total assets), Banks_CDS (5y CDS monthly), Controls_Monthly (spreads, VIX, BDC ETF, bank indices, rates).",
"Notes: Land Bank of Taiwan, Apple Bank, EverBank and First Financial Bank (which one?) are not listed/identifiable - left out. Comerica kept for its pre-merger history.",
"Bank list = every named lender in the 5-BDC pilot map. It will be trimmed once the full bank map is built; pulling extra now is harmless."],1): r.cell(i,1,t)
r["A1"].font=Font(bold=True,size=13); r.column_dimensions["A"].width=140
f=wb.create_sheet("Fields")
rows=[("Field slot","Mnemonic (edit if needed)"),("P/TBV","PX_TO_TANG_BV_PER_SH"),("CET1 ratio","BS_TIER1_COM_EQUITY_RATIO"),("Total capital ratio","BS_TOT_CAP_TO_RISK_BASE_CAP"),
("Tangible book / share","TANG_BOOK_VAL_PER_SH"),("Total assets","BS_TOT_ASSET")]
for x in rows: f.append(x)
for c in f[1]: c.font=hdr; c.fill=fill
f["C3"]="<- unverified name: check with FLDS 'CET1'"; f["C4"]="<- unverified name: check with FLDS 'capital ratio'"
f.column_dimensions["A"].width=24; f.column_dimensions["B"].width=34
def lists(name,items):
    s=wb.create_sheet(name); s.append(["Name","Bloomberg ID"])
    for c in s[1]: c.font=hdr; c.fill=fill
    for x in items: s.append(list(x))
    s.column_dimensions["A"].width=42; s.column_dimensions["B"].width=20
lists("BankList",banks); lists("ControlList",ctrl)
def blocks(name,src,n,fieldexpr,labels,per,start,end,extra=""):
    s=wb.create_sheet(name); stride=len(labels)+2
    for i in range(n):
        c=1+i*stride
        s.cell(1,c).value=f"={src}!$A${i+2}"; s.cell(1,c).font=Font(bold=True)
        s.cell(2,c,"Date").font=hdr
        for j,l in enumerate(labels): s.cell(2,c+1+j,l).font=hdr
        s.cell(3,c).value=f'=BDH({src}!$B${i+2},{fieldexpr},"{start}","{end}","Per={per}","Dts=S","Sort=A"{extra})'
        for k in range(stride-1): s.column_dimensions[L(c+k)].width=13
    s.freeze_panes="A3"
blocks("Banks_Monthly","BankList",len(banks),'"PX_LAST,"&Fields!$B$2&",CUR_MKT_CAP"',["Price (USD)","P/TBV","Mkt cap (USD)"],"CM","12/31/2021","11/30/2026",',"Curr=USD"')
blocks("Banks_Quarterly","BankList",len(banks),'Fields!$B$3&","&Fields!$B$4&","&Fields!$B$5&","&Fields!$B$6',["CET1","Total cap ratio","TBV/share","Total assets"],"CQ","12/31/2021","9/30/2026")
s=wb.create_sheet("Banks_CDS"); s.append(["Bank","Bloomberg ID","5y CDS ticker","","CDS history (monthly, bp) starts in column F; one block per bank, 3 columns apart"])
for c in s[1]: c.font=hdr; c.fill=fill
for i in range(len(banks)):
    s.cell(i+2,1).value=f"=BankList!$A${i+2}"; s.cell(i+2,2).value=f"=BankList!$B${i+2}"
    s.cell(i+2,3).value=f'=BDP(B{i+2},"CDS_SPREAD_TICKER_5Y")'
    c=6+i*3
    s.cell(1,c).value=f"=A{i+2}"
    s.cell(2,c).value=f'=BDH(C{i+2}&" Corp","PX_LAST","12/31/2021","11/30/2026","Per=CM","Dts=S","Sort=A")'
s.column_dimensions["A"].width=34; s.column_dimensions["B"].width=18; s.column_dimensions["C"].width=18
blocks("Controls_Monthly","ControlList",len(ctrl),'"PX_LAST"',["Level"],"CM","12/31/2021","11/30/2026")
wb.save("Bank_and_controls_pull.xlsx"); print(len(banks),len(ctrl))
