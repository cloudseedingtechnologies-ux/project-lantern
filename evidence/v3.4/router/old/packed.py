"""Exact append-only summaries and a fixed-stride flat binary tree. No query information."""
from struct import Struct
from hashlib import sha256
from functools import lru_cache
ROW=Struct('<5h')
PAGE=128
NODE=512
METHODS=('A','B','C')
def need(flag,why):
    if not flag:raise ValueError(why)
def wire(rows):
    need(0<len(rows)<=1<<20 and len(rows)%PAGE==0,'length')
    def pack(r):
        need(len(r)==5 and all(type(x)==int and -128<=x<=128 for x in r),'fixed point')
        return ROW.pack(*r)
    return b''.join(map(pack,rows))
def grid(m):
    need(m in (6,7),'degree')
    return tuple(16*(2*j-m) for j in range(m+1))
def plan(a,m):
    grid(m)
    if a=='A2':return plan('A',m)*2
    if a=='A':return [2]*10+[8]*21
    if a=='B':return [8]*25+[12]*(5*(m-2))
    if a=='C':return ([4]*6+[5]*4+[4]+[2]*8)*(m+1)
    raise ValueError('method')
def encode(vals,layout):
    raw=b''.join(x.to_bytes(w,'little',signed=True) for x,w in zip(vals,layout,strict=True))
    need(len(raw)<=NODE,'node overflow')
    return raw.ljust(NODE,b'\x00')
def decode(raw,layout):
    need(len(raw)==NODE,'truncated node')
    out=[];p=0
    for w in layout:
        out.append(int.from_bytes(raw[p:p+w],'little',signed=True));p+=w
    need(not any(raw[p:]),'padding')
    return out
def leaf(rows,a,m):
    if a=='A2':
        def sub(rs):
            return leaf(rs,'A',m) if rs else [129]*5+[-129]*5+[0]*21
        return sub([r for r in rows if r[0]<0])+sub([r for r in rows if r[0]>=0])
    if a=='A':
        cols=list(zip(*rows))
        # coordinate extrema, n, k, kk, v, kv, vv diagonals, six off-diagonals
        kk=cols[0]
        return ([min(x)for x in cols]+[max(x)for x in cols]+[len(rows),sum(kk),sum(k*k for k in kk)]
                +[sum(x)for x in cols[1:]]+[sum(k*t for k,t in zip(kk,x))for x in cols[1:]]
                +[sum(t*t for t in x)for x in cols[1:]]
                +[sum(t*u for t,u in zip(cols[i],cols[j]))for i in range(1,5) for j in range(i+1,5)])
    g=grid(m)
    if a=='B':
        v=[0]*(5*(m+3))
        for k,*vs in rows:
            prod=1
            col=(1,*vs)
            for j,t in enumerate(g):
                for i,x in enumerate(col):v[5*j+i]+=prod*x
                prod*=k-t
            for i,x in enumerate(col):
                y=prod*x;v[5*(m+1)+i+5*(y<0)]+=abs(y)
        return v
    need(a=='C','method')
    v=([0]*11+[129]*4+[-129]*4)*(m+1)
    for k,*vs in rows:
        j=min(m,max(0,(k-g[0]+16)//32));b=19*j;d=k-g[j]
        for i,x in enumerate((1,*vs)):
            v[b+i]+=x;v[b+5+i]+=d*x
        v[b+10]+=d*d
        for i,x in enumerate(vs):
            v[b+11+i]=min(v[b+11+i],x);v[b+15+i]=max(v[b+15+i],x)
    return v
def merge(a,l,r):
    if a=='A2':return merge('A',l[:31],r[:31])+merge('A',l[31:],r[31:])
    v=[]
    for i,(x,y) in enumerate(zip(l,r,strict=True)):
        if (a=='A' and i<5) or (a=='C' and 11<=i%19<15):v.append(min(x,y))
        elif (a=='A' and i<10) or (a=='C' and 15<=i%19):v.append(max(x,y))
        else:v.append(x+y)
    return v
def build(raw,a,m):
    # Heap slots 1..2P-1, implicit topology. Append a complete page then merge equal peaks.
    p,r=divmod(len(raw),ROW.size*PAGE)
    need(not r and 1<=p<=8192 and p&(p-1)==0,'power of two pages')
    layout=plan(a,m)
    data=bytearray((2*p-1)*NODE)
    def put(j,v):data[(j-1)*NODE:j*NODE]=encode(v,layout)
    for i in range(p):
        j=i+p
        slot=PAGE*ROW.size
        v=leaf(list(ROW.iter_unpack(raw[i*slot:(i+1)*slot])),a,m)
        put(j,v)
        while j>1 and j&1:
            x=decode(data[(j-2)*NODE:(j-1)*NODE],layout)
            v=merge(a,x,v);j//=2;put(j,v)
    return bytes(data)
def check_tree(raw,a,m,buf):
    # Independent partitioning of physical rows, also checks every serialized node.
    layout=plan(a,m);p=len(raw)//(PAGE*ROW.size)
    need(len(buf)==(2*p-1)*NODE,'length')
    for j in range(1,2*p):
        span=len(raw)>>(j.bit_length()-1)
        t=(j-(1<<(j.bit_length()-1)))*span
        master=leaf(list(ROW.iter_unpack(raw[t:t+span])),a,m)
        need(decode(buf[(j-1)*NODE:j*NODE],layout)==master,'merge equivalence')
def digest(blob):return sha256(blob).hexdigest()
