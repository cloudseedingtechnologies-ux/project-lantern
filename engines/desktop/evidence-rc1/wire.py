"""Validate original raw observations and decode the wire independently of 397/402."""
import struct,zlib,math
from functools import lru_cache
from fractions import Fraction as F
from reference import need,sha,tensor,query32,ROUTES,MODES,axis,order
from crosscheck import audit,val
def u16(v):return struct.unpack('<'+'H'*(len(v)//2),v)
def db(b,n):
    a=struct.unpack('<%dd'%n,b)
    need(all(map(math.isfinite,a)),'finite doubles')
    return a
@lru_cache(32768)
def dyadic(x):return F(x)
@lru_cache(2048)
def doubles(b,n):
    return tuple(map(dyadic,db(b,n)))
def hx(b):
    if b=='-':return b''
    raw=bytes.fromhex(b)
    need(raw.hex()==b,'hex syntax')
    return raw
def frame(packets):
    return b''.join(struct.pack('<I',len(p))+p for p in packets)
@lru_cache(160)
def cold_key(page):
    if len(page)==16384:return page
    need(len(page)==12352 and page[0]!=255 and page[1]<=20,'key page')
    more={};top=page[0]
    for off in range(page[1]):
        j,e=struct.unpack_from('<HB',page,2+3*off)
        need(j<8192 and j not in more and 0<e<16,'K exceptions')
        more[j]=e*16
    w=[]
    for j,x in enumerate(page[64:8256]):
        nib=(page[8256+j//2]>>(4*(j%2)))&15
        e=top-nib-more.get(j,0)
        need(0<=e<=254,'key exponent')
        w.append((x&128)<<8 | e<<7 | x&127)
    return struct.pack('<8192H',*w)
@lru_cache(200)
def values(hdr,planes):
    top,ne=hdr[:2]
    need(top<255 and (ne==255 or ne<=8),'V header')
    need(tuple(map(len,planes))==(4096,2048,2048,4096,4096 if ne==255 else 0),'V plane order')
    words=[0]*8192
    for k,block in enumerate(b''.join(planes)):
        if block:
            for b in range(8):
                if block&(128>>b):words[(k%1024)*8+b]|=1<<(15-k//1024)
    seen=set()
    if ne!=255:
        for k in range(ne):
            j,x=struct.unpack_from('<HB',hdr,786+3*k)
            need(j<8192 and j not in seen and 0<x<16,'V exceptions')
            words[j]|=x
            seen.add(j)
    vv=[]
    for w in words:
        e=top-(((w>>12)&7)|((w>>8)&8)|((w&15)<<4))
        need(0<=e<255,'V exponent')
        vv.append((w&32768)|(e<<7)|((w>>4)&127))
    actual=struct.pack('<8192H',*vv)
    avg=db(hdr[26:538],64)
    table=db(hdr[538:666],16)
    caps=db(hdr[666:786],15)
    need(all(t>=0 for t in caps),'header caps')
    source=[val(t) for t in vv]
    for c in range(64):
        need(sum((x for x in source[c::64] if x),F(0))/128==avg[c],'cold column mean')
    return actual,tuple(words),avg,table
def checkwire(s,raw,q,packets):
    need(len(packets)==8 and len(packets[0])==1024,'4 sink tokens, no trailer')
    hot,hdr,k,*planes=packets
    need(len(hdr)==832 and zlib.crc32(hdr[:828])==struct.unpack_from('<I',hdr,828)[0],'header CRC')
    need(tuple(map(zlib.crc32,packets[2:]))==struct.unpack_from('<6I',hdr,2),'part CRCs')
    need(raw==tensor(s) and q==query32(raw),'source words or query')
    need(raw[128:]==hot[:512]+cold_key(k)+hot[512:]+values(hdr,tuple(planes))[0],'stored BF16/order')
    return audit(s,raw)
@lru_cache(384)
def decoded(hdr,planes,c,bits):
    # Reproduce the specified 397 scalar binary64 sequence only for V(s).
    # This diagnostic never changes the exact real stored-KV reference.
    actual,words,mean,lut=values(hdr,planes)
    if bits==0:
        need(not any(mean[:c]+mean[c+1:]),'off-axis mean')
        return (F(mean[c]),)*128
    if bits==16 or (bits==12 and hdr[1]!=255):
        v=u16(actual)
        need(all(not w or i%64==c for i,w in enumerate(v)),'off-axis V')
        return tuple(val(w) for w in v[c::64])
    need(bits in (4,6,8,12),'page level')
    def narrow(w):
        if bits==4:return lut[w>>12]
        a=w&((65535<<(16-bits))&65535)
        if hdr[1]!=255:a|=w&15
        e=hdr[0]-(((a>>12)&7)|((a>>8)&8)|((a&15)<<4))
        frac=((a>>4)&127)+(1<<(11-bits) if bits<12 else 0)
        return float(val((a&32768)|((e&255)<<7)|frac))
    vals=[narrow(w) for w in words]
    for j in range(64):
        vs=vals[j::64]
        total=0.
        for x in vs:total+=x
        out=[mean[j]+(x-total/128.) for x in vs]
        if j!=c:need(not any(out),'off-axis V(s)')
        else:active=tuple(map(F,out))
    return active
def parse_row(b,i,m,fb,packets):
    tok=b.decode('ascii').rstrip('\n').split(' ')
    need(len(tok)==21 and tok[0]=='R' and tuple(map(int,tok[1:4]))==(i,MODES.index(m),int(fb)),'row identity')
    ok,st,*other=list(map(int,tok[4:16]))
    counts=other[:4];first,last,box,gram,calls,bytes_=other[4:]
    mask,budget,cert,y,z=map(hx,tok[16:])
    need(ok in (0,1) and gram==0 and box in (0,1),'API flags')
    need(st in (0,1,2,3) and (st!=3)==bool(ok) and counts==[int(st==k) for k in range(4)],'status')
    need(fb or st in (0,3),'unexpected fallback')
    need(first in [0,4,6,8,12,16],'first level')
    need(last in [0,4,6,8,12,16] if ok else last==-1,'final level')
    level=[0,4,6,8,12,16].index(last if ok else 16)
    n=3+level-int(level==5 and packets[1][1]!=255)
    need(mask==bytes([1]*n+[0]*(8-n)) and calls==n and bytes_==sum(map(len,packets[:n])),'fetch bitmap and sizes')
    need(len(budget)==48 and len(cert)==8*ok and len(y)==len(z)==512*ok,'vectors/absent refusal')
    r=doubles(budget,6)
    need(min(r)>=0 and (not ok or doubles(cert,1)[0]==r[2]),'budget signs or progressive component')
    return dict(index=i,mode=m,fallback=fb,ok=bool(ok),status=st,first_bits=first,final_bits=last,
                box01=bool(box),fetch_mask=mask.hex(),byte_count=bytes_,raw_sha256=sha(b),
                y=doubles(y,64) if ok else (),z=doubles(z,64) if ok else (),budget=r,
                z_raw=z.hex(),y_raw=y.hex(),budget_raw=budget.hex())
def group(raw,i,s):
    parts=[]
    def fetch(tag,suffix=None):
        b=raw.readline()
        parts.append(b)
        t=b.decode('ascii').rstrip('\n').split(' ')
        need(b.endswith(b'\n') and t[:2]==[tag,str(i)] and (suffix is None or t[2]==str(suffix)),'record order')
        return t
    rec=fetch('I');need(len(rec)==4,'input fields')
    q,words=map(hx,rec[2:])
    p=[]
    for j in range(8):
        t=fetch('P',j)
        need(len(t)==5,'packet fields')
        u=hx(t[4]);need(len(u)==int(t[3]),'packet length')
        p.append(u)
    gap,vs=checkwire(s,words,q,p)
    rr=[]
    for m,f in ROUTES:
        b=raw.readline()
        rr.append(parse_row(b,i,m,f,p))
        parts.append(b)
    w=fetch('W')
    need(len(w)==5 and w[2]=='0','nonuniform softmax')
    mu,rho=[doubles(hx(k),132) for k in w[3:]]
    need(min(mu)>=0 and max(mu)<=1 and min(rho)>=0,'fast weight types')
    unit=[]
    for j in (0,64,128):
        u=fetch('U',j)
        need(len(u)==8 and u[3]=='1','basis query')
        a,b=[doubles(hx(v),64) for v in u[4:6]]
        need(a==b and all(doubles(hx(h),1)[0]>=0 for h in u[6:]),'basis output')
        unit.extend(a)
    need(not any(unit[132:]),'basis pad')
    return dict(parts=parts,wire=p,original=words,q=q,gaps=gap,vectors=vs,rows=rr,mu=mu,rho=rho,unit=unit[:132])
def evidence(g):
    return dict(raw_sha256=sha(b''.join(g['parts'])),stored_sha256=sha(g['original']),
                packet_sha256=[sha(p) for p in g['wire']],packet_lengths=list(map(len,g['wire'])),
                wire_sha256=sha(frame(g['wire'])),query_sha256=sha(g['q']),
                helpers_sha256=sha(b''.join(g['parts'][-4:])),row_sha256=[r['raw_sha256'] for r in g['rows']])
