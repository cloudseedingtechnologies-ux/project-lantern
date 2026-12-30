"""Read inert archived CPU transcripts, reconstruct inputs and exact reference intervals."""
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
import struct, hashlib, zlib, math

def need(cond, message):
    if not cond:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def frame(b):
    return len(b).to_bytes(4, 'little') + b

def octets(s, n):
    b=bytes.fromhex(s)
    need(len(b)==n and b.hex()==s, 'byte word')
    return b

MODES=('FP64','FP32','BF16')
ROUTES=('fast','tier1a','tier1b','refused')
def inputs(b):
    """Preserve all rows. An empty terminal packet has a literal trailing blank."""
    d={}
    for line in b.splitlines(keepends=True):
        t=line.decode('ascii').removesuffix('\n').split(' ')
        if t[0]=='I':
            need(len(t)==6 and t[1] not in d,'fixture name')
            s=d[t[1]]={'n':int(t[2]), 'pages':int(t[3]), 'sinks':int(t[4]), 'q':octets(t[5],256), 'p':[], 'r':{}}
        elif t[0]=='P':
            need(len(t)==4 and int(t[1])==len(s['p']) and not s['r'],'packet order')
            s['p'].append(octets(t[3],int(t[2])))
        elif t[0]=='R':
            need(len(t)==12 and t[1] in ('0','1','2') and t[2] in ('0','1'),'setting')
            k=(MODES[int(t[1])],t[2]=='1')
            need(k not in s['r'],'duplicate call')
            n=int(t[4])
            need(n in range(4) and t[3]==str(int(n!=3)) and (k[1] or n in (0,3)),'status')
            need(t[5:9]==[str(int(n==i)) for i in range(4)],'route')
            y=z=None
            if n==3:
                need(t[10:]==['-','-'],'declined result')
            else:
                y,z=(octets(v,512) for v in t[10:])
            s['r'][k]={'route':ROUTES[n], 'nominal':y, 'final':z, 'budget':octets(t[9],48), 'sha':sha(line)}
        elif t[0]!='W':
            raise ValueError('unknown transcript row')
    need(all(set(x['r'])=={(m,f) for m in MODES for f in (True,False)} for x in d.values()),'missing call')
    return d

@lru_cache(512)
def units(w):
    """Independent exact dyadic widening in 2^-133 units."""
    f=struct.unpack('>f',(w<<16).to_bytes(4,'big'))[0]
    n,d=f.as_integer_ratio()
    need((1<<133)%d==0,'BF16 exponent')
    return (n<<133)//d

def exceptions(b,start,size):
    pairs=[struct.unpack_from('<HB',b,start+3*k) for k in range(size)]
    need(len(dict(pairs))==size and all(0<=i<8192 and 0<x<16 for i,x in pairs),'exceptions')
    return dict(pairs)

