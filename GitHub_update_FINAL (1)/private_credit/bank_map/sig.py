# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import os as _os,sys as _sys; _H=_os.path.dirname(_os.path.abspath(__file__)); _sys.path[:0]=[_H,_os.path.dirname(_H)]
import config
_os.chdir(config.BANK_DIR)
import re,html,sys
sys.path.insert(0,_os.path.join(config.ROOT,'sec'))
from batch import get
def text(u):
    x=get(u).decode('utf-8','ignore'); x=re.sub(r'(?i)<br\s*/?>|</p>|</div>|</tr>','\n',x); x=html.unescape(re.sub(r'<[^>]+>',' ',x))
    return '\n'.join(' '.join(l.split()) for l in x.split('\n') if l.strip())
LEND=re.compile(r'^([A-Z][A-Za-z0-9&.,\'’()\- ]{3,90}?),?\s*(?:individually\s*)?(?:and\s*)?as\s+(?:an?\s+)?(?:Issuing Bank,?\s*(?:and\s*)?)?(?:Swingline Lender,?\s*(?:and\s*)?)?(?:Administrative Agent|Collateral Agent|Syndication Agent|Documentation Agent|Lender|Revolving Lender|Term Lender|Multicurrency Lender|Dollar Lender|Issuing Bank|Assuming Lender|Increasing Lender|Extending Lender|Non-Extending Lender)',re.M)
def lenders(u):
    x=text(u)
    i=x.find('[Signature Page')
    tail=x[int(len(x)*0.45):] if i<0 else x[max(0,i-20000):]
    names=[]
    for m in LEND.finditer(tail):
        n=m.group(1).strip(' ,')
        n=re.sub(r'^(?:By|Name|Title)\s*:?.*','',n)
        if len(n)<4 or re.search(r'(?i)^(the|each|such|any|a|an)\b|borrower|company|guarantor',n): continue
        if n not in names: names.append(n)
    return names
if __name__=='__main__':
    for u in sys.argv[1:]:
        L=lenders(u); print(len(L)); print(L)
