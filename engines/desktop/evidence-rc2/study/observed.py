"""Independent reader of captured BF16 words and progressive values at the used levels."""
from arithmetic import F,need,bf,rn,doubles,fast_pass_tail
from functools import lru_cache
from collections import Counter
import hashlib,struct,zlib

def sha(b):return hashlib.sha256(b).hexdigest()
def hx(b):
    x=bytes.fromhex(b.decode('ascii'))
    need(x.hex().encode()==b,'canonical hex')
    return x
def rows(f,i):
    header=f.readline().split()
    need(len(header)==4 and header[:2]==[b'I',str(i).encode()],'input')
    q,src=map(hx,header[2:])
    need(len(src)==33920 and q==b''.join(b'\0\0'+src[j:j+2] for j in range(0,128,2)),'query')
    packets=[]
    for j in range(8):
        tag,k,n,size,body=f.readline().split()
        x=b'' if body==b'-' and size==b'0' else hx(body)
        need((tag,int(k),int(n),int(size))==(b'P',i,j,len(x)),'framing')
        packets.append(x)
    wire=b''.join(struct.pack('<I',len(p))+p for p in packets)
    need(len(packets[0])==1024 and len(packets[1])==832,'hot/header')
    need(zlib.crc32(packets[1][:828])==int.from_bytes(packets[1][828:],'little'),'metadata CRC')
    need(struct.unpack_from('<6I',packets[1],2)==tuple(zlib.crc32(p) for p in packets[2:]),'wire CRC')
    need(src[128:640]+src[17024:17536]==packets[0],'hot keys or values')
    actual=[f.readline() for _ in range(6)]
    w=f.readline().split()
    need(w[:3]==[b'W',str(i).encode(),b'0'] and len(w)==5,'fast helper')
    # Keep binding the transcript, but do not use ANY basis value in our arithmetic.
    for j in (0,64,128):need(f.readline().startswith(f'U {i} {j} '.encode()),'record count')
    return src,packets,sha(q),sha(wire),actual,w

@lru_cache(64)
def geometry(src):
    w=struct.unpack('<16960H',src)
    q=[(k,bf(t)) for k,t in enumerate(w[:64]) if t&0x7fff]
    dots=[sum((x*bf(w[64*(j+1)+k]) for k,x in q),F(0)) for j in range(132)]
    hi=max(dots)
    gaps=tuple(hi-x for x in dots)
    v=w[64*133:]
    axes={j%64 for j,t in enumerate(v) if t&0x7fff}
    if not axes:return gaps,None,()
    need(len(axes)==1,'V support')
    axis=next(iter(axes))
    vs=tuple(bf(t) for t in v[axis::64])
    need(len(vs)==132 and all(abs(t)==1 for t in vs),'tier values')
    return gaps,axis,vs

@lru_cache(64)
def progressive(h,p,bits):
    need(bits in (0,4),'unexpected tier refinement')
    mean=doubles(h[26:538])
    if bits==0:return mean*128
    need(len(p)==4096,'first four bit planes')
    lut=doubles(h[538:666])
    def nib(j):
        return sum(((p[1024*k+j//8]>>(7-j%8))&1)<<(3-k) for k in range(4))
    dv=[lut[nib(j)] for j in range(8192)]
    result=[None]*8192
    for c in range(64):
        total=F(0)
        for t in dv[c::64]:total=rn(total+t)
        u=rn(total/128)
        result[c::64]=[rn(mean[c]+rn(t-u)) for t in dv[c::64]]
    return tuple(result)

@lru_cache(64)
def check_progress(vbytes,h,p,bits):
    need(len(vbytes)==16384,'cold V')
    actual=tuple(map(bf,struct.unpack('<8192H',vbytes)))
    need(progressive(h,p,bits)==actual,'a progressive coordinate differs from stored V')
    return True

def fast_channel(gaps,helper):
    # The 36 passing fast rows all have zero values and one exact small tail mass.
    positions=[j for j,g in enumerate(gaps) if g]
    need(len(positions)==1,'fast shape')
    t=positions[0];e=fast_pass_tail(gaps[t])
    es=[F(1)]*132;es[t]=e
    s=F(0)
    for x in es:s=rn(s+x)
    need(s==131,'fast ordered sum')
    calc=tuple(rn(x/s) for x in es)
    seen=doubles(hx(helper[3]))
    need(seen==calc and len(seen)==132,'fast public centers')
    need(sum(seen)==1-F(45,1<<60)+F(12164462628543,1<<1073),'fast closed form')
    return sum(seen)
