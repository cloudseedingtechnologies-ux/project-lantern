"""Build two read-only scalar witnesses from a count and a signal polynomial."""
from pathlib import Path
from math import comb
import hashlib,json,os,struct,sys
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'demand6'),str(H.parent/'demand6'/'oracle')]
import search,physical
def wire(d,p,nlanes=4):
    assert 1<=nlanes<=4
    b=bytearray()
    for k,(n,s)in enumerate(zip(d,p),-128):
        for i in range(n):
            u=(min(max(s,-128),128))
            b.extend(struct.pack('<5h',k,*[(-1 if j&1 else 1)*u if j<nlanes else 0 for j in range(4)]))
            s-=u
        assert s==0
    assert len(b)==20480
    return bytes(b)
def open_case(spec):
    p=spec['values']
    return wire(spec['count0'],p),wire(spec['count1'],p)
def verify(pair,q):
    raw=list(pair)
    a,b=(physical.group(w)for w in raw)
    assert set(a[0])==set(b[0]) and all(a[0][k][1:]==b[0][k][1:]for k in a[0])
    profile=lambda t:sorted(x for x in struct.iter_unpack('<5h',t) if any(x[1:]))
    assert profile(raw[0])==profile(raw[1])
    d=next(j for j in range(1,257) if sum((a[0][k][0]-b[0][k][0])*k**j for k in a[0]))
    vals=[]
    for r,x in zip(raw,(a,b)):
        Y=physical.intervals(*x,q)
        w,t=physical.nearest(Y)
        v,j=physical.decision(Y,w)
        assert j is not None
        vals.append(dict(raw=physical.sha(r),q=q,bounds=Y,words=w,decision=v,relative_gap=[a-physical.DEC//10 for a in j]))
    assert vals[0]['words']==vals[1]['words']and vals[0]['decision']!=vals[1]['decision']
    return dict(first_separating_moment=d,equal_through=d-1,support=len(a[0]),nonzero_rows=len(profile(raw[0])),rows=vals,q=q,
               fraction=physical.F,gap_denominator=physical.DEC)
def emit(s,path):
    pair=open_case(s)
    r=verify(pair,s['q'])
    assert r['first_separating_moment']==s['degree']
    path.mkdir()
    for j,b in enumerate(pair):(path/('wire%d.bin'%j)).write_bytes(b)
    for n,o in [('recipe',s),('evidence',r)]:
        (path/(n+'.json')).write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
    return r
if __name__=='__main__':
    os.umask(0o077)
    spec=search.construct(12,list(range(1,23)))
    r=emit(spec,Path(sys.argv[1]))
    print('d',r['first_separating_moment'],'q',r['q'],'nonzero',r['nonzero_rows'])
    for x in r['rows']:print(x['decision'],x['words'],x['relative_gap'][0]/r['gap_denominator'])
