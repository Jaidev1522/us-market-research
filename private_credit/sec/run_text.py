# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
import json,glob,os,sys
from multiprocessing import Pool
sys.path.insert(0,'.')
import natext
os.makedirs('natxt',exist_ok=True)
def job(f):
    s=json.load(open(f)); key=f"{s['t']}_{s['period']}"
    out=f'natxt/{key}.json'
    if os.path.exists(out) or s['status']!='ok': return
    try: r=natext.na_pct(f'inst_gz/{key}.xml.gz',s['period'])
    except Exception as e: r=('err',repr(e)[:200])
    json.dump(r,open(out,'w'))
if __name__=='__main__':
    with Pool(2) as p: p.map(job,sorted(glob.glob('sum/*.json')),chunksize=4)
    print(len(glob.glob('natxt/*.json')))
