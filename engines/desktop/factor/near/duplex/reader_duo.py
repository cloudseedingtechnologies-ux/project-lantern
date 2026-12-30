"""Paired-address and sign-local sealed summaries. No votes at construction."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
N=H.parent
sys.path.insert(0,str(N/'refill'))
import refill as f
from refill import mirror,slim,need,meter,CODE,TICKS,B,Q,MASK
from slim import port
LABELS=('Duplex498','Sign498')

def walk(a):
    """Positive magnitude only. Include all 256 transitions, even at empty keys."""
    c=a>>328;d=a&MASK
    h,l=B,0
    out=[(h,l)]
    for _ in range(256):
        w=h*c+((h*d+l*c+((l*d)>>328))>>328)
        h=w>>328;l=w&MASK
        out.append((h,l))
    return out

def signed(x,d,hi,lo):
    v=x<<312
    k=v//d
    r=v-(((k*hi)<<328)+k*lo)
    y=(k<<312)+((r<<312)//d)
    need(v.bit_length()<=1023 and k.bit_length()<=511 and 0<=r<d and
         (r<<312).bit_length()<=1023 and abs(y)<17<<498,'division')
    return y

def heavy(g,weights,sgn):
    d0=x0=y0=z0=w0=d1=x1=y1=z1=w1=0
    for key,(c,x,y,z,w) in g:
        a,b=weights[128+sgn*key]
        d0+=a*c;x0+=a*x;y0+=a*y;z0+=a*z;w0+=a*w
        d1+=b*c;x1+=b*x;y1+=b*y;z1+=b*z;w1+=b*w
    d=(d0<<328)+d1
    hi,lo=d>>328,d&MASK
    need(0<hi.bit_length()<=511,'denominator')
    return tuple(signed((a<<328)+b,d,hi,lo) for a,b in ((x0,x1),(y0,y1),(z0,z1),(w0,w1)))

def fixed(xs):
    return b''.join(x.to_bytes(63,'little',signed=True) for x in xs)

def seal(raw,table,kind):
    need(kind in LABELS and len(table)==69649,'build')
    g=mirror.grouped(raw)
    mask=sum(1<<i for i in range(4) if not any(t[i+1]for k,t in g))
    flags,plain,hard=mirror.paired(g,mask,table)
    wide={q:None for q,d,v in hard}
    for mag in sorted({abs(q)for q in wide}):
        j=f.loc+(mag-1)*83
        weights=walk(int.from_bytes(table[j:j+83],'little'))
        for s in (-1,1):
            if s*mag in wide:wide[s*mag]=fixed(heavy(g,weights,s))
        del weights
    blob=bytearray(15872)
    if kind=='Duplex498':
        vals={q:fixed(tuple((v[i]<<228)//d for i in range(4)))for q,d,v in plain}
        vals.update(wide)
        for q in TICKS:
            j=(abs(q)-1)*512+256*(q>0)
            blob[j:j+254]=bytes((mask,int(q in wide)))+vals[q]
    else:
        active=[i for i in range(4) if not mask>>i&1]
        stride=(18*len(active)+7)//8
        vals={q:sum(port.encode(v[i],d)<<(18*j) for j,i in enumerate(active)).to_bytes(stride,'little')
              for q,d,v in plain}
        negative=sum(q<0 for q in wide)//2
        later=1024
        for sign in (-1,1):
            base=0 if sign<0 else 512
            one=[q for q in sorted(wide,key=abs) if sign*q>0]
            bits=sum(1<<(abs(q)-1)for q in one)
            data=bytes((mask,negative))+bits.to_bytes(2,'little')
            data+=b''.join(vals[sign*m]for m in range(1,17)if sign*m in vals)
            if one:data+=wide[one[0]]
            need(len(data)<=391,'root')
            blob[base:base+len(data)]=data
            for j,q in enumerate(one[1:]):
                off=later+512*(j//2)+252*(j%2)
                blob[off:off+252]=wide[q]
            later+=512*(len(one)//2)
        need(later<=18*512,'overflow')
    need(len(blob)==15872,'tree')
    return bytes(blob)

def read(tree,table,q,kind,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(table)==69649 and kind in LABELS,'packet')
    m=meter.Meter(cap,table);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];why=None;calls=0;visits=[]
    def page(i):
        visits.append(i)
        return tree[(i-1)*512:i*512]
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=visits,opens=[],table_bytes=0)
    try:
        if kind=='Duplex498':
            buf=page(abs(q))
            pos=256*(q>0)
            mask,mark=buf[pos:pos+2]
            start=pos+2
        else:
            buf=page(1+(q>0))
            mask,neg=buf[:2]
            bits=int.from_bytes(buf[2:4],'little')
            idx=abs(q)-1;mark=bits>>idx&1
            before=(bits&((1<<idx)-1)).bit_count()
            stride=(18*(4-mask.bit_count())+7)//8
            if mark and before:
                buf=page(3+(neg if q>0 else 0)+(before-1)//2)
                start=252*((before-1)%2)
            elif mark:start=4+stride*(16-bits.bit_count())
            else:
                off=4+stride*(idx-before)
                v=int.from_bytes(buf[off:off+stride],'little')
                h=0;xs=[0]*4
                for i in range(4):
                    if mask>>i&1:continue
                    code=v&262143;v>>=18
                    shift=(code>>10)&127
                    h=op('max',h,shift)
                    z=op('LShift',op('BitAnd',code,1023),shift)
                    if op('GtE',code,131072):z=op('USub',z)
                    xs[i]=z
                r=op('LShift',2,h);F=3
        need(0<=mask<=15 and mark in (0,1),'header')
        if mark or kind=='Duplex498':
            xs=tuple(int.from_bytes(buf[j:j+63],'little',signed=True)for j in range(start,start+252,63))
            F=498 if mark else 102
            r=2
        action='marked'if mark else'ordinary'
        calls=1
        words,ok,terms=fun.positive(xs,F,r,mask)
        traces.append(dict(action=action,centers=tuple(xs),radius=r,fraction=F,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES',action,words)
        need(mask!=15,'zero')
        no=fun.negative(terms,F,r)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE',action)if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
