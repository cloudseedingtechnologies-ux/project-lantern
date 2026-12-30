"""Post-run independent wire reader and pressure tests. Standard library only."""
from pathlib import Path
import struct,csv,hashlib,sys,json,gzip
R=Path(__file__).resolve().parent
def H(x):return hashlib.sha256(x).digest()
def require(x):
    if not x:raise ValueError('observation did not check')
def rows(name):return csv.DictReader((R/name).read_text().splitlines())
Q=list(range(-16,0))+list(range(1,17))
def block(a,n,flat=False):
    pos=0
    def get(w):
        nonlocal pos
        pos+=w
        require(pos<=8*len(a))
        return sum(((a[i//8]>>(i%8))&1)<<(i-pos+w) for i in range(pos-w,pos))
    def record():
        z=get(60)
        if z%32768==16382:
            require(z==16382)
            return 'HOLD',None
        if z%32768==16383:
            require(z<2**35)
            u=[(z>>(15+5*j))%32 for j in range(4)]
            require(max(x%16 for x in u)<=10)
            return 'IMPOSSIBLE',tuple(x%16+(x//16)*32768 for x in u)
        u=[(z>>(15*j))%32768 for j in range(4)]
        require(max(x%16384 for x in u)<=16256)
        return 'YES',tuple(x%16384+(x//16384)*32768 for x in u)
    if flat or get(1)==0:
        out=[record() for _ in range(n)]
    else:
        cols=[]
        for j in range(4):
            x=get(15);w=get(4);u=[x]
            for _ in range(n-1):
                v=get(w)
                x=v if w==15 else x+((v>>1)^-(v%2))
                require(0<=x<32768);u.append(x)
            cols.append([0xbfff-t if t<16384 else t-16384 for t in u])
        out=[]
        for tup in zip(*cols,strict=True):
            v=max(x%32768 for x in tup)
            require(v<=16256)
            out.append(('IMPOSSIBLE' if v<=10 and get(1) else 'YES',tup))
    left=8*len(a)-pos
    require(0<=left<8 and get(left)==0)
    return out
def parse(b,u,w):
    v=b[:-32];require(H(v)==b[-32:])
    require(v[:40]==(b'E32C' if w else b'E32F')+bytes((1,w,0,1 if not w else 2))+bytes.fromhex(u))
    mask=int.from_bytes(v[40:44],'little')
    idx=[i for i in range(32) if mask>>i&1]
    if not w:return dict(zip((Q[i]for i in idx),block(v[44:],len(idx),True),strict=True))
    p=44+96//w;out={}
    for j in range(32//w):
        off,l=struct.unpack_from('<HB',v,44+3*j)
        qs=[Q[i] for i in idx if i//w==j]
        if not qs:require(off==l==0);continue
        require(p==off and p+l<=len(v))
        out.update(zip(qs,block(v[p:p+l],len(qs)),strict=True))
        p+=l
    require(p==len(v))
    return out
def run():
    labels={};order={}
    for t in rows('fresh/truth.csv'):
        u=t['raw'];q=int(t['q'])
        labels[u,q]=t['verdict'],tuple(int(x,16) for x in t['words'].split())
        order.setdefault(u,[]).append(q)
    f=(R/'strand.bin').read_bytes()
    cursor=checks=reject=timed=0;seen={}
    for r in rows('snapshots.csv'):
        u=r['raw'];m=r['order'];n=int(r['horizon']);w=int(r['width'])
        k=(u,m,n);require(k not in seen)
        s=order[u]
        req={'draw':s,'hot':s[:4]*8,'bursts':[q for i in range(0,16,4) for q in s[i:i+4]*2],'sorted':Q}[m][:n]
        size=int.from_bytes(f[cursor:cursor+2],'little')
        require(cursor==int(r['offset']) and size==int(r['length']))
        frame=f[cursor+2:cursor+size+2];cursor+=size+2
        require(H(frame).hex()==r['sha256'])
        data=parse(frame,u,w)
        require(data=={q:labels[u,q]for q in req})
        changed=bytearray(frame);changed[(cursor*19)%(size-32)]^=4
        try:parse(changed,u,w)
        except ValueError:reject+=1
        checks+=len(data)
        seen[k]=r['sha256'],str(len(data))
    require(cursor==len(f) and len(seen)==reject==2304)
    with gzip.open(R/'timings/observations.csv.gz','rt')as fh:
        for t in csv.DictReader(fh):
            if t['method']=='Strand' and t['policy']=='three':
                require((t['digest'],t['calls'])==seen[t['raw'],t['order'],int(t['horizon'])]);timed+=1
    require(timed==96*7*3)
    # Deliberate codec-only fixture. These words need not arise from attention.
    sys.path.insert(0,str(R))
    import adapt
    u=bytes(32);a=adapt.Flat(u,1,'flat','Strand')
    for i,q in enumerate(Q):
        a.step(q,lambda x:('YES',((0xbf80 if (i//4)%2 else 0x3f80),)*4))
    sizes={str(b):len(adapt.export(a,b,'Strand',u)[0].image)+32 for b in [1,2,4,8,16,32]}
    sizes['flat']=len(a.image)+32
    require(sizes['4']<min(sizes[t]for t in ['flat','8','16','32']))
    print(json.dumps(dict(decoded=checks,frames=len(seen),rejections=reject,clock_joins=timed,
        four_word_runs_only=sizes),indent=2))
if __name__=='__main__':run()
