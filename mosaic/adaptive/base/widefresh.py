"""Wide-strip challenge, adapting Desktop's pinned Breakwater inputs.
Public API: cases(seedhex). With no arguments, run named development checks.
"""
from pathlib import Path
from hashlib import sha256
import sys,runpy
from collections import Counter
ROOT=Path(__file__).resolve().parent
EXPECTED='cadb259cc0a5a8034d938f54b017b7b9b274b2a6df929afc7d6e6e94212d7769'
def require(b):
    if not b:raise ValueError('wide panel invariant')
def _generate(seedhex):
    seed=bytes.fromhex(seedhex) if isinstance(seedhex,str) else seedhex
    require(type(seed) is bytes and len(seed)==32)
    path=ROOT/'original/gen.py'
    require(sha256(path.read_bytes()).hexdigest()==EXPECTED)
    parent=runpy.run_path(str(path))
    seen=set()
    for batch in range(3):
        child=sha256(b'Lantern/wide/v1/source/'+seed+bytes([batch])).digest()
        index=Counter()
        for pid,kind,w,qs in parent['cases'](child):
            if kind not in ('shelf','shoal'):continue
            uid='wd%d%s'%(batch,pid[5:])
            rng=parent['Draw'](sha256(b'Lantern/wide/v1/edits/'+child).digest(),int(pid[5:]))
            count=2 << index[kind]
            index[kind]+=1
            # Select by query geometry, before any target or word evaluation.
            anchor=next(q for q in qs if abs(q[0])==abs(q[1])==1)
            a,b=anchor
            rows=[]
            for i in range(2048):
                z=int.from_bytes(w[7*i:7*i+7],'little')
                rows.append(tuple(((z>>(9*k))&511)-128 for k in range(6)))
            require(parent['pack'](rows)==w and len(set(qs))==len(qs)==16)
            sites=Counter(t[:2] for t in rows)
            require(len(sites)==1024 and set(sites.values())=={2})
            ax=min((0,1),key=lambda t:len({x[t] for x in sites}))
            short=rng.mix(sorted({x[ax] for x in sites}))
            require(len(short)==4)
            start={s:min(x[1-ax] for x in sites if x[ax]==s) for s in short}
            moved={};assigned=set(short)
            indices=rng.mix(range(48,208))
            for j in range(count):
                s=short[j%4]
                p=(s,start[s]+indices[j])[::1-2*ax]
                require(p in sites)
                x,y=p
                for k in rng.mix([k for k in range(-32,33) if k]):
                    q=(x+b*k,y-a*k)
                    if q[ax] in assigned or max(map(abs,q))>128:continue
                    moved[p]=q;assigned.add(q[ax])
                    break
            require(len(moved)==count and len(assigned)==4+count)
            post=[moved.get(row[:2],row[:2])+row[2:] for row in rows]
            require(sum(x!=y for x,y in zip(rows,post))==2*count)
            require(all(a*x[0]+b*x[1]==a*y[0]+b*y[1] and x[2:]==y[2:] for x,y in zip(rows,post)))
            out=parent['pack'](post)
            require(out not in seen and len(out)==20480 and len({r[:2] for r in post})==1024)
            seen.add(out)
            yield uid,kind,out,qs,anchor,count,w
        require(index==Counter(shelf=4,shoal=4))
    require(len(seen)==24)
def cases(seedhex):
    for uid,f,w,qs,*_ in _generate(seedhex):
        yield uid,f,w,qs
if __name__=='__main__':
    from json import dumps
    sys.path.insert(0,str(ROOT))
    import referee as R
    h=sha256()
    n=Counter()
    for uid,f,w,qs,q,m,parent in _generate('00'*32):
        require(R.grouped(R.unpack(w),*q)==R.grouped(R.unpack(parent),*q))
        n[f+'.'+str(m)]+=1
        n[f+'.anchor.'+R.judge(w,*q)[0]]+=1
        h.update(w)
    print(dumps(dict(counts=n,dev_wire_concatenation=h.hexdigest()),sort_keys=True))
