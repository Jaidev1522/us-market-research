# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.SEC_DIR)
import json,time,urllib.request,os
UA={'User-Agent':config.UA}
C=json.load(open(_os.path.join(_H,'ciks.json')))
def get(u,p):
    if os.path.exists(p): return
    for k in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
            open(p,'wb').write(r); return
        except Exception as e: print('retry',u,e); time.sleep(2)
_os.makedirs('raw',exist_ok=True)
for t,c in C.items():
    get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json',f'raw/facts_{t}.json')
    get(f'https://data.sec.gov/submissions/CIK{c:010d}.json',f'raw/sub_{t}.json')
    time.sleep(0.25)
print('done')
