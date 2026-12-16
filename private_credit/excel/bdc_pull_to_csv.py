# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
# usage: python bdc_pull_to_csv.py BDC_bloomberg_pull.xlsx   (the filled-in workbook from bloomberg_pull_bdcs.py)
import openpyxl,warnings,datetime as d
warnings.filterwarnings('ignore')
wb=openpyxl.load_workbook(_sys.argv[1],data_only=True)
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
q=parse(wb['Quarterly_Fund'],5,3); m=parse(wb['Monthly_Mkt'],5,3)
print('ARCC Q', [ (r[0].date() if isinstance(r[0],d.datetime) else r[0], r[1]) for r in q['ARCC']])
for t in q:
    qr=q[t]; mr=m.get(t,[])
    bad=[r for r in qr if not isinstance(r[0],d.datetime)]
    nav=[r for r in qr if isinstance(r[1],(int,float))]
    pb=[r for r in mr if isinstance(r[2],(int,float))]
    first=nav[0][0].date() if nav else None; last=nav[-1][0].date() if nav else None
    print(f"{t:5} Q:{len(qr):2} navOK:{len(nav):2} {first}->{last} | M:{len(mr):2} pbOK:{len(pb):2} {'ERR:'+str(bad[0][0]) if bad else ''}")
import csv
_os.makedirs(config.BBG_DIR,exist_ok=True); _os.chdir(config.BBG_DIR)
with open('nav_quarterly.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['ticker','date','nav_ps','net_assets','total_assets'])
    for t,rs in q.items():
        for r in rs:
            if isinstance(r[0],d.datetime): w.writerow([t,r[0].date()]+r[1:])
with open('mkt_monthly.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['ticker','date','px','p_nav','mkt_cap'])
    for t,rs in m.items():
        for r in rs:
            if isinstance(r[0],d.datetime): w.writerow([t,r[0].date()]+r[1:])
