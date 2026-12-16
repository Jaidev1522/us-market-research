# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
# usage: python bank_pull_to_csv.py Bank_and_controls_pull.xlsx
import openpyxl,warnings,datetime as d
warnings.filterwarnings('ignore')
wb=openpyxl.load_workbook(_sys.argv[1],data_only=True)
print(wb.sheetnames)
print([ (r[0].value,r[1].value) for r in wb['Fields'].iter_rows(min_row=2,max_row=6)])
def parse(ws,stride,nf):
    out={}
    for c in range(1,ws.max_column+1,stride):
        t=ws.cell(1,c).value
        if not t: continue
        rows=[]
        for r in range(3,ws.max_row+1):
            dt=ws.cell(r,c).value
            if dt is None: continue
            rows.append([dt]+[ws.cell(r,c+1+j).value for j in range(nf)])
        out[t]=rows
    return out
num=lambda v:isinstance(v,(int,float))
bm=parse(wb['Banks_Monthly'],5,3); bq=parse(wb['Banks_Quarterly'],6,4); cm=parse(wb['Controls_Monthly'],3,1)
print('\nBANK  monthly(px,ptbv) | quarterly(cet1,totcap,tbv,ta) | latest cet1')
for t in bm:
    m=bm[t]; q=bq.get(t,[])
    errs=[r[0] for r in m if not isinstance(r[0],d.datetime)][:1]
    c1=[r for r in q if num(r[1])]
    print(f"{t[:34]:34} {len(m):2} {sum(num(r[1]) for r in m):2} {sum(num(r[2]) for r in m):2} | {len(q):2} {sum(num(r[1]) for r in q):2} {sum(num(r[2]) for r in q):2} {sum(num(r[3]) for r in q):2} {sum(num(r[4]) for r in q):2} | {c1[-1][1] if c1 else '-'} {errs}")
print('\nCONTROLS')
for t,rs in cm.items(): print(f"{t:26} {len(rs)} ok {sum(num(r[1]) for r in rs)} {rs[0][:2] if rs else ''} -> {rs[-1][:2] if rs else ''}")
s=wb['Banks_CDS']
print('\nCDS tickers:',[ (s.cell(r,1).value,s.cell(r,3).value) for r in range(2,44)])
cds={}
for i in range(42):
    c=6+i*3; vals=[s.cell(r,c+1).value for r in range(2,s.max_row+1)]
    cds[s.cell(1,c).value]=sum(num(v) for v in vals)
print(cds)
import csv
_os.makedirs(config.BBG_DIR,exist_ok=True); _os.chdir(config.BBG_DIR)
with open('banks_monthly.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['bank','date','px_usd','p_tbv','mkt_cap_usd'])
    for t,rs in bm.items():
        for r in rs:
            if isinstance(r[0],d.datetime): w.writerow([t,r[0].date()]+r[1:])
with open('banks_quarterly.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['bank','date','cet1','tot_cap_ratio','tbv_ps','total_assets'])
    for t,rs in bq.items():
        for r in rs:
            if isinstance(r[0],d.datetime): w.writerow([t,r[0].date()]+r[1:])
with open('controls_monthly.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['series','date','level'])
    for t,rs in cm.items():
        for r in rs:
            if isinstance(r[0],d.datetime): w.writerow([t,r[0].date(),r[1]])
