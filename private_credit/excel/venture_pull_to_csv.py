# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
# Append the venture-lender Bloomberg pull to copies of the core CSVs -> data/bloomberg_venture
# usage: python venture_pull_to_csv.py venture_lenders_pull.xlsx [venture_dividends_fix.xlsx]
import openpyxl,csv,os,shutil,sys,datetime as dt
src=sys.argv[1:]  # main pull, optional dividend fix
os.makedirs(config.BBG_VENTURE_DIR,exist_ok=True)
for f in ['mkt_monthly.csv','nav_quarterly.csv','dividends.csv']: shutil.copy(_os.path.join(config.BBG_DIR,f),_os.path.join(config.BBG_VENTURE_DIR,f))
wb=openpyxl.load_workbook(src[0],data_only=True)
def blocks(ws,step):
    c=1
    while ws.cell(1,c).value:
        yield ws.cell(1,c).value.split()[0],c; c+=step
def todt(d):
    if isinstance(d,(int,float)) and 30000<d<60000: return dt.datetime(1899,12,30)+dt.timedelta(days=d)
    return d
ds=lambda d: d.strftime('%Y-%m-%d') if isinstance(d,dt.datetime) else None
with open(_os.path.join(config.BBG_VENTURE_DIR,'mkt_monthly.csv'),'a',newline='') as f:
    w=csv.writer(f); ws=wb['Monthly']
    for t,c in blocks(ws,5):
        for r in range(3,ws.max_row+1):
            d=ws.cell(r,c).value
            if isinstance(d,dt.datetime): w.writerow([t,ds(d),ws.cell(r,c+1).value,ws.cell(r,c+2).value,ws.cell(r,c+3).value])
with open(_os.path.join(config.BBG_VENTURE_DIR,'nav_quarterly.csv'),'a',newline='') as f:
    w=csv.writer(f); ws=wb['Quarterly']
    for t,c in blocks(ws,5):
        for r in range(3,ws.max_row+1):
            d=ws.cell(r,c).value
            if isinstance(d,dt.datetime): w.writerow([t,ds(d),ws.cell(r,c+1).value,ws.cell(r,c+2).value,ws.cell(r,c+3).value,'bbg venture pull'])
def divs(ws,step):
    out=[]
    for t,c in blocks(ws,step):
        for r in range(4,ws.max_row+1):
            ex=todt(ws.cell(r,c+1).value)
            if isinstance(ex,dt.datetime) and ws.cell(r,c+4).value is not None:
                out.append([t,ds(ex),ws.cell(r,c+4).value,ws.cell(r,c+5).value,ws.cell(r,c+6).value])
    return out
D=divs(wb['Dividends'],5)
if len(src)>1: D+=divs(openpyxl.load_workbook(src[1],data_only=True)['Dividends'],9)
with open(_os.path.join(config.BBG_VENTURE_DIR,'dividends.csv'),'a',newline='') as f: csv.writer(f).writerows(D)
import collections; print(collections.Counter(r[0] for r in D))
