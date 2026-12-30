"""Independent offline reader for the Refill498 draft, based on the stated contract."""
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

path=Path(__file__).resolve().parents[1]/"trim_s_review"/"slim_ref.py"
spec=spec_from_file_location("_independent_slim_reference",path)
_s=module_from_spec(spec)
spec.loader.exec_module(_s)
_scalar=_s._scalar
_check=_s._check
_limit=_s._lens._limited
_mul=_s._lens._mul
vote=_s.vote
B=1<<328
W=1<<656
F=498
__all__=("layout","original","groups","guard","vote","constants","parent_rom","verify_rom")


@lru_cache(maxsize=1)
def constants():
    """Validate public floors by one-sided Taylor accumulation at Q688."""
    unit=1<<688
    # exp(1/32) < 2, so the omitted tail at index 97 is below one unit.
    _check(5*97+sum(i.bit_length()-1 for i in range(1,98))>689,'degree')
    values=[]
    for p in range(1,17):
        term=total=unit
        for j in range(1,97):
            # No full-width multiplication. This is offline ROM verification.
            numerator=_limit(sum(term<<i for i in range(5) if p>>i&1))
            term=numerator//(j<<9)
            total=_limit(total+term)
        # Per term the error is below two units by induction, since p/(j*512)<=1/32.
        result=total>>32
        _check(result==(total+193)>>32,'unresolved floor')
        values.append(result)
    return tuple(values)


@lru_cache(maxsize=2)
def _parent(table):
    for j,item in enumerate(constants()):
        p=65280+83*j
        _check(int.from_bytes(table[p:p+83],"little")==item,"incorrect Q656 step")
    _check(not any(table[66608:69410]),"ROM padding")
    previous=table[:65280]+bytes(1328)+table[66608:]
    _s.unpaired(previous)
    return previous


def parent_rom(rom):
    """Verify all 69,649 bytes and return the exact predecessor paired ROM."""
    return _parent(_scalar._block(rom,69649,"ROM"))


def verify_rom(rom):
    parent_rom(rom)
    return True


def _record(data):
    root=data[:512]+bytes(15360)
    _s.original(root)
    if not root[0]&63:
        _check(not any(data[512:]),'unexpected group list')
        return root,(),0
    p=512
    items=[]
    count=0
    for k in range(257):
        n=data[p]
        p+=1
        if n==255:
            n=int.from_bytes(data[p:p+2],'little')
            _check(255<=n<=2048,'invalid count escape')
            p+=2
        count+=n
        _check(count<=2048,'count overflow')
        if n:
            size=8+n.bit_length()
            part=(size+1)//2
            word=int.from_bytes(data[p:p+part],'little')
            p+=part
            vals=[]
            for lane in range(4):
                word,v=divmod(word,1<<size)
                if v>>(size-1):
                    v-=1<<size
                _check(abs(v)<=n<<7,'invalid signed sum')
                vals.append(v)
            _check(not word,'unused high bits')
            items.append((n,*vals))
        else:
            items.append((0,0,0,0,0))
    _check(count==2048 and p-512<=1884,'group geometry')
    _check(not any(data[p:]),'record padding')
    return root,tuple(items),p-512


def original(packet):
    """Return the Guarded Trim32S packet. For raw binding call layout()."""
    return _record(_scalar._block(packet,15872,'packet'))[0]


def groups(packet):
    """Return (257 ordered tuples or empty tuple, occupied secondary bytes)."""
    return _record(_scalar._block(packet,15872,'packet'))[1:]


def _advance(a,b,c,d):
    """w=a*2**328+b and step=c*2**328+d. Return the next split weight."""
    low=_mul(b,d)>>328
    cross=_limit(_mul(a,d)+_mul(b,c)+low)
    new=_limit(_mul(a,c)+(cross>>328),668)
    return divmod(new,B)


def _ratio(n,d):
    """Mathematical floor of (n*2**624)/d. Do not form that numerator."""
    _check(0<d<1<<679,'mass')
    _check(abs(n)<=d<<7,'weighted tick mean')
    top=_limit(n<<312,998)
    part=_limit(top//d,320)
    a,b=divmod(d,B)
    product=_limit((_mul(part,a)<<328)+_mul(part,b))
    rem=_limit(top-product,679)
    _check(0<=rem<d,'signed division')
    low=_limit(rem<<312,991)//d
    return _limit((part<<312)+low)


def _marked(q,rows,mask,step):
    c,d=divmod(step,B)
    a,b=B,0
    active=[i for i in range(5) if not i or not mask>>(i-1)&1]
    hi=[0]*5
    lo=[0]*5
    for t,row in enumerate(rows if q>0 else reversed(rows)):
        if t:
            a,b=_advance(a,b,c,d)
        if row[0]:
            for i in active:
                hi[i]=_limit(hi[i]+_mul(a,row[i]),358 if i else 351)
                lo[i]=_limit(lo[i]+_mul(b,row[i]),346 if i else 339)
    mass=_limit((hi[0]<<328)+lo[0],679)
    result=[0]*4
    for i in active[1:]:
        val=_limit((hi[i]<<328)+lo[i],686)
        result[i-1]=_limit(_ratio(val,mass),503)
    return tuple(result),F,2,mask


def layout(raw,packet,rom):
    """Return all available q -> [(centers,F,radius,mask), ...], ignoring exits.

    The last box has F498 exactly on marks. Use guard(seq) for guarded start.
    Full raw, packet and ROM validation is performed before producing boxes.
    """
    data=_scalar._block(raw,20480,'raw')
    root,rows,_=_record(_scalar._block(packet,15872,'packet'))
    table=parent_rom(rom)
    result=_s.layout(data,root,table)
    if rows:
        expected=_scalar._group(data)
        for k,r in enumerate(rows,-128):
            if r!=tuple(expected.get(k,(0,0,0,0,0))):
                raise ValueError(f'incorrect summary at key {k}')
        marked=int.from_bytes(root[3:7],'little')
        mask=root[2]&15
        for i,q in enumerate(_scalar._QUERIES):
            if marked>>i&1:
                result[q].append(_marked(q,rows,mask,constants()[abs(q)-1]))
    return result


def guard(boxes):
    """Use the prior guard strictly on the Trim32S prefix."""
    return _s.guard(boxes[:-1] if boxes[-1][1]==F else boxes)
