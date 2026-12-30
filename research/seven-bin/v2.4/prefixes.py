"""Block proof for every prefix of the signed stream, no query sampling."""
from pathlib import Path
import sys,json,math,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from linear import Affine,rows,need
from envelope import cap,F
def run(out):
    A=Affine()
    U=[0]*64;m=0;minU=None;start=1024;end=0;blocks=[];sha=hashlib.sha256()
    def close():
        p=A.seal()
        need(end==p['n'] and p['m']==m and p['center_sq_units']==sum(y*y for y in U),'state')
        C=min(p['caps'])
        ratio=math.isqrt(minU*m*10**12//(minm*C))
        blocks.append(dict(first=start,last=end,witness=arg,first_mass=m0,last_mass=m,
              min_mass=minm,center_sq_at_witness=minU,cap=C,K_floor_1e6=ratio,caps=p['caps']))
    for n,(k,v) in enumerate(rows(),1):
        sha.update(bytes(x+64 for x in k+v))
        a=1<<(k[0]+60)
        if n>start and (m+a)*100>105*m0:
            close()
            start=n;minU=None
        A.append(k,v)
        U=[x+a*y for x,y in zip(U,v)];m+=a;end=n
        if n<1024:continue
        u=sum(x*x for x in U)
        need(u<<200 >= (16*m)**2,'center guard')
        if n==start:m0=m
        if minU==None or minU*m>u*minm:minU=u;minm=m;arg=n
    close()
    low=min(b['K_floor_1e6'] for b in blocks)
    print('blocks',len(blocks),'worst',low,[(b['first'],b['last']) for b in blocks if b['K_floor_1e6']<4000000][:20],flush=True)
    obj=dict(sealed_intervals=blocks,first=1024,last=end,minimum_K_floor_1e6=low,
        stream_sha256=sha.hexdigest(),certified_prefixes=sum(b['last']+1-b['first'] for b in blocks if b['K_floor_1e6']>=4000000))
    if low>=4000000:obj['uniform']=cap(F(low,1000000))
    with open(out,'x') as f:json.dump(obj,f,sort_keys=True,indent=1);f.write('\n')
if __name__=='__main__':run(sys.argv[1])
