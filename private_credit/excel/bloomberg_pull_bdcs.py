# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
# Writes an Excel workbook of BDH/BDP formulas; open it on a Bloomberg terminal, let it fill, save it.
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
active="ARCC BBDC BCIC BCSF BXSL CCAP CGBD CION CSWC FDUS FSK GBDC GECC GLAD GSBD KBDC LIEN MAIN MFIC MSDL MSIF NCDL NMFC OBDC OCSL OFS OTF PFLT PFX PNNT PSBD PSEC SAR SCM SLRC TCPC TSLX WHF".split()
dead={"BKCC":"2024-03-18","FCRD":"2023-03-09","LRFC":"2025-07-14","MRCC":"2026-04-14","OBDE":"2025-01-10"}
tick=active+list(dead)
assert len(tick)==43
wb=Workbook()
hdr=Font(bold=True); fill=PatternFill("solid",fgColor="F3F3F3")
# README
r=wb.active; r.title="README"
lines=["BDC stress monitor - Bloomberg pull (43 BDCs, universe locked 2026-12-13)","",
"How to run:",
"1. Open this file in Excel on the Bloomberg terminal PC (Bloomberg tab must be active / logged in).",
"2. Go to each tab (Monthly_Mkt, Quarterly_Fund, Dividends). Formulas refresh automatically; if not, Bloomberg tab > Refresh Workbook.",
"3. Wait until no cell says '#N/A Requesting Data...' (can take a few minutes for 43 BDCs).",
"4. Sanity check: Quarterly_Fund, ARCC block, BOOK_VAL_PER_SH for 12/31/2025 should be about 19.94 (ARCC's reported NAV/share).",
"5. Save a copy with values only: Bloomberg tab > Convert/Snapshot (or Copy > Paste Special > Values) and upload that copy.",
"",
"What each tab pulls:",
"Monthly_Mkt: month-end price, P/NAV (PX_TO_BOOK_RATIO), market cap. Dec 2021 - Nov 2026.",
"Quarterly_Fund: NAV/share (BOOK_VAL_PER_SH), net assets (TOT_COMMON_EQY), total assets. Q4 2021 - Q3 2026.",
"Dividends: full dividend history since Dec 2021 (to detect dividend cuts for the back-test).",
"",
"Notes:",
"- Dead BDCs (BKCC, FCRD, LRFC, MRCC, OBDE) will simply stop at their last trading date - that's expected.",
"- If a whole block shows #N/A Invalid Security, tell Claude the ticker.",
"- Raw Bloomberg data: keep for your own model, don't publish it."]
for i,t in enumerate(lines,1): r.cell(i,1,t)
r["A1"].font=Font(bold=True,size=13); r.column_dimensions["A"].width=120
# Tickers
t=wb.create_sheet("Tickers")
t.append(["Ticker","Bloomberg ID","Status","Last traded"])
for c in t[1]: c.font=hdr; c.fill=fill
for x in tick: t.append([x,f"{x} US Equity","Inactive" if x in dead else "Active",dead.get(x)])
t.column_dimensions["B"].width=18; t.column_dimensions["D"].width=12
def blocks(name, fields, per, start, end, stride):
    s=wb.create_sheet(name)
    for i,x in enumerate(tick):
        c=1+i*stride
        s.cell(1,c,x).font=Font(bold=True)
        s.cell(1,c).fill=fill
        s.cell(2,c,"Date").font=hdr
        for j,f in enumerate(fields): s.cell(2,c+1+j,f).font=hdr
        s.cell(3,c).value=f'=BDH(Tickers!$B${i+2},"{",".join(fields)}","{start}","{end}","Per={per}","Dts=S","Sort=A")'
        for k in range(stride-1): s.column_dimensions[L(c+k)].width=13
    s.freeze_panes="A3"
blocks("Monthly_Mkt",["PX_LAST","PX_TO_BOOK_RATIO","CUR_MKT_CAP"],"CM","12/31/2021","11/30/2026",5)
blocks("Quarterly_Fund",["BOOK_VAL_PER_SH","TOT_COMMON_EQY","BS_TOT_ASSET"],"CQ","12/31/2021","9/30/2026",5)
d=wb.create_sheet("Dividends")
d.append(["Ticker","BDS output (declared / ex / record / pay date, amount, frequency, type)"])
for c in d[1]: c.font=hdr; c.fill=fill
for i,x in enumerate(tick):
    row=2+i*80
    d.cell(row,1,x).font=Font(bold=True)
    d.cell(row,2).value=f'=BDS(Tickers!$B${i+2},"DVD_HIST_ALL","DVD_START_DT=20211201")'
for col in "BCDEFGH": d.column_dimensions[col].width=14
wb.save("BDC_bloomberg_pull.xlsx")
print("ok")
