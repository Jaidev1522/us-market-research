# AI-assisted code (written with Claude): see ../../AI_DISCLOSURE.md
import re,collections
def _n(s): return ' '.join(s.split()).strip().lower()
def _f(x):
    try: return float(x)
    except: return 0.0
def dedupe(P):
    """Drop issuer-level aggregate rows (id = one ' - ' component of other rows' ids) when the
    aggregate's FV equals the sum of those rows within 2% (old schedules that tag issuer totals too)."""
    kids=collections.defaultdict(float)
    for p in P:
        parts=[_n(x) for x in re.split(r'\s+-\s+',p['id'])]
        if len(parts)>1:
            for c in set(parts): kids[c]+=_f(p['fv'])
    out=[]
    for p in P:
        a=_n(p['id']); fv=_f(p['fv'])
        if len(re.split(r'\s+-\s+',p['id']))==1 and a in kids and fv>0 and abs(kids[a]-fv)<=0.02*fv: continue
        out.append(p)
    return out