def cold(page):
    h,k,*v=page
    need(len(h)==832 and zlib.crc32(h[:-4])==int.from_bytes(h[-4:],'little'),'header checksum')
    need(struct.unpack_from('<6I',h,2)==tuple(map(zlib.crc32,page[1:])),'page checksums')
    if len(k)!=16384:
        need(len(k)==12352 and k[1]<=20 and k[0]<255,'packed K')
        ex=exceptions(k,2,k[1])
        out=[]
        for i,s in enumerate(k[64:8256]):
            delta=(k[8256+i//2]>>(4*(i%2)))%16 + 16*ex.get(i,0)
            need(delta<=k[0],'K exponent')
            out.append(((s>>7)<<15)|((k[0]-delta)<<7)|(s%128))
        k=struct.pack('<8192H',*out)
    full=h[1]==255
    need(h[0]<255 and (full or h[1]<=8) and list(map(len,v))==[4096,2048,2048,4096,4096 if full else 0],'V layout')
    ex={} if full else exceptions(h,786,h[1])
    allbits=b''.join(v)
    planes=[allbits[i:i+1024] for i in range(0,len(allbits),1024)]
    words=[]
    for j in range(8192):
        col,bit=divmod(j,8)
        w=ex.get(j,0)
        for i,seq in enumerate(planes):
            if seq[col]&(0x80>>bit):
                w+=1<<(15-i)
        diff=(w&15)*16+((w>>8)&8)+((w>>12)&7)
        need(diff<=h[0],'V exponent')
        words.append((w&32768)|((h[0]-diff)<<7)|((w>>4)&127))
    for c,mean in enumerate(struct.unpack_from('<64d',h,26)):
        need(F(sum(map(units,words[c::64])),1<<140)==F(mean),'mean')
    return k,struct.pack('<8192H',*words)

def physical(s):
    n,pages,sinks,q,p=s['n'],s['pages'],s['sinks'],s['q'],s['p']
    hot=n-128*pages
    need(4==sinks<=hot and 1<=pages<=511 and len(p) in (8,9),'shape')
    need(not any(q[0::4]+q[1::4]) and len(p[0])==256*hot,'query and hot')
    if len(p)==9:
        need(len(p[8])==174 and zlib.crc32(p[8][:-4])==int.from_bytes(p[8][-4:],'little'),'trailer')
    qb=b''.join(q[k+2:k+4] for k in range(0,len(q),4))
    hk,hv=p[0][:128*hot],p[0][128*hot:]
    ck,cv=cold(p[1:8])
    coldseq=b''.join(map(frame,p[1:8]))
    trailer=b''.join(map(frame,p[8:]))
    compact=frame(p[0])+coldseq+trailer
    expanded=frame(p[0])+coldseq*pages+trailer
    # Full historical logical order = sink rows, cold pages, remaining hot rows.
    stored=hashlib.sha256(qb)
    for a,b in ((hk,ck),(hv,cv)):
        stored.update(a[:sinks*128])
        stored.update(b*pages)
        stored.update(a[sinks*128:])
    # Compute exact score groups, retaining all 64 signed values.
    byscore=defaultdict(lambda:[0,[0]*64])
    sparse_q=[(i,units(w)) for i,w in enumerate(struct.unpack('<64H',qb)) if units(w)]
    for a,b,mult in ((hk,hv,1),(ck,cv,pages)):
        for key,vec in zip(struct.iter_unpack('<64H',a),struct.iter_unpack('<64H',b),strict=True):
            g=byscore[sum(units(key[i])*w for i,w in sparse_q)]
            g[0]+=mult
            for j,t in enumerate(vec):
                g[1][j]+=units(t)*mult
    need(sum(x[0] for x in byscore.values())==n,'tokens')
    facts=dict(tokens=n,pages=pages,sinks=sinks,hot=hot,parts=[[i,len(v),sha(v)] for i,v in enumerate(p)],
               query_fp32_sha256=sha(q),query_bf16_sha256=sha(qb),stored_bf16_sha256=stored.hexdigest(),
               expanded_wire_with_query_sha256=sha(frame(q)+expanded),
               observed_frames_with_query_sha256=sha(frame(q)+compact),
               repeated_page_model=pages>1,framed_wire_sha256=sha(compact),expanded_without_query=sha(expanded),
               cold_page_sha256=sha(coldseq))
    return facts,byscore

def target(byscore):
    need(all(not any(v[1:]) for _,v in byscore.values()),'reference axis check')
    means={F(v[0],n<<133) for n,v in byscore.values()}
    if len(means)==1:
        t=means.pop()
        return t,t,dict(method='equal means')
    a,b=sorted(byscore)
    nc,u=byscore[a]
    m,v=byscore[b]
    need(nc==1 and u[0]>0 and v[0]==0,'single positive tail')
    gap=F(b-a,1<<266)
    amp=F(u[0],1<<133)
    # Independent of the prior 168-step 1-x inequality. Upper-bound the remainder of
    # exp(x) by a geometric series, then square outward exactly ten times.
    x=gap/1024
    need(0<x<1,'exp domain')
    term=total=F(1)
    for j in range(1,53):
        term*=x/j
        total+=term
    high=total+(term*x/53)/(1-x/54)
    scale=1<<384
    lo,hi=math.floor(scale*total),math.ceil(scale*high)
    for _ in range(10):
        lo,hi=lo**2//scale,(hi**2+scale-1)//scale
    lower,upper=amp*scale/(scale+m*hi),amp*scale/(scale+m*lo)
    need(0<lower<=upper and (upper-lower)*(1<<200)<lower,'tail width')
    return lower,upper,dict(method='exp(g/1024), degree 52, geometric upper tail, ten outward squares',gap=str(gap),amplitude=str(amp),background=m)

def floats(raw):
    return tuple(map(F,struct.unpack('<64d',raw)))

def narrow(raw,mode):
    v=struct.unpack('<64d',raw)
    need(all(math.isfinite(y) for y in v),'finite vector')
    if mode=='FP64':return raw
    b=struct.pack('<64f',*v)
    need(struct.pack('<64d',*struct.unpack('<64f',b))==raw,'format roundtrip')
    if mode=='FP32':return b
    need(mode=='BF16' and not any(b[0::4]+b[1::4]),'BF16 format')
    return b''.join(b[j+2:j+4] for j in range(0,len(b),4))

def accuracy(zraw,interval):
    if zraw is None:return 'R'
    lo,hi=interval
    z=floats(zraw)
    perpendicular=sum(x*x for x in z[1:])
    def residual(t):return 100*((z[0]-t)**2+perpendicular)-t*t
    # The quadratic is convex. The maximum is at an endpoint, the minimum at
    # the projection of the vertex onto the interval.
    if max(residual(lo),residual(hi))<=0:return 'A'
    x=max(lo,min(hi,100*z[0]/99))
    if residual(x)>0:return 'W'
    return 'H'

def evidence(r,iv):
    if r['final'] is None:return 'no delivery'
    y,z=map(floats,(r['nominal'],r['final']))
    b=list(map(F,struct.unpack('<6d',r['budget'])))
    need(min(b)>=0,'budget sign')
    d0=sum(t*t for t in y[1:])
    def squared(x):return (y[0]-x)**2+d0
    if max(map(squared,iv))<=b[5]**2:
        proxy='PASS'
    elif squared(max(iv[0],min(iv[1],y[0])))>b[5]**2:
        proxy='FAIL'
    else:proxy='HOLD'
    return {'proxy':proxy,'pre_sum':sum(b[:4])<=b[5],
            'output_charge':sum((u-v)**2 for u,v in zip(y,z,strict=True))<=b[4]**2}
