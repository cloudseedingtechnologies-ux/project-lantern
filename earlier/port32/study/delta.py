import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
def pairs(data,target,control):
    A={key(r):r for r in data if r['method']==control}
    B={key(r):r for r in data if r['method']==target}
    need(A.keys()==B.keys() and A,'unaligned')
    out=Counter()
    a=b=0
    for k,x in A.items():
        y=B[k]
        if x['words']:
            t='lost' if not y['words'] else 'identical' if x['words']==y['words'] else 'changed'
        else:
            t='recovered' if y['words'] else 'neither'
        out[t]+=1
        a+=int(x['credits']);b+=int(y['credits'])
    return dict(before=control,after=target,n=len(A),**{k:out[k]for k in ('identical','changed','recovered','lost','neither')},old_credits=a,new_credits=b,savings_pct=round(100*(a-b)/a,4))
def result(data):
    for t in dict.fromkeys(r['method']for r in data):
        u=[r for r in data if r['method']==t]
        print(t,len(u),sum(bool(r['words'])for r in u),sum(int(r['credits'])for r in u),max(int(r['credits'])for r in u),sum(int(r['visits']) for r in u),sum(r['words']==r['nearest']and bool(r['words'])for r in u),max((float(r['upper'])for r in u if r['upper']),default=None),dict(Counter(r['reason']for r in u)))
if __name__=='__main__':
    data=sum((rows(Path(p)/'ledger.csv')for p in sys.argv[1:]),[])
    result(data)
    for t,b in [('E31','S31'),('E23','S23'),('E0','P'),('D128','X'),('D344','X'),('E31','HTight'),('E31','G')]:
        if {t,b}<={r['method'] for r in data}:print(pairs(data,t,b))
