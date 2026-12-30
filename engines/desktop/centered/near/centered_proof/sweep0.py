"""Sweep prototype paired endpoints only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paired import *
from collections import Counter
def scan(A=1400):
    gotten=[]; fail=Counter(); stats=Counter();t0=process_time()
    for a in range(1,A,2):
        for k in range(149,63,-1):
            if a>1<<(k-64):break
            t=a<<(149-k)
            b=(6*a).bit_length()
            p={10:12,11:11,12:10,13:9,14:8}.get(b,12)
            ok=test(a,k,12,p)
            if not ok:
                fail[('margin',p)]+=1;break
            pm=4 if k>=137 else (5 if k>=115 else 6 if k>=100 else 7 if k>=90 else 8)
            near=test(a,k,6,pm)
            if not near:
                fail[('mid',pm)]+=1;break
            gotten.append(t);stats[(p,pm)]+=1
    print('success',len(gotten),'time',process_time()-t0,'failed',fail,'stats',stats)
    print('first missing',[i for i in range(1,A*3) if i not in setg][:20] if (setg:=set(gotten)) else None)
if __name__=='__main__':scan()
