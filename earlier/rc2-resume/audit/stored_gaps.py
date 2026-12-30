"""Read only the supplied BF16 stream. No reference, producer output, or result summary."""
import hashlib,struct,sys,json,collections
from pathlib import Path
from fractions import Fraction as F
from functools import cache
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x: raise ValueError(msg)
@cache
def read_word(w):
    e=(w>>7)&255
    require(e!=255,'finite BF16')
    value=(-1 if w>>15 else 1)*((128 if e else 0)+(w&127))*(1<<max(0,e-1))
    actual=F(struct.unpack('>f',struct.pack('>H',w)+bytes(2))[0])
    require(F(value,1<<133)==actual,'two BF16 decoders disagree')
    return value,actual
def words(b):return [w for w in struct.unpack('<64H',b)]
def sparse(row):return [[j,f'{w:04x}'] for j,w in enumerate(row) if w]
def one(b,i):
    q,*data=[words(b[j:j+128]) for j in range(0,len(b),128)]
    k,v=data[:132],data[132:]
    abc=lambda row:[read_word(w) for w in row]
    qi=abc(q)
    scores=[]
    for row in k:
        ki=abc(row)
        fixed=F(sum(x[0]*z[0] for x,z in zip(qi,ki)),1<<266)
        ieee=sum((x[1]*z[1] for x,z in zip(qi,ki)),F(0))
        require(fixed==ieee,'independent dot product mismatch')
        scores.append(fixed)
    a=max(scores)
    groups=[]
    for gap in sorted({a-x for x in scores}):
        ids=[j for j,z in enumerate(scores) if a-z==gap]
        value=gap*(1<<112)
        groups.append(dict(gap=str(gap),count=len(ids),physical_rows=ids,score=str(a-gap),
                           K=sparse(k[ids[0]]),V=sparse(v[ids[0]]),q112=str(value),
                           floor=value//1,ceil=-(-value//1),ceil_fits_u128=(-(-value//1)<1<<128)))
    require([x['count'] for x in groups]==[2,1,129],'physical scores')
    near=groups[1]
    m=(1<<128)-F(near['q112'])
    return dict(index=i,stored_sha256=sha(b),Q=sparse(q),groups=groups,deficit_from_65536=str(F(65536)-F(near['gap'])),deficit_q112=str(m),extremal_u128=(1<<128)-1,near_ceil_would_require_bit128=not near['ceil_fits_u128'])
def main(src):
    buf=Path(src).read_bytes()
    require(sha(buf)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167','input pin')
    require(len(buf)==4+618*33920 and struct.unpack_from('<I',buf)[0]==618,'shape')
    records=[]
    for h in range(6):
        for j in range(28,32):
            i=j+103*h
            records.append(one(buf[4+i*33920:4+(i+1)*33920],i))
    for r in records:
        n=r['index']%103
        require(r['deficit_q112']==('1/2' if n in (28,29) else '1/256'),'arithmetic identity')
        require(r['groups'][1]['ceil']==1<<128 and r['groups'][1]['floor']==(1<<128)-1,'gap endpoint width')
    return dict(source_sha256=sha(buf),checked_fixtures=len(records),dot_products=132*len(records),methods=['signed integer BF16 quanta multiplied then summed','independently widen words to binary32 and sum exact Fraction products'],rows=records)
if __name__=='__main__':print(json.dumps(main(sys.argv[1]),indent=2,sort_keys=True))
