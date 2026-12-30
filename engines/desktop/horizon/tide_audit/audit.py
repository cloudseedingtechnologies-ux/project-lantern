"""Deterministic numerical and packet controls for the separately frozen Tide."""
from pathlib import Path
from types import SimpleNamespace as NS
from hashlib import sha256
import sys,runpy,json,math

HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent
for row in (HERE/'sources.sha256').read_text().splitlines():
    digest,path=row.split()
    if sha256((ROOT/path).read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
a=NS(**{k:v for k,v in runpy.run_path(str(ROOT/'crest_audit/audit.py')).items()
        if not k.startswith('_')})
Q,M=a.Q,a.M
check=a.require
def load(beam):
    return a.slice_code('after13/tidesign.py','def table(', S=a.sign,
                        LIMIT=a.mom.Budget,ck=a.ck,beam=beam)
tide=load(a.beam)


def arithmetic():
    # Record actual Q960 split inputs. No changes to results, order or prices.
    trace=[]
    def observed(op,v,*args):
        trace.append(v)
        return a.beam.split(op,v,*args)
    test=load(NS(split=observed,mul=a.beam.mul))
    hit=bytearray(8193)
    max_offset={}
    worst=tests=cases=largest=operand=bits=seed=0
    spans=[(h,256*h) for h in range(1,17)]
    spans += [(1,d) for d in (1,2,30,31,32,33,63,64,65,255)]
    for h,d in spans:
        meter=a.Meter(1400000)
        if h==1:
            u,v,x,y=1,0,d-128,0
        else:
            u,v,x,y=h-1,1,128,128
        sites=[(-128,-128,(1024,-131072,131072,0,0)),(x,y,(1024,131072,-131072,0,0))]
        interval,items,anchors,selected=test.collect(meter.op,sites,u,v,[0,1,2,3])
        check(interval[1]-interval[0]==d and selected==[0,1], 'range')
        # Also test the zero-label guard on an identically zero residual.
        grid=test.table(meter,items)
        prev=None
        for k,labels in grid(interval,[0,1,2],16//h):
            cases+=1
            check(labels=={0:1 if k>0 else -1,1:-1 if k>0 else 1,2:0},'endpoints')
            # Per evaluation, a radius seed, micro zero, powers 2..ticks and all blocks.
            t=min(32,d)
            check(len(trace)==t+2+d//32 and trace[1]==Q,('layout',h,d,k,len(trace)))
            r=trace[0]
            if abs(k)==1:
                base=r
                l,b=a.step(k)
                seed=max(seed,abs(M*r-Q*l),abs(M*r-Q*b))
            else:
                check(r==base*prev//Q,'radius recurrence')
            prev=r
            micro=[Q,r]+trace[2:t+1]
            blocks=trace[t+1:]
            check(blocks[0]==Q,'unit')
            check(all(micro[i]==micro[i-1]*r//Q for i in range(2,t+1)),'micro floor')
            check(all(blocks[j]==blocks[j-1]*micro[-1]//Q for j in range(1,len(blocks))),
                  'macro floor')
            l=b=M
            lo,hi=a.step(k)
            for i in range(d+1):
                prod=blocks[i//32]*micro[i%32]
                e=max(abs(M*prod-Q*Q*l),abs(M*prod-Q*Q*b))
                if e>worst:
                    worst=e
                    at=(h,k,i)
                check(e<Q*M<<26,('power bound',h,k,i))
                hit[4096+k*i]=1
                tests+=1
                l,b=l*lo//M,a.ceil(b*hi,M)
            max_offset[k]=max(max_offset.get(k,0),d)
            largest=max(largest,max(blocks).bit_length())
            trace.clear()
        operand=max(operand,meter.mul_width)
        bits=max(bits,meter.width)
    check(all(hit) and seed<2*M and len(max_offset)==32,'coverage')
    check(all(v==256*(16//abs(k)) for k,v in max_offset.items()),'legal offsets')
    check(operand==510 and bits<=1023,'width extrema')
    return dict(ray_spans=len(spans),radials=cases,power_checks=tests,
                unique_radius_offset=sum(d+1 for d in max_offset.values()),
                effective_exponents=sum(hit),range=[-4096,4096],
                max_composed_ticks_upper=a.ceil(worst,Q*M),upper_location=at,
                seed_millionths_of_tick=a.ceil(seed*10**6,M),macro_bits=largest,
                max_operand=operand, max_result=bits)


def build(degree,ray,coeff,anchors,late=False,prior=False,nonboundary=False):
    # A controlled residual with four radial roots. Retain raw rows for regrouping.
    poly={0:1}
    for _ in range(degree):
        poly=a.times(poly,{0:1,1:-1})
    for b,c in ([(5,6)] if late else [(16,17)])+[(3,4),(1,2),(1,3)]:
        poly=a.times(poly,{60:b,0:-c})
    data=[]
    for j,r in sorted(poly.items()):
        n=4*a.ceil(abs(r),252)
        t=[alpha*n//4+sgn*r for sgn,alpha in zip(coeff,anchors)]
        data.append((j-120,int(j==0),(n,*t)))
    n=2048-sum(row[0] for _,_,row in data)
    if prior:
        n-=4
        data.append((0,8,(4,0,-1,0,0)))
    pad=[alpha*n//4 for alpha in anchors]
    if prior or nonboundary:
        pad[1]+=1
    data.append((0,7,(n,*pad)))
    raw=bytearray()
    for x,y,row in sorted(data):
        u,v=ray
        x,y=(y,x) if u==0 else (x-v*y,y)
        count=row[0]
        for i in range(count):
            fields=[x,y,*(z//count+int(i<z%count) for z in row[1:])]
            check(max(map(abs,fields))<=128,'tick')
            raw.extend(sum((c+128)<<(9*j) for j,c in enumerate(fields)).to_bytes(7,'little'))
    check(len(raw)==14336,'length')
    raw=bytes(raw).ljust(20480,b'\0')
    s=a.ck.make(raw)
    check(s.n==len(data) and a.ck.make(raw)==s,'trusted rebuild')
    return s


def side(k,degree,late):
    l,h=a.step(k)
    x=y=M
    for _ in range(60):
        x,y=x*l//M,a.ceil(y*h,M)
    pos=not(k>0 and degree%2)
    for b,c in ([(5,6)] if late else [(16,17)])+[(3,4),(1,2),(1,3)]:
        check(b*x>c*M or b*y<c*M,'sign reference')
        if b*y<c*M:pos=not pos
    return pos


def cases():
    single=(1,0,0,0)
    neg=(-1,0,0,0)
    all_lanes=(1,-1,1,-1)
    zeros=(0,0,0,0)
    copies=(0,0,257,-257)
    yield 'even',2,(1,0),single,zeros,{}
    yield 'positive_mid',3,(0,1),single,(257,0,0,0),{}
    yield 'negative_mid',2,(1,0),neg,(-257,0,0,0),{}
    yield 'negative',3,(1,0),neg,zeros,{}
    yield 'siblings',3,(1,0),all_lanes,copies,{}
    yield 'siblings_even',2,(1,0),all_lanes,copies,{}
    yield 'keep_identity',3,(1,0),single,zeros,dict(prior=True)
    yield 'ineligible_neighbor',2,(1,0),single,zeros,dict(nonboundary=True)
    yield 'four_changes',2,(1,0),single,zeros,dict(late=True)
    yield 'positive_diagonal',3,(1,1),all_lanes,copies,{}
    yield 'negative_diagonal',2,(1,-1),all_lanes,copies,{}


def records():
    results={}
    tags=set()
    for label,d,ray,coeff,anchors,opts in cases():
        obj=build(d,ray,coeff,anchors,**opts)
        ev,notes=a.sign.prepare(obj)
        old,old_bill=a.crest.extra(obj,ev,notes)
        new,bill=tide.extra(obj,ev,notes)
        base=list(a.sign.proofs(ev.seal.packet))
        after=list(a.sign.proofs(new.packet))
        check(base==after[:len(base)] and list(a.ck.decode(new.packet))==
              list(a.ck.decode(obj.packet)),'preservation')
        check(len({(j,u,v) for j,o,e,u,v,t,c in after})==len(after),'duplicate')
        check(tide.extra(obj,ev,notes,bill['total'])==(new,bill),'exact cap')
        cuts=[]
        if bill['additional']:
            for limit in (ev.fee,bill['total']-1):
                packet,short=tide.extra(obj,ev,notes,limit)
                prior=list(a.sign.proofs(packet.packet))
                check(short['status']=='spent' and short['denied'] and short['total']<=limit,
                      'short status')
                check(len(prior)>=len(base) and prior==after[:len(prior)],'partial proof')
                cuts.append(len(prior))
        active=[j for j in range(4) if not obj.fixed&(1<<j)]
        meter=a.Meter(1400000)
        generated=tide.ray(meter,meter.op,obj,*ray,active)
        # Oblique cases may already have inherited proofs. Exercise the new
        # producer on this declared direction independently, not as an override.
        packet=a.sign.pack(obj,[(j,o,e,*ray,t,moves)
                               for j,(o,e,t,moves) in generated.items()])
        oracle_calls=mapped=0
        for j,sgn in enumerate(coeff):
            if not sgn:
                if opts.get('prior') and j==1:check(generated[j]==(0,0,0,()),'identity')
                else:check(j not in generated,'false candidate')
                continue
            val={}
            expected=[]
            for direction in (1,-1):
                last=None
                for r in range(1,1+16//sum(map(abs,ray))):
                    k=direction*r
                    pos=side(k,d,opts.get('late',False)) ^ (sgn<0)
                    val[k]=pos
                    oracle_calls+=1
                    if last is not None and last!=pos:expected.append(k)
                    last=pos
            if len(expected)>3 and 0 in ray:
                check(j not in generated and not after,'four interior cuts')
                continue
            o,e,t,moves=generated[j]
            tag=(1 if val[-1] else -1)*(2 if val[-1]==val[1] else 1)
            check((o<<e)==anchors[j]*512 and t==tag and tuple(expected)==moves,
                  ('ray',label,j))
            tags.add(t)
            if 0 in ray:
                check(any(entry[0]==j for entry in after),'missing lane')
                actual=new.packet
            else:
                actual=packet.packet
            for k,pos in val.items():
                for f in (105,348,816):
                    for displacement in (-1,0,1,2):
                        a.exact_side(actual,ray,k,pos,anchors[j],f,displacement,j)
                        mapped+=1
        if label=='keep_identity':
            check(len(base)==1 and base[0][5]==0,'identity survived')
        if label.startswith('siblings'):
            check(len(after)==4 and len(cuts)==2 and cuts==[0,3],'reuse')
        results[label]=dict(wire=obj.raw,sites=obj.n,prior_fee=ev.fee,
            base=base,crest=list(a.sign.proofs(old.packet)),crest_add=old_bill['additional'],
            tide=after,tide_extra=bill,ray_price=meter.credits,
            prior_and_one_short_accepted_terms=cuts,side_comparisons=oracle_calls,
            synthetic_consumer_calls=mapped)
    check(tags=={-2,-1,1,2},'all tags')
    return results


def price(h):
    # Conservative full four-lane bound, including issue costs per direction.
    d=256*h
    p=min(d+1,1024)
    r=16//h
    blocks=1+d//32
    control=4+16*1024+4*15+20*p+4+10
    radius=2*1350+2*37*(r-1)
    per=20+37*(31+blocks-1)+60*p+136*blocks+44
    return control+radius+2*r*per+4*(3+8+5*14)


def pressure():
    rows={}
    for h in (1,2,3,4,8,16):
        u,v=(1,0) if h==1 else (h-1,1)
        count=min(512,128*h)
        raw=bytearray()
        for t in range(1,count+1):
            s=t*128*h//count
            x=min(128,s//u)
            y=s-u*x
            for sign in (-1,1):
                vals=(sign*x,sign*y,sign*128,-sign*128,sign*128,-sign*128)
                raw.extend(sum((v+128)<<(9*j) for j,v in enumerate(vals)).to_bytes(7,'little')
                           *(1024//count+int(t<=1024%count)))
        check(len(raw)==14336,'pressure rows')
        obj=a.ck.make(bytes(raw).ljust(20480,b'\0'))
        check(obj.n==count*2 and obj.fixed==0,'pressure sites')
        m=a.Meter(1400000)
        data=tide.ray(m,m.op,obj,u,v,[0,1,2,3])
        check(data=={j:(0,0,1 if j%2 else -1,()) for j in range(4)},'pressure tags')
        check(m.credits<=price(h) and m.mul_width<=510 and m.width<=1002,'pressure budget')
        rows[h]=dict(wire=obj.raw,sites=obj.n,blocks=8*h+1,span=256*h,
                     ray_only=m.credits,multiplier=m.mul_width,bits=m.width)
    return rows


def bounds():
    check(512*512**97*math.factorial(97)+1022*Q < 1022*512**97*math.factorial(97),'seed error')
    check(2719**8 < 3000*1000**8 and 8192*101<Q,'exp majorant')
    check(3*4096*3000*101 < 100*2**26,'tree bound')
    check((2**29)*(2**26)+129<2**62,'guard')
    scratch=4097*2+1024*18+15872+33*122+1024+8192+1024
    check(scratch<=65536,'logical scratch')
    copies=16*4*6
    prices=[price(h) for h in range(1,17)]
    check(copies+max(prices)<1400000,'fresh ceiling')
    return dict(absolute_error_below=2**55+129,edge=2**62,
                positive_mass_limit=2**28,incoming_queue_limit=copies,
                single_ray_max=max(prices),single_ray_including_queue=max(prices)+copies,
                scratch_bytes=scratch)


def main():
    return dict(source_inventory=a.sha((HERE/'sources.sha256').read_bytes()),bounds=bounds(),
                numerical=arithmetic(),controls=records(),pressure=pressure())


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
