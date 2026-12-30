"""Exact tail verification over the full sealed domain and adversarial tests."""
import json,math,random
from inputs26 import need
from ref26 import selftest
def check(rom):
    import engine,reader26,kernel26,reader25,seal25
    selftest()
    tested=0
    narrow=lambda z:reader26.function(engine.Meter(24576,rom)).narrow(z)
    for m in (4,8,12,14,18):
        u=[z for z in range(1,2049) if narrow(z)[0]==m]
        for z in u:
            n=(1<<38)*(m+2)*z**(m+1);d=512**(m+1)*math.factorial(m+1)*(m-2)
            need(narrow(z)[1]==(n+d-1)//d,'tail under or excess debit')
            tested+=1
    need(tested==2048,'exhaustive')
    seed=random.Random(260911)
    for j in range(4096):
        d=seed.randrange(1,1<<305)
        box=[(d,d+seed.randrange(0,1<<296))]
        for i in range(4):
            a=seed.randrange(-128*d,128*d)
            box.append((a,a+seed.randrange(0,d)) if seed.randrange(3) else (0,0))
        base=engine.Meter(24576,rom).fn
        f=reader26.function(engine.Meter(24576,rom))
        need(f.compact(box)==base.gate(box),'gate')
    raw=engine.wire([(17,40,41,-41,0),(-48,80,-90,0,-1)]*1024)
    tree=reader25.seal(engine.build(raw,7)[0],'weighted')
    expect=seal25.prepare(raw,7)('weighted')
    n=0
    for slot in range(31):
        for i in (0,1,54,132,388,511):
            t=bytearray(tree);t[slot*512+i]^=1
            try:seal25.bind(bytes(t),expect)
            except ValueError:n+=1
    need(n==186,'altered records')
    f=reader26.bind(raw,7,tree,rom,'joint')
    z=f(-3)
    for cap in (0,1,z['credits']-1):
        w=reader26.read_checked(tree,rom,-3,'joint',cap)
        need(w['reason']=='budget' and not w['words'] and w['credits']<=cap,'halt')
    for q in (0,-17,True):
        try:f(q)
        except ValueError:continue
        raise ArithmeticError('invalid q')
    # Worst-density signed and mass scans with 257 active keys and four active coordinates.
    r=[(k,1,-1,1,-1) for k in range(-128,129)]+[(0,1,-1,1,-1)]*(2048-257)
    v=engine.wire(r);t=reader25.seal(engine.build(v,6)[0],'weighted')
    def stream():
        for s in range(8):yield from engine.unpack_shard(t[(s+7)*512:(8+s)*512],s)
    met=engine.Meter(24576,rom);f=reader26.function(met)
    counts,N=f.signed(met.fetch,stream(),16,list(reader25.fields(t[:512])))
    N[0]=f.mass(met.fetch,counts,16)
    m0=engine.Meter(24576,rom);f0=reader26.function(m0)
    need(N==f0.fine(m0.fetch,stream(),16),'recovered mass')
    return dict(tail_products=tested,gate_matches=4096,altered_records=n,reduced_caps=3,bad_requests=3,
                dense_scans=met.cost,all_referee_selftests=True)

