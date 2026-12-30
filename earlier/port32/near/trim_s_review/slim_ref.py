"""Offline inverse of the Trim32S packet. No producer implementation is imported."""
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path=Path(__file__).resolve().parents[1]/"trim_safety"/"trim_ref.py"
_spec=spec_from_file_location("_slim_trim",_path)
_trim=module_from_spec(_spec)
_spec.loader.exec_module(_trim)
_scalar=_trim._scalar
_lens=_trim._lens
_Q=_trim._queries
_check=_trim._check
_signed=_trim._signed
vote=_trim.vote
__all__=("layout","original","verify_rom","vote","guard","unpaired")


@lru_cache(maxsize=2)
def _table(data):
    if any(data[65280:69410]):
        _trim.verify_rom(data)
        return data
    # Reconstruct the original integer floors from exact sums and differences.
    positives=sorted({q*k for q in range(1,17) for k in range(1,129)})
    _check(len(positives)==956,"product count")
    ranks={v:j for j,v in enumerate(positives)}
    for k in range(128):
        for q in range(16):
            off=32*k+2*q
            _check(int.from_bytes(data[off:off+2],"little")==ranks[(k+1)*(q+1)],"paired rank")
    items={0:1<<250}
    for j,t in enumerate(positives):
        off=4096+64*j
        a=int.from_bytes(data[off:off+32],"little")
        b=int.from_bytes(data[off+32:off+64],"little")
        _check(a>b>0 and (a-b)%2==0,"paired parity")
        items[t]=(a+b)//2
        items[-t]=(a-b)//2
    keys=sorted(items)
    idx={v:j for j,v in enumerate(keys)}
    result=b"".join(idx.get(i,65535).to_bytes(2,"little") for i in range(-2048,2049))
    result+=b"".join(items[t].to_bytes(32,"little") for t in keys)+data[69410:]
    _trim.verify_rom(result)
    return result


def unpaired(rom):
    """Validate ordinary or paired ROM bytes. Return canonical ordinary bytes."""
    return _table(_scalar._block(rom,69649,"ROM"))


def verify_rom(rom):
    unpaired(rom)
    return True


def _block(data,start,bits):
    length=(bits+7)//8
    x=int.from_bytes(data[start:start+length],"little")
    _check(x < (1<<bits),"nonzero unassigned ordinary bits")
    return x,start+length


def _ordinary(data,sparse,streams,a,stride):
    total=streams*a
    if sparse:
        ones,p=_block(data,7,total)
        signs,p=_block(data,p,total)
        packed,p=_block(data,p,17*(total-ones.bit_count()))
        fields=[]
        for i in range(total):
            if ones>>i&1:
                mag=1
            else:
                packed,mag=divmod(packed,131072)
                _check(mag!=1,"unmarked unit magnitude")
            fields.append(mag+((signs>>i&1)<<17))
        _check(not packed,"trailing ordinary data")
        normal=bytearray()
        for i in range(streams):
            x=0
            for m in reversed(fields[i*a:i*a+a]):
                x=(x<<18)|m
            normal.extend(x.to_bytes(stride,"little"))
    else:
        normal=data[7:7+streams*stride]
        ones=0
        for i in range(streams):
            packed,_=_block(normal,i*stride,18*a)
            for j in range(a):
                if (packed>>(18*j))&131071==1:
                    ones|=1<<(i*a+j)
    compress_end=7+2*((total+7)//8)+(17*(total-ones.bit_count())+7)//8
    return bytes(normal),compress_end


def _expand(data):
    m,w,t=data[:3]
    sparse=bool(m&128)
    _check(not (m&64),"reserved bit")
    n=m&63
    flags=int.from_bytes(data[3:7],"little")
    _check(n==flags.bit_count(),"mark flags")
    d,mask=divmod(t,16)
    a=4-mask.bit_count()
    stride,expected=_trim._port._geometry(a,n)
    _check(w==expected,"base width")
    normal,l1=_ordinary(data,sparse,32-n,a,stride)
    l0=7+len(normal)
    cursor=l1 if sparse else l0
    count=a*n
    if d:
        _check(count and w+d<=(42 if w>=14 else 13),"extension limit")
        sizes=data[cursor:cursor+count]
        cursor+=count
    else:
        sizes=[w]*count
    lengths=[]
    values=[]
    for top in sizes:
        _check(1<=top<=w and cursor+top+d<=512,"bad length")
        digits=data[cursor:cursor+top+d]
        y=_signed(digits)
        x=y//256**d
        b=_trim._minimal(digits[d:])
        _check(not d or b==top,"noncanonical width")
        values.append(y)
        lengths.append(b)
        cursor+=top+d
    _check(cursor<=512 and not any(data[cursor:]),"padding")
    d0=_trim._growth(w,l0,lengths)
    d1=_trim._growth(w,l1,lengths)
    _check(sparse==(d1>d0) and d==max(d0,d1),"wrong mode or extension")
    if not sparse:
        return data,{},d
    prefix=bytearray((n,w,mask+(d0<<4)))+data[3:7]+normal
    if d0:
        prefix.extend(lengths)
    per={}
    j=0
    for i,q in enumerate(_Q):
        if flags>>i&1:
            u=[0]*4
            for lane in range(4):
                if not mask>>lane&1:
                    u[lane]=values[j]
                    field=u[lane]//256**(d-d0)
                    width=lengths[j]+d0 if d0 else w
                    prefix.extend(field.to_bytes(width,"little",signed=True))
                    j+=1
            per[q]=tuple(u)
    _check(j==count and len(prefix)<=512,"prefix length")
    return bytes(prefix).ljust(15872,b"\0"),per,d


def original(packet):
    """Recover the full Trim32 predecessor structurally. layout verifies input binding."""
    return _expand(_scalar._block(packet,15872,"packet"))[0]


def layout(raw,packet,rom):
    """Return all sequential boxes, as q -> [(tuple(centers),F,radius,mask), ...]."""
    data=_scalar._block(raw,20480,"raw")
    table=unpaired(rom)
    prior,appended,d=_expand(_scalar._block(packet,15872,"packet"))
    result=_trim.layout(data,prior,table)
    if not appended:
        return result
    groups=_scalar._group(data)
    weights,inc=_lens._rom_data(table)
    lookup=dict(zip(_scalar._PRODUCTS,weights,strict=True))
    for q,centers in appended.items():
        first=result[q][0]
        frac=first[1]+8*d
        _check(frac>result[q][-1][1] and frac<=330,"precision order")
        if prior[1]>=14:
            D,V=_lens._high_moments(q,groups,inc)
        else:
            D,V=_lens._moments((lookup[q*k],row) for k,row in groups.items())
        for lane,(x,v) in enumerate(zip(centers,V,strict=True)):
            z=_lens._limited(v<<(126+frac))
            if z//D!=x:
                raise ValueError(f"wrong extended field at q={q}, lane {lane}")
        result[q].append((centers,frac,2,first[3]))
    return result


def guard(boxes):
    """Index of first box to use, for the guarded schedule only."""
    c,f,_,mask=boxes[0]
    if len(boxes)>1 and all(mask>>i&1 or x % (1<<f) != 1<<(f-1) for i,x in enumerate(c)):
        return len(boxes)-1
    return 0
