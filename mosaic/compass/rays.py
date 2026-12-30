"""Offline audit of Compass directional preparation against the archived raw wires.
python3 -IBS rays.py EXTRACTED_HORIZON_ROOT COMPASS_MODULE_DIR > rays.json
Use the pinned preparation code and archived sources only. The oracle is referee.py.
This is a replay, with both legal signs of every emitted ray, not a fresh challenge.
"""
import sys, math, lzma, json
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import referee as R
ok=R.check
K=508
Q=1<<(2*K)
S=1<<(1280-2*K)
G=1<<52
ANCHORS={0}|{sign*(j<<e) for j in range(257,512,2) for e in range(10) for sign in (-1,1)}

def check_grid(C):
    # Verify the exact floor of each split multiplication against a full integer.
    beam=C.h.shore.beam
    m=C.h.crest.Meter(600000)
    def split(x):return beam.split(m.op,x,K,(1<<K)-1)
    z=Q
    for j in range(104,0,-1):z=Q+z//(512*j)
    powers=[Q]
    for i in range(1,321):
        v=beam.mul(m.op,*split(powers[-1]),*split(z),K)
        ok(v==powers[-1]*z//Q,("split",i))
        powers.append(v)
    # Independent Euler-product directed enclosures, summed powers up to 320.
    band=R.factors(1280)[:321]
    errors=[]
    for i,(w,(l,h)) in enumerate(zip(powers,band,strict=True)):
        ok(w*S<=l<=h<2*Q*S,("directed",i))
        errors.append(R.ceil(h-w*S,S))
    ok(errors[1]<3 and max(errors)<2560 and max(errors)*(1<<30)<G,"guard")
    return powers,band,errors

def axis(rows):
    def score(a,b):
        ts=[a*x+b*y for x,y,*_ in rows]
        return Fraction(len(ts)*sum(x*x for x in ts)-sum(ts)**2,a*a+b*b)
    return min((score(a,b),a,b) for a in range(1,17) for b in range(-16,17)
               if math.gcd(a,b)==1 and 9<=a+abs(b)<=16)[1:]

def unpack_claims(packet):
    # Independent field decoding from the compact packet, 32-byte header.
    def signed(x,bits):return x-(1<<bits) if x>>(bits-1) else x
    for k in range(packet[7]>>3):
        z=int.from_bytes(packet[32+6*k:38+6*k],'little')
        j=z&3
        odd=signed((z>>2)&1023,10);e=(z>>12)&15
        u=(z>>16)&31;v=signed((z>>21)&63,6)
        tag=signed((z>>27)&7,3)
        ok(z>>30==0 and abs(tag) in (1,2),"nonconstant ray")
        ok((odd==e==0) or (257<=abs(odd)<=511 and odd%2 and e<=9),"anchor fields")
        minus=-1 if tag<0 else 1
        yield j,odd<<e,u,v,minus,(-minus if abs(tag)==1 else minus)

def verify_side(rows,a,b,j,t,pred,powers,band,errors):
    # Compare against the original physical stream, with no decoded site reuse.
    bank=R.grouped(rows,a,b)
    r=min(bank)
    V=l=h=err=mass=0
    for s,row in bank.items():
        c=2048*row[j+1]-t*row[0]
        mass+=abs(c)
        V+=c*powers[s-r]
        low,high=band[s-r]
        l+=min(c*low,c*high)
        h+=max(c*low,c*high)
        err+=abs(c)*errors[s-r]
    ok(mass<=1<<30 and err<G,"l1")
    ok((V-err)*S<=l<=h<=(V+err)*S,"outward bound")
    ok(abs(V)>G and V*pred>0 and min(l*pred,h*pred)>0,("sign",a,b,j))
    return dict(sign=pred,weight_l1=mass,residual_abs_bits=abs(V).bit_length(),err_ticks=err,
                bracket_sha256=R.sha(f"{l} {h}".encode()))

def main(src,kit):
    sys.path.insert(0,str(kit))
    import compass as C
    C.configure(src)
    powers,band,errors=check_grid(C)
    base=src/'records/fbreakwater'
    data=lzma.decompress((base/'wires.xz').read_bytes())
    streams=[json.loads(row) for row in (base/'streams.jsonl').read_bytes().splitlines()]
    ok(len(data)==24*20480 and len(streams)==24,"population")
    out=[]
    for k,item in enumerate(streams):
        raw=data[20480*k:20480*(k+1)]
        ok(R.sha(raw)==item['raw'],"raw digest")
        state,meta=C.prepare(raw)
        if 'axis' not in meta:continue
        rows=R.unpack(raw)
        a,b=axis(rows)
        ok([a,b]==meta['axis'],"axis")
        bank=R.grouped(rows,a,b)
        span=max(bank)-min(bank)
        if span>320:
            ok(not meta['claims'],"span")
            continue
        ok(meta['span']==span,"reported span")
        packet=C.getbytes(state)
        claims=[]
        for j,t,u,v,neg,pos in unpack_claims(packet):
            ok((u,v)==(a,b),"packet axis")
            total=sum(r[j+2] for r in rows)
            ok(t in ANCHORS and abs(t-total)==min(abs(s-total) for s in ANCHORS),"nearest anchor")
            claims.append(dict(j=j,t=t,minus=verify_side(rows,-a,-b,j,t,neg,powers,band,errors),
                                plus=verify_side(rows,a,b,j,t,pos,powers,band,errors)))
        ok([[c['j'],c['t'],c['minus']['sign'],c['plus']['sign']] for c in claims]==meta['claims'],"packet vs trace")
        ok(len(set(c['j'] for c in claims))==len(claims),"unique")
        queries=[]
        for x,y in ((-a,-b),(a,b)):
            v,w,*_=R.compute(rows,x,y)[0]
            r=C.query(state,x,y)
            ok(v=='POSSIBLE' and r['y']=='YES' and not r['risk'] and r['words']==w,("readout",k,x,y,v,w,r))
            queries.append(dict(query=[x,y],nearest=w,decision=r['y'],fixes=r['fixed']))
        out.append(dict(id=item['id'],raw=item['raw'],packet=R.sha(packet),span=span,axis=[a,b],claims=claims,queries=queries))
    n=sum(len(r['claims']) for r in out)
    ok(n==40 and len(out)==10,"archived Compass coverage")
    return dict(compass_sha256=R.sha((kit/'compass.py').read_bytes()),streams_prepared=len(streams),
        streams_with_claims=len(out),claims=n,signed_sides=2*n,queries=2*len(out),verification='PASS',
        guard_ticks=G,grid_fractional_bits=2*K,oracle_fractional_bits=1280,grid_count=len(errors),
        max_grid_error_ticks=max(errors),seed_error_ticks=errors[1],details=out)

if __name__=='__main__':
    print(json.dumps(main(*(Path(x).resolve() for x in sys.argv[1:])),sort_keys=True,indent=2))
