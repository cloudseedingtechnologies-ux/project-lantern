"""Pre-draw developer controls, kept out of scored streams."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import *
from itertools import product
import random
def run():
    counts=Counter();t=table();check=width.check()
    counts['referee']=referee.self_test()
    for u in range(-2048,2049):
        l,h=referee._weight(u,256)
        a=Plain(0,t).fetch(u)
        need(a<<128<=l<=h<=(a+(u!=0))<<128,'ROM enclosure')
        counts['weights']+=1
    for m,a,k in product((6,7),(*METHODS,'A2'),range(-128,129)):
        v=leaf([(k,128,-128,-128,128)],a,m)
        for _ in range(20):v=merge(a,v,v)
        lay=plan(a,m)
        need(v==decode(encode(v,lay),lay),'pack')
        counts['extremes']+=1
    for w in range(0x3f80):
        mid=numeric.lift(w)+numeric.lift(w+1)
        for sign in (-1,1):
            r=numeric.nearest(sign*mid,2)
            want=w+(w&1)
            need(r==want+(32768 if sign<0 and want else 0),'midpoint')
            counts['midpoints']+=1
    # Test exact gate against brute force over all 32 corners.
    rng=random.Random(69914)
    for i in range(256):
        box=[(128,128+rng.randint(0,6))]
        for j in range(4):
            l=rng.randint(-12000,12000)
            box.append((l,l+rng.randint(0,2000)))
        w,yes=numeric.gate(box)
        checked=True
        for d,*vs in product(*box):
            if 100*sum((v*numeric.Y-128*d*numeric.lift(tick))**2 for v,tick in zip(vs,w))>sum((v*numeric.Y)**2 for v in vs):checked=False
        need(yes==checked,'gate')
        counts['corner_comparisons']+=32
    for a in CANDIDATES:
        for m in (6,7):
            rows=[(rng.randrange(-128,129),*[rng.randrange(-128,129) for i in range(4)]) for j in range(2048)]
            raw=wire(rows);key='B' if a=='B0' else a
            tree=build(raw,key,m);check_tree(raw,key,m,tree)
            for q in (-16,-1,2,15):
                ref=referee.reference(rows,q)
                r=read(t,raw,q,a,m,tree)
                p=read(t,raw,q,a,m,tree,cap=0)
                need(not p['words'] and p['reason']=='arithmetic_cap','credit denial')
                valid(r['trace'],ref)
                counts['dev_boxes']+=len(r['trace'])
                # Lock the exact decision charge using a root-only test.
                fee=r['trace'][0]['cost']
                z=read(t,raw,q,a,m,tree,cap=fee-1)
                need(not z['trace'] and not z['words'] and z['credits']<fee,'short fee')
                counts['withdrawal_tests']+=2
    # Constant keys, zero target, and one represented endpoint extreme.
    for k,x in [(128,0),(-128,128),(0,-128)]:
        rows=[(k,x,0,0,0)]*2048;raw=wire(rows)
        ref=referee.reference(rows,16)
        for a in CANDIDATES:
            key='B' if a=='B0' else a
            r=read(t,raw,16,a,6,build(raw,key,6))
            valid(r['trace'],ref)
            need(r['words'] and ref.check(r['words'])[0]=='YES','constant')
            counts['constant']+=1
    return dict(checks=counts,rom=digest(t),widths=check)
if __name__=='__main__': print(json.dumps(run(),sort_keys=True,indent=2))
