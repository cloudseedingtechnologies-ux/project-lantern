"""Independent offline Peak354 / Quick99 and optional cold suffix audit."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

path=Path(__file__).resolve().parents[1]/'refill_review'/'refill_ref.py'
spec=spec_from_file_location('_independent_refill',path)
_cold=module_from_spec(spec)
spec.loader.exec_module(_cold)
_s=_cold._s
_port=_s._trim._port
_lens=_s._lens
_scalar=_cold._scalar
_check=_cold._check
_limited=_cold._limit
_mul=_cold._mul
vote=_cold.vote
verify_rom=_cold.verify_rom
__all__=('layout','vote','verify_rom')


def _nbytes(v):
    """Exact width including a two's-complement sign and at least one byte."""
    return (v if v>=0 else ~v).bit_length()//8+1


def _mode(room,widths,quick):
    n=len(widths)
    if not n:return False,False,0,0,()
    high=room>=14*n and not quick
    ceiling=45 if high else 13
    fixed=min(ceiling,room//n)
    _check(fixed>=3 and all(1<=w<=ceiling for w in widths),'base widths')
    for w in range(ceiling,fixed,-1):
        actual=tuple(max(1,t+w-ceiling) for t in widths)
        if n+sum(actual)<=room:
            return high,True,w,ceiling,actual
    return high,False,fixed,ceiling,(fixed,)*n


def _high(q,groups):
    k0=min(groups) if q>0 else max(groups)
    # Positive powers are indexed by distance from the first occupied key.
    inc=_cold.constants()[abs(q)-1]>>157
    weights=[1<<499]
    for j in range(max(groups)-min(groups)):
        weights.append(_limited(_mul(weights[-1],inc)>>499,511))
    return _lens._moments((weights[abs(k-k0)],row) for k,row in groups.items())


def _suffix(data,rows,enabled):
    p=512
    if enabled:
        for row in rows:
            n,*v=row
            if n>254:
                _check(data[p]==255 and int.from_bytes(data[p+1:p+3],"little")==n,'escape')
                p+=3
            else:
                _check(data[p]==n,'ordinary count')
                p+=1
            if n:
                b=n.bit_length()+8
                bits=int.from_bytes(data[p:p+(b+1)//2],"little")
                p+=(b+1)//2
                for x in v:
                    bits,lo=divmod(bits,1<<b)
                    _check((lo if lo<1<<(b-1) else lo-(1<<b))==x,'signed sum')
                _check(not bits,'unused bits')
    _check(p<=2396 and not any(data[p:]),'secondary length or padding')


def layout(raw,packet,rom,quick=False,cold=False):
    """Return complete q -> [first box, optional F498 box] irrespective of exits."""
    _check(type(quick) is bool and type(cold) is bool,'mode')
    groups=_scalar._group(_scalar._block(raw,20480,'raw'))
    data=_scalar._block(packet,15872,'packet')
    base=_s.unpaired(_cold.parent_rom(rom))
    vals,_=_lens._rom_data(base)
    lookup=dict(zip(_scalar._PRODUCTS,vals,strict=True))
    active=tuple(i for i in range(4)if any(t[i+1] for t in groups.values()))
    mask=15^sum(1<<i for i in active)
    moments={}
    marked=[]
    flags=0
    for j,q in enumerate(_scalar._QUERIES):
        pair=_lens._moments((lookup[q*k],t) for k,t in groups.items())
        moments[q]=pair
        if _port._is_marked(*pair):
            marked.append(q)
            flags|=1<<j
    n=len(marked)
    a=len(active)
    stride=(18*a+7)//8
    sparse=bool(data[0]&128)
    _check((data[0]&63)==n and int.from_bytes(data[3:7],"little")==flags,'mark binding')
    normal,alt=_s._ordinary(data,sparse,32-n,a,stride)
    dense=7+stride*(32-n)
    _check(sparse==bool(n and alt<dense),'ordinary mode')
    p=alt if sparse else dense
    room=512-p
    _check(room>=0,'ordinary length')
    hi=bool(n and not quick and room>=14*a*n)
    _check(data[2]==mask+(16 if hi else 0),'mask or precision')
    full=[]
    target_f=354 if hi else 99
    for q in marked:
        mass,sums=_high(q,groups) if hi else moments[q]
        for j in active:
            num=_limited(sums[j]<<(126+target_f),1009 if hi else 499)
            full.append(num//mass)
    high,var,w,maximum,lengths=_mode(room,list(map(_nbytes,full)),quick)
    _check(high==hi and data[1]==w and bool(data[0]&64)==var,'allocation')
    if var:
        _check(tuple(data[p:p+len(lengths)])==lengths,'lengths')
        p+=len(lengths)
    rows=tuple(tuple(groups.get(i,[0]*5)) for i in range(-128,129))
    _suffix(data,rows,bool(cold and n))
    out={}
    pos=idx=0
    gap=8*(maximum-w)
    for q in _scalar._QUERIES:
        if q not in marked:
            out[q]=[_port._ordinary(normal[pos:pos+stride],*moments[q],active,mask)]
            pos+=stride
            continue
        c=[0]*4
        for lane in active:
            h=lengths[idx]
            y=int.from_bytes(data[p:p+h],"little",signed=True)
            if not (y<<gap)<=full[idx]<((y+1)<<gap):
                raise ValueError(f'incorrect field at {q}, lane {lane}')
            p+=h
            c[lane]=y
            idx+=1
        out[q]=[(tuple(c),target_f-gap,2,mask)]
        if cold:
            out[q].append(_cold._marked(q,rows,mask,_cold.constants()[abs(q)-1]))
    _check(pos==len(normal) and idx==len(full) and p<=512 and not any(data[p:512]),'end')
    return out
