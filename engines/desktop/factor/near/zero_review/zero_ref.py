"""Offline Zero102 packet and underflow-sign oracle. No new producer dependencies."""
from functools import lru_cache
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

def check(ok,msg):
    if not ok:raise ValueError(msg)

P=Path(__file__).resolve().parents[1]/'side_review/side_ref.py'
check(sha256(P.read_bytes()).hexdigest()=='fb241fc746962afdcefc6e63be564924abc3f2d5376141531546c6bca31a6c98',
      'sealed Side dependency')
spec=spec_from_file_location('_zero_side_reference',P)
side=module_from_spec(spec)
spec.loader.exec_module(side)
QUERIES=side.QUERIES
table=side.table

def sign_test(n,d,bits):
    """Offline cross multiplication of the true absolute error test."""
    if abs(n)<<(126+bits)>d:
        return 1 if n>0 else -1
    return 0

@lru_cache(1)
def _forecast(raw):
    g=side.duplex.grouped(raw)
    _,data=side.duplex.survey(raw)
    rows=[]
    for q,((xs,f,r,mask),numerical) in zip(QUERIES,side._forecast(raw),strict=True):
        investigate=(f==102 and mask!=15 and max(map(abs,xs))>=15<<102)
        out=list(xs)
        lanes=[]
        high=None
        for i,x in enumerate(xs):
            if mask>>i&1:route='zero'
            elif abs(x)>1:route='away'
            elif not investigate:route='unknown'
            else:
                d,cols=data[q][1]
                sig=sign_test(cols[i],d,110)
                route='q250'
                if not sig:
                    if high is None:
                        w=side.duplex.powers(abs(q))
                        high=side.duplex.totals(g,lambda k:w[128+k if q>0 else 128-k])
                    sig=sign_test(high[1][i],high[0],513)
                    route='q656' if sig else 'unknown'
                if sig:out[i]=sig
            lanes.append(route)
        rows.append(((tuple(out),f,r,mask),tuple(lanes),numerical))
    return tuple(rows)

def _verified(raw,packet,rom):
    check(len(raw)==20480 and len(packet)==15872 and len(rom)==69649,'length')
    check(rom==table(),'ROM')
    rows=_forecast(bytes(raw))
    for q,((xs,f,r,m),_,_) in zip(QUERIES,rows,strict=True):
        idx=512*(abs(q)-1)+256*(q>0)
        c=packet[idx:idx+256]
        check(c[:2]==bytes([m,f==498]) and c[-2:]==bytes(2),('header or padding',q))
        check(tuple(int.from_bytes(c[j:j+63],'little',signed=True)for j in (2,65,128,191))==xs,('center',q))
    check(not any(packet[8192:]),'unused record')
    return rows

def layout(raw,packet,rom):
    return {q:(box,[abs(q)]) for q,(box,_,_) in zip(QUERIES,_verified(raw,packet,rom),strict=True)}

def routes(raw,packet,rom):
    return {q:ch for q,(_,ch,_) in zip(QUERIES,_verified(raw,packet,rom),strict=True)}

def signed(raw,packet,rom):
    """All potential zero signs known. Use on deliveries, separately from numeric nearestness."""
    return {q:'unknown' not in ch for q,ch in routes(raw,packet,rom).items()}

def certified(raw,packet,rom):
    """Unchanged Side102 numeric-nearestness test applied after Zero102 packet validation."""
    return {q:'unknown' not in ch for q,(_,_,ch) in zip(QUERIES,_verified(raw,packet,rom),strict=True)}
