"""Additional full-information baseline for synthetic attention.
Raw, ordinary base-33 and reversible MW33 all use the same signed integer proof.
No proposal dependencies. Uses only methods from the pinned Desktop release.
"""
import sys,hashlib,struct,json,os
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import need,readbase,sha

def init(base):
    global L,F
    L=readbase(base)
    sys.path.insert(0,str(base/'folded'))
    import fold33 as F
    return L,F

def encode(rows):
    F.verify_rows(rows)
    ids=sorted(range(len(rows)),key=lambda i:(rows[i][2],rows[i][0],rows[i][1],rows[i][3]))
    pairs=L.partition([rows[i][2] for i in ids])
    if not pairs:return F.encode(rows,False)
    front=[ids[k] for ij in pairs for k in ij]
    need(sorted(front)==list(range(len(rows))),'cover')
    b=bytearray(F.HEADER.pack(b'MW33',len(rows),len(pairs)))
    for j in front:
        a,d,v,m=rows[j];b+=F.key_id(a,d,m,j).to_bytes(7,'little')
    b+=bytes(F.d.delta_byte(rows[i][2],rows[j][2]) for i,j in zip(front[::2],front[1::2],strict=True))
    for i in front[::2]:b+=F.encode_value(rows[i][2])
    return bytes(b),hashlib.sha256(b).digest()

def decode(packet,pin,restore=False):
    need(type(packet)==type(pin)==bytes and len(pin)==32 and len(packet)>=8,'packet')
    magic,n,p=F.HEADER.unpack_from(packet)
    if magic==b'LF33':
        need(p==0,'ordinary frame')
        return F.decode(packet,pin,restore=restore)
    need(magic==b'MW33' and 1<=p<=256 and n==2*p and len(packet)==8+7*n+42*p,'header')
    need(hashlib.sha256(packet).digest()==pin,'packet digest')
    keys=[];m=[];ordinal=[];vs=[];out=[None]*n
    for t in range(8,8+7*n,7):
        a,b,w,i=F.decode_key(int.from_bytes(packet[t:t+7],'little'))
        keys.append((a,b));m.append(w);ordinal.append(i)
    need(sum(m)<=1024 and sorted(ordinal)==list(range(n)),'mass or ordinal')
    k=8+7*n;codes=packet[k:k+p];k+=p
    for l,c in enumerate(codes):
        v=F.decode_value(packet[k:k+41]);k+=41;vs.append(v)
        need(c<=128,'sum symbol')
        s=1 if c<=64 else -1;j=(c-1)%64
        if c:need(-16<=s-v[j]<=16,'other coordinate')
        if restore:
            partner=[-x for x in v]
            if c:partner[j]+=s
            i=2*l
            out[ordinal[i]]=(*keys[i],v,m[i])
            out[ordinal[i+1]]=(*keys[i+1],tuple(partner),m[i+1])
    return out if restore else (keys,m,codes,vs)

def decide(orig,H,D,n):
    # H is the exact integer polynomial numerator. Clear the true positive
    # denominator. Charge the polynomial uncertainty on both sides.
    S=L.S;A=n*L.E;B=16*A
    lo,hi=D-A,D+A
    need(lo>0 and len(orig)==len(H)==64,'denominator')
    nmin=sum(max(0,abs(x)-B)**2 for x in H)*S**2
    nmax=sum((abs(x)+B)**2 for x in H)*S**2
    def risk(u):
        low=high=0
        for z,h in zip(u,H,strict=True):
            c=abs(S*h-16*D*z);spare=B*(S+abs(z))
            low+=max(0,c-spare)**2
            high+=(c+spare)**2
        return low,high
    a,b=risk(orig)
    if b*100<=nmin:return 'PASS',orig
    if a*100<=nmax:return 'HOLD',None
    new=[]
    for h in H:
        l=L.cast(h-B,16*(hi if h>=B else lo))
        u=L.cast(h+B,16*(lo if h>=-B else hi))
        if l!=u:return 'MISS',None
        new.append(l)
    return 'MISS',new if risk(new)[1]*40000<=nmin else None

