"""Fresh decision-domain stress archive. This creates test records, not decoder outcomes."""
from pathlib import Path
from types import SimpleNamespace
import struct,hashlib,json,runpy,collections,sys,time
R=Path(__file__).resolve().parent
P=SimpleNamespace(**runpy.run_path(str(R/'parent/probe.py')))
need=P.require;H=P.H
N=16384
W=(1,2,4,8,16,32)
TOP=72+64*36
LEAF=8*34
def dump(d):return (json.dumps(d,sort_keys=True,indent=2)+'\n').encode()
def rows(seed):
    p=bytearray()
    for page in range(512):
        z=H(seed+b'row'+page.to_bytes(2,'big'))
        # Balanced difficulty with random page order within eight-page groups.
        shape=(page%8+H(seed+b'group'+bytes([page//8]))[0])%8
        for j in range(32):
            a=H(z+bytes([j]))
            y=a[0]&127
            flags=a[1]&31
            i=(j+z[1])%32
            varied=(False,a[2]<3,a[2]<35,i<8,i<16,i%8<4,i%4==0,True)[shape]
            v=[x&127 for x in a[4:9]] if varied else [y]*5
            if shape==2 and varied:v=[(y+1)%128]*5
            certified=int(v[2]==y and a[9]<192)
            x=(y<<6)|(flags<<1)|certified
            for t in v:x=(x<<7)|t
            p.extend(x.to_bytes(6,'big'))
    need(len(p)==6*N,'rows')
    return bytes(p)
def candidate(page,w):
    v=[P.sparse(page[i:i+6*w],w) for i in range(0,192,6*w)]
    return bytes([w]+[len(t)for t in v[:-1]])+b''.join(v)
def law(page):
    # Sum the two children’s exception lengths and add byte rounding only at each tested scale.
    costs={}
    def rec(start,w):
        if w==1:
            x=int.from_bytes(page[6*start:6*start+6],'big')
            t=x&((1<<35)-1)
            n=0 if t==(x>>41)*P.UNIT else 2 if t==(x&127)*P.UNIT else 6
        else:n=rec(start,w//2)+rec(start+w//2,w//2)
        costs[w]=costs.get(w,0)+1+min(6*w,(13*w+7)//8+n)
        return n
    rec(0,32)
    return costs
def decode(body):
    w=body[0];need(w in W,'width')
    n=32//w;p=n;out=bytearray()
    for i in range(1,n+1):
        l=body[i] if i!=n else len(body)-p
        need(0<l<=w*6 and p+l<=len(body),'chunk')
        out+=P.unpack(body[p:p+l],w);p+=l
    need(p==len(body) and len(out)==192,'body')
    return bytes(out)
def compile_archive(raw,seed,policy):
    header=bytearray(struct.pack('>4sBBH32s32s',b'EE33',1,policy,64,H(raw),seed))
    data=bytearray();sizes=collections.Counter()
    for g in range(64):
        d=bytearray();b=bytearray()
        for j in range(8):
            k=(8*g+j)*192
            pg=raw[k:k+192]
            if not policy:
                z=law(pg)
                w=min(W,key=lambda a:(z[a],-a))
            else:w=policy
            block=candidate(pg,w)
            sizes[w]+=1
            if not policy:need(len(block)==z[w],'law')
            b+=block;d+=struct.pack('>H32s',len(b),H(block))
        data+=d+b;header+=struct.pack('>I32s',len(data),H(d))
    need(len(header)==TOP and len(data)>10624,'size')
    return bytes(header+data),H(header).hex(),sizes
def inputs():
    b=(R/'draw.json').read_bytes();p=json.loads(b)
    a=(R/'frozen.json').read_bytes()
    need(H(a).hex()==p['freeze'],'freeze')
    for f,d in json.loads(a).items():need(H((R/f).read_bytes()).hex()==d,f)
    return bytes.fromhex(p['seed'])
def store(name,b):
    p=R/'data'/name
    if '--create' in sys.argv:
        with p.open('xb')as f:f.write(b)
    need(p.read_bytes()==b,'archive '+name)
def main():
    s=inputs();r=rows(s);store('rows.bin',r)
    roots={};cost={}
    for w in W+(0,):
        b,root,sel=compile_archive(r,s,w);tag='b'+str(w)
        store(tag+'.bin',b)
        roots[tag]=root
        cost[tag]=dict(size=len(b)+32,body=len(b)-TOP-64*LEAF,index=TOP+64*LEAF+32,
            hash_input=len(r)+len(b),sha_calls=578,
            widths=sel,raw=6*N,encoded_chunks=sum(32//k*n for k,n in sel.items()),
            sizing_nodes=0 if w else 512*63)
    store('roots.json',dump(roots));store('storage.json',dump(cost))
    print('Firefly archive PASS',H(r).hex(),cost['b0'])
if __name__=='__main__':main()
