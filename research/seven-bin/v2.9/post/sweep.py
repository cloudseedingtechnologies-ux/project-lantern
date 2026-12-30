"""Standalone post-panel validation for the tiny-argument route."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from midpoint import *
from confirm import cases
from fractions import Fraction
from collections import Counter

def verify_corpus():
    with lzma.open(root/'evidence/inputs.jsonl.xz','rt') as f:
        for line,r in zip(f,csv.DictReader((root/'Lantern_v2_9_Decisions.csv').read_text().splitlines()),strict=True):
            k,_,_,t,rows,_,_=json.loads(line)
            if 0<abs(t)<=16:
                guard(k==r['key'],'index')
                yield 'fresh',t,rows,r['nearest'],r['feasible']
    with lzma.open(root/'evidence/prior.csv.xz','rt') as f,lzma.open(root/'frozen/evidence/prefix.csv.xz','rt')as g:
        for (s,_,_,t,rows),r,p in zip(cases(),csv.DictReader(f),csv.DictReader(g),strict=True):
            if 0<abs(t)<=16:
                guard(r['key']==p['key']==sha(panel.canonical(t,rows)),'prior')
                yield 'prior',t,rows,p['words_hash'],r['feasible']
def main():
    guard(2*96**14 < policy.A*14,'tail')
    for t in range(1,17):
        for j,v in enumerate(taylor(t)):
            w=Fraction(t*j,policy.A)
            a=sum(w**i/factorial(i) for i in range(17))
            b=a+2*w**17/factorial(17)
            guard(v<=Q*a<=Q*b<=v+1,'bounds')
    counts=Counter()
    for panel,t,rows,expected,truth in verify_corpus():
        bank,d,n=data(rows,t)
        w,res,nr,l,h=smallbank(bank,t)
        p=pack(w)
        if panel=='prior':p=sha(bytes.fromhex(p))
        counts[panel,res,truth,nr,p==expected]+=1
        guard((res=='HOLD' or (int(truth)==(res=='YES')and p==expected))and (not nr or p==expected),'post error')
    print(json.dumps([[*k,v] for k,v in sorted(counts.items())],separators=(',',':')))
if __name__=='__main__':main()