class Scan:
    def __init__(self,tables,material):
        keys,self.m,codes,vs=material
        self.n=sum(self.m);self.tab=tables;self.p=len(codes)
        self.w=(16*self.n*tables.bound).bit_length()+1
        need(self.w<=105 and (len(vs),len(keys))==(len(self.m)-self.p,len(self.m)),'packing')
        self.limit=1<<(self.w-1)
        self.A=[];self.B=[]
        for a,b in keys:
            self.A.append(a)
            self.B.append(tuple((j,t,j+(61 if t<0 else 0),abs(t)*(1+(abs(t)==4))) for j,t in enumerate(b) if t))
        self.fix=[(2*i+1,(c-1)%64,1 if c<=64 else -1) for i,c in enumerate(codes) if c]
        self.vs=[L.pack(v,self.w) for v in vs]
        self.mass=[(i,m) for i,m in enumerate(self.m) if m!=1]
    def total(self,w,positive=False):
        # w is a private list. Apply all multiplicities before taking pair differences.
        for i,m in self.mass:w[i]*=m
        a=sum(w)
        need(a>0 and 16*(a if positive else sum(map(abs,w)))<self.limit,'scalar lane')
        if self.p:
            val=sum((x-y)*v for x,y,v in zip(w[::2],w[1::2],self.vs,strict=True))
        else:val=sum(x*v for x,v in zip(w,self.vs,strict=True))
        h=L.unpack(val,64,self.w)
        for i,j,s in self.fix:h[j]+=s*w[i]
        return a,h
    def ask(self,qs):
        previous=None
        for key,u,d in qs:
            t,g=key[-2:]
            need((len(u),len(d))==(3,61) and all(type(i) is int for i in (*u,*d,t,g)) and
                t in (1,2) and g in (0,1,2,4,8,16) and sum(map(abs,u))<=4*t and max(map(abs,d))<=4,'question')
            signature=t,tuple(u),tuple(d)
            if signature!=previous:
                x,y,z=u
                major=[x*a+y*b+z*c for a,b,c in self.A]
                minor=[sum(d[j]*v for j,v,_,_ in row) for row in self.B]
                core=[self.tab.core[t][a+32*t] for a in major]
                aux=[self.tab.aux[t][a+32*t] for a in major]
                previous=signature
            P=[self.tab.grid[768+8*x+g*y] for x,y in zip(major,minor,strict=True)]
            D,h=self.total(P,True)
            if g:
                tang=self.tab.tang
                rot=[tang[64+g*v] for v in d]+[tang[64-g*v] for v in d]
                q=[a+b*((g*f<<15)+sum(rot[j]*v for _,_,j,v in row))
                   for a,b,f,row in zip(core,aux,minor,self.B,strict=True)]
            else:q=core.copy()
            M,Q=self.total(q)
            original=[L.cast(z,16*M) for z in Q]
            status,output=decide(original,h,D,self.n)
            yield [key,L.payload(original),status,None if output is None else L.payload(output)]

def setup(rows,method,tables):
    if method=='direct':
        F.verify_rows(rows)
        data=([(a,b) for a,b,v,m in rows],[m for a,b,v,m in rows],b'',[v for a,b,v,m in rows])
        packet=None
    else:
        need(method in ('ordinary','weighted'),'method')
        packet=F.encode(rows,False) if method=='ordinary' else encode(rows)
        data=decode(*packet)
    return Scan(tables,data),packet

if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('python3 -IBS scan.py BASE INPUT.json direct|ordinary|weighted')
    init(Path(sys.argv[1]).resolve());doc=L.parse(Path(sys.argv[2]))
    rs,qs=L.inputs(doc)
    st,packet=setup(rs,sys.argv[3],F.Tables(L.coeffs(L.ROOT/'sources')))
    if packet:need(decode(*packet,restore=True)==rs,'input reconstruction')
    print(json.dumps(dict(input_sha256=L.phash(doc),method=sys.argv[3],pairs=st.p,results=list(st.ask(qs))),sort_keys=True))
