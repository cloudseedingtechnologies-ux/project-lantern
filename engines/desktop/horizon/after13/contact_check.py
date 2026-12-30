"""Independent sign audit. Test claims even when no delivered answer uses them."""
from pathlib import Path
import sys,lzma,json,math,bisect,hashlib
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
import attest,harbor,tide,diagonal
from harbor import need,ck,sha,slant
from assay import dumps
import stripe_oracle as O
PANELS='pa0 pa1 pa2 orbit ext controls main angles reserve radial fog arcs sky valley'.split()
def anchors():
    keys=sorted({0}|{j<<e for e in range(10) for j in range(257,512,2)})
    high=price=dist=0;counts=Counter()
    meter=harbor.crest.Meter(1<<31)
    for x in range(-262144,262145):
        old=meter.credits
        t,o,e=slant.c.anchor(meter.op,x)
        k=bisect.bisect_left(keys,abs(x))
        lo,hi=keys[max(0,k-1)],keys[min(k,len(keys)-1)]
        d=min(abs(abs(x)-lo),abs(abs(x)-hi))
        need(t==o<<e and ((o==e==0)or(257<=abs(o)<=511 and o%2 and 0<=e<=9))
             and abs(x-t)==d and d<=512,'anchor')
        dist=max(dist,d)
        counts['centered' if x==t else 'shifted']+=1
        high=max(high,abs(t));price=max(price,meter.credits-old)
    mass=2**28+2048*dist
    need(3*mass<2**30 and 2*mass*2**26+129<2**62,'split')
    return dict(counts=counts,largest=high,maximum_charge=price,maximum_distance=dist,
                one_sided_mass=mass,guard_error=2*mass*2**26+129)
def signed(w,n):return (w+(1<<(n-1)))%(1<<n)-(1<<(n-1))
def radial(raw,packet,tally):
    claims=[]
    n=packet[7]>>3
    for j in range(n):
        i=32+6*j
        x=int.from_bytes(packet[i:i+6],'little')
        claims.append((x%4,signed(x>>2,10),(x>>12)%16,(x>>16)%32,signed(x>>21,6),signed(x>>27,3),x>>30))
    need(claims==list(tide.S.proofs(packet)),'radial decoder')
    for j,z,e,a,b,t,bits in claims:
        A=z<<e
        d=defaultdict(int)
        for x,y,*v in raw:d[a*x+b*y]+=2048*v[j]-A
        need(a>=0 and (a or b>0) and math.gcd(a,b)==1 and abs(t)<=2,'primitive')
        off=bool(sum(d.values()))
        need(not off or t,'offset identity')
        tally['rays']+=1;tally['shifted']+=off;tally['identities']+=not t
        for r in range(1,1+16//(abs(a)+abs(b))):
            for i in (r,-r):
                sign=attest.direction(d,i)
                val=0 if not t else (1 if t>0 else -1)*(-1 if t%2 and i>0 else 1)
                if a and b:
                    flips=((bits>>(8*(i<0)))%256%(1<<r)).bit_count()
                else:
                    flips=sum(1 for k in [signed(bits>>h,6)for h in (0,6,12)]if k*i>0 and abs(k)<=r)
                if flips%2:val=-val
                need(val==sign,('radius',i,val,sign))
                tally['radii']+=1
                tally['shifted_radii']+=off
def stripes(rows,s,summary):
    p=s.packet;offset=32+6*(p[7]>>3)
    offset+=(sum((54+5*i)*int.from_bytes(p[8+2*i:10+2*i],'little')for i in range(12))+7)//8
    need(slant.c.data_end(p)==offset and not any(p[s.used:]),'span')
    if s.used==offset:return
    sw,u,table=slant.decode(s);summary['stripes']+=1
    need(sum(1<<i for i in table)==p[offset]&15,'mask')
    seen={}
    for j,(odd,e,sides)in table.items():
        M=odd<<e
        for side,(start,changes)in sides.items():
            keys=dict(changes)
            need(list(keys)==sorted(keys)and len(keys)==len(changes)and all(0<x<31 for x in keys),'changes')
            sig=start
            for k in range(31):
                if k in keys:sig=keys[k]
                # Inverse transpose of the shear. A common shift cancels from a sign.
                a=k-15;b=u*a+side
                if sw:a,b=b,a
                if abs(a)+abs(b)>16:continue
                if sig==2:summary['withheld']+=1;continue
                if (a,b)not in seen:
                    g=O.project(rows,(a,b));seen[a,b]=g,O.ranges(g)
                g,r=seen[a,b]
                exact=O.affine_sign(g,r,j,2048,M)
                need(exact==sig,('stripe',a,b,j,M,exact,sig))
                summary['stripe_sides']+=1
                summary['sheared_sides']+=bool(u)
                summary['stripe_ties']+=not sig
def inspect(rows,p,ev,stat):
    need(p.state.digest==sha(p.state.packet)and p.state.used<=7680 and ev['relation']<=96,'binding')
    radial(rows,p.state.packet,stat)
    stripes(rows,p.state,stat)
    stat['packets']+=1
def checks(root,name):
    f=root/('f'+name);stat=Counter()
    meta=json.loads((f/'receipt.json').read_bytes())
    for key in ('wires.xz','streams.jsonl'):need(meta['files'][key]==sha((f/key).read_bytes()),'wire pin')
    files={'td':tide,'ha':harbor}
    ledgers={}
    for key in files:
        folder=root/(key+name)
        g=folder/'streams.jsonl'
        need(sha(g.read_bytes())==json.loads((folder/'receipt.json').read_bytes())['files'][g.name],'trace')
        ledgers[key]=map(json.loads,g.read_text().splitlines())
    with lzma.open(f/'wires.xz')as w:
        for rec in map(json.loads,(f/'streams.jsonl').read_text().splitlines()):
            wire=w.read(20480)
            h=rec['raw'];H=rec['planner']['horizon']
            need(sha(wire)==h,'wire')
            rows=list(attest.raw_rows(wire));checked=set()
            for label,lib in files.items():
                row=next(ledgers[label])
                need((row['raw'],row['id'])==(h,rec['id']),'ordinal')
                for bank in lib.ENGINES:
                    ev=row[bank]['details']
                    if not ev or not ev['relation']:continue
                    stat['occurrences']+=1
                    pin=row[bank]['binding']['packet']
                    if pin in checked:continue
                    p,bill=lib.build(wire,H,bank)
                    need(dumps(bill)==dumps(ev)and pin==sha(p.state.packet),'packet')
                    checked.add(pin)
                    inspect(rows,p,bill,stat)
            if name=='sky'and rec['id']in ('sky15','sky19'):
                for a,q,x,P in diagonal.challenge(int(rec['id'][-2:]),wire):
                    for bank in harbor.ENGINES:
                        b,z=harbor.build(ck.old.pack(a),1,bank)
                        inspect(a,b,z,stat)
                        stat['development_oblique_packets']+=1
        need(not w.read()and all(next(g,None)is None for g in ledgers.values()),'trailing')
    return stat
if __name__=='__main__':
    if sys.argv[1]=='anchors':print(dumps(anchors()))
    else:
        c=Counter()
        for k in (sys.argv[2:] or PANELS):
            x=checks(Path(sys.argv[1]),k);print(dumps({k:x}),flush=True);c.update(x)
        print(dumps(dict(total=c)))
