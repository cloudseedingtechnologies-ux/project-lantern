"""Separate synthetic wire parser and exact differential tariff for Strand."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from math import isqrt
import sys, json, struct

H = Path(__file__).resolve().parent
ROOT = H.parent
if ROOT.name=='strand_audit' and not (ROOT/'strand7').is_dir() and H.name=='deliver':
    ROOT=ROOT.parent
sys.path[:0]=[str(ROOT/'strand7'),str(ROOT/'demand6/oracle')]
import wire,tariff,bill,branch,fold,physical

def need(ok,why):
    if not ok: raise ValueError(why)

def digest(b):
    return sha256(b).hexdigest()

def material(data):
    out=bytearray()
    for k,(n,*v) in sorted(data.items()):
        need(n>0 and len(v)==4 and max(map(abs,v))<=128*n,'fixture range')
        for j in range(n):
            parts=[(-1 if x<0 else 1)*max(0,min(128,abs(x)-128*j)) for x in v]
            out.extend(struct.pack('<5h',k,*parts))
    need(len(out)==20480,'physical length')
    return bytes(out)

def fixtures():
    yield 'zero-wide',{128:(2048,0,0,0,0)}
    yield 'single-end',{-128:(2048,262144,-262144,0,1)}
    yield 'eight-heavy',{i:(256,32768,-32768,0,i) for i in (-128,-112,-88,-1,1,77,110,128)}
    yield 'repeat-256',{i:(n,128*n,-127*n,0,-n) for i,n in
                        [(i,7) for i in range(-128,128)]+[(128,256)]}
    for n in (7,8,9):
        x={10*i-31:(21,-3*i,2*i,-5*i,i+11) for i in range(1,n+1)}
        x[128]=(2048-n*21,-30,20,-50+int(n==9),100)
        yield 'signed-link-%d'%n,x
    big={k:(16,13+j,2*j+1,32,-k) for j,k in enumerate(
          (-128,-122,-121,-118,-111,-79,-59,-41,-1,0,1,2,3,16,17,18,89,119,120,127,128))}
    big[0]=(2048-16*(len(big)-1),-9801,221,0,10000)
    yield 'gaps',big
    # Exactly 508 bytes with Branch. Four equal singletons become one group, saving five.
    keys=[-34,-33,-32,-26,-25,-17,-16,-15,-13,-12,-11,-9,-5,-4,0,1,
          7,8,9,10,13,14,15,17,18,21,23,25,28,31]
    for tag in (511,512,513,518,519):
        x={}
        for j,k in enumerate(keys):
            n=53+j if j<29 else 2048-sum(range(53,82))
            u=4 if tag<518 and j<4 else j+1
            v=17 if tag<=512 and j<2 else j+16
            z=42 if tag==511 and j<2 else j+41
            w=-u if tag==519 else j+101
            x[k]=(n,u,v,z,w)
        yield ('alias-rescues-page' if tag==519 else 'attempt-%d'%tag),x
    # A first moment of interest near one subnormal unit at q = ±1.
    for t in (1,4):
        p=[1]
        for gap in [1]*12+[t]:
            p=[a-b for a,b in zip([0]*gap+p,p+[0]*gap)]
        x={i-128:[max(1,(abs(v)+31)//32),-3*v,2*v,-v,4*v] for i,v in enumerate(p)}
        x[-128][0]+=2048-sum(r[0]for r in x.values())
        yield 'small-%d'%t,x
    # A high-contact numerator with a partial or full suffix to skip.
    y=[1]
    for i in range(34):
        t=i%10+1
        y=[a-b for a,b in zip([0]*t+y,y+[0]*t)]
    counts=[4*max(1,(abs(v)+251)//252) for v in y]
    counts[0]+=2048-sum(counts)
    x={}
    for i,(r,v)in enumerate(zip(counts,y)):
        m=257*(r//4)
        x[i-128]=(r,-m+v,m-v,-m-v,m+v)
    yield 'midpoint',x

    yield 'grid-cross-1',{j:(47+j if j<32 else 95,j,j+12,2*j+1,j-61)for j in range(1,33)}
    yield 'grid-cross-2',{j:(256 if j>62 else 175 if j>=61 else (j+1)//2,j,j+12,2*j+1,j-66)
                          for j in range(1,66)}
    for case in ('max-grid','max-attempt','fits-last-byte','over-last-byte'):
        missing=[] if case=='max-grid'else [-12,12]
        keys=[k for k in range(-128,129)if k not in missing]
        n=len(keys)
        c=[1]*(n-67)+[t for t in range(2,33)for _ in range(2)]+[33]+[256]*3+[3+len(missing)]
        x={}
        for j,(k,a) in enumerate(zip(keys,c,strict=True)):
            v=[z-128+int(z>=128)for z in ((j+i)%256 for i in range(4))]
            if case=='fits-last-byte' and j<23:v[0]=-128
            if case=='over-last-byte':
                if j<22:v[0]=-128
                elif j==23:v[0]=-106
            x[k]=(a,*v)
        yield case,x

def schedule(occupied):
    # Sets define the two competing plans. Both use only same-sign parents.
    t=sorted(i for i in occupied if i>=2)
    cover=set(t)
    while True:
        parents={a for k in cover for a in (k//2,(k+1)//2) if a>=2}
        if parents<=cover:break
        cover.update(parents)
    original=[(k,k//2,(k+1)//2) for k in sorted(cover)]
    simple=[]
    last=min(11,max(t,default=1))
    for i in range(2,last+1):
        simple.append((i,i-1,1))
    for v in t:
        while last<v:
            step=min(11,v-last)
            simple.append((last+step,last,step))
            last+=step
    keep=min((simple,original),key=len)
    n=next((j for j,(v,_,_)in enumerate(keep) if v!=j+2),len(keep))
    actual=[(i,i-1,1) for i in range(2,n+2)]+keep[n:]
    return original,n,actual

def columns(data,method):
    normal={k+128:r for k,r in sorted(data.items()) if k!=128 and r[0]<256}
    wide=[(k+128,*r) for k,r in sorted(data.items()) if k+128 not in normal]
    direct={}
    lanes=[]
    links=cost=size=0
    for j in range(5):
        pos=[i for i,r in normal.items() if r[j]]
        if method!='Local' and j and len(pos)>=8:
            src=normal[pos[0]]
            a=src[j]
            identity=next(((u,a,src[u]) for u,amt in direct.items() if amt==len(pos) and src[u]
                           and all(r[u]*a==r[j]*src[u] for r in data.values())),None)
            if identity is not None:
                links+=1<<j
                size+=9
                cost+=10
                lanes.append(identity)
                continue
        direct[j]=len(pos)
        groups={}
        for k in pos:
            groups.setdefault(normal[k][j],[]).append(k)
        ordered=sorted(groups,key=lambda t:t%(1<<21))
        singles=[(v,groups[v][0]) for v in ordered if len(groups[v])==1]
        many=[(v,groups[v]) for v in ordered if len(groups[v])>1]
        lanes.append((singles,many))
        cost+=len(pos)+2*len(groups)+3*len(wide)
        size+=4+(2+bool(j))*len(groups)+sum(len(g)for v,g in many)
    return wide,lanes,links,cost,size+20*len(wide)

def parse(buf,data,method):
    need(type(buf)is bytes and len(buf)==15872,'packet size')
    J=len(data)
    grid=method=='StrandGrid'
    items=sorted((k+128,tuple(v)) for k,v in data.items())
    z=sum(1<<(j-1) for j in range(1,5) if not any(r[j] for r in data.values()))
    t=sum(1<<(j-1) for j in range(1,5) if all(
        r[0]*sum(v[j]for v in data.values())==2048*r[j] for r in data.values()))
    mag=sorted({abs(k)for k in data if k})
    p=[schedule([k*s for k in data])for s in (-1,1)]
    old=sum(len(r[0])for r in p)
    nodes=sum(len(r[2])for r in p)
    skip=sum(r[1]for r in p)
    wide,lanes,links,cost,body=columns(data,method)
    need(len(wide)<=8 and cost<=15*J,'structural bound')
    attempt=(13+len(mag)if grid else 15+3*(nodes-skip))+body
    dense=6+3*old+(101*J+7)//8
    cap=512*((dense+511)//512)
    fallback=not grid and attempt>cap
    size=dense if fallback else attempt
    need(size<=4443 and not any(buf[size:]),'padding')
    offset=0
    def read(n,sgn=False):
        nonlocal offset
        offset+=n
        need(offset<=size,'overrun')
        return int.from_bytes(buf[offset-n:offset],'little',signed=sgn)
    tag=read(2)
    need((read(1),read(1))==(z,t),'masks')
    links_at=[]
    if fallback:
        need(tag==J and [read(1),read(1)]==[len(r[0])for r in p],'fallback label')
        for initial,_,_ in p:
            for row in initial:
                need(tuple(read(1) for _ in range(3))==row,'fallback plan')
        raw=read(size-offset)
        for slot,(mass,*v) in items:
            need((raw&511,(raw>>9)&4095)==(slot,mass),'dense key')
            for j,a in enumerate(v):
                need((raw>>(21+20*j))&1048575==a%1048576,'dense value')
            raw>>=101
        need(raw==0,'terminal padding')
    else:
        need(tag==size+(0 if grid else 32768),'compact tag')
        need((read(2),read(2))==(128+max(data),128-min(data)),'suffix endpoints')
        expect=[0,0,len(mag)] if grid else [len(r[2])for r in p]+[0]
        need([read(1) for _ in range(5)]==expect+[len(wide),links],'header')
        if grid:
            need([read(1)for _ in mag]==mag,'magnitudes')
        else:
            need([read(1),read(1)]==[r[1]for r in p],'prefix')
            for sign,(_,n,s)in zip((-1,1),p):
                available={0,1}
                for j,(u,a,b)in enumerate(s):
                    need(a in available and b in available and u==a+b and u not in available,'schedule')
                    if j>=n:
                        need([read(1)for _ in range(3)]==[u,a,b],'triple')
                    available.add(u)
                need(all(k*sign in available for k in data if sign*k>0),'schedule coverage')
        for k,n,*values in wide:
            need((read(2),read(2))==(k,n)and [read(4,True)for _ in values]==values,'wide row')
        for j,rec in enumerate(lanes):
            if links>>j&1:
                links_at.append(offset)
                need((read(1),read(4,True),read(4,True))==rec,'rational link')
                continue
            one,many=rec
            need([read(2),read(2)]==[len(one),len(many)],'bucket sizes')
            for v,i in one:
                need((read(2,True)if j else read(1))==v and read(1)==i,'single')
            for v,slots in many:
                need((read(2,True)if j else read(1))==v,'group value')
                need(1+read(1)==len(slots) and [read(1)for _ in slots]==slots,'group sites')
    need(offset==size,'trailing data')
    return dict(keys=J,wide=len(wide),mag=len(mag),attempt=attempt,capacity=cap,used=size,
                dots=15*J if fallback else cost,old=old,cut=nodes,n=old if fallback else nodes,
                implicit=skip,reuse=int(fallback),links=links_at)

def transition_cost(step):
    # Independent tariff for each high transition. Compute the next pair in one
    # unrestricted product, following the frozen Q656 walk, not the split kernel.
    H=1<<328
    u,v=divmod(step,H)
    value=H*H
    prices=[]
    for _ in range(256):
        a,b=divmod(value,H)
        c=b*v
        d=a*v+b*u
        e=d+(c>>328)
        z=a*u+(e>>328)
        bits=int.bit_length
        wide=sum(bits(i)+bits(j)>511 for i in (a,b) for j in (u,v))
        wide+=sum(bits(x)>511 for x in (c,e,z,z))
        wide+=sum(max(bits(i),bits(j))>511 for i,j in ((a*v,b*u),(d,c>>328),(a*u,e>>328)))
        prices.append(15+2*wide)
        value=value*step>>656
        need(value==z,'walk')
    return prices

def predicted(info,method,data,q,stage,fees):
    if stage=='mask' or info['reuse']:
        return 0
    J=info['keys']
    k=info['old']
    low=7*(k-info['n'])
    if method=='StrandGrid':
        low=14+7*k+J-8-4*info['mag']
    dot=15*J-info['dots']
    need(min(low,dot)>=0,'low work')
    if stage=='ordinary':
        return low+dot
    need(stage in ('marked','refined'),'stage')
    final=max(1,128+max(data)if q>0 else 128-min(data))
    saving=fees[0]+sum(fees[final:])-3
    need(saving==28+37*(256-final),'step savings')
    return low+3*dot+saving

def layout_bounds():
    maxima=[0]*4
    buckets=[0]*8
    for J in range(1,258):
        for W in range(min(8,J)+1):
            extra=2048-J-255*max(0,W-1)
            if extra<0:continue
            m=min(J-W,1+isqrt(4*extra+3))
            fixed=33+13*J+7*W+m
            raw=fixed+3*254
            grid=fixed+min(J,128)
            cut=fixed+2+3*116*min(2,257-J)
            low=6+3*max(0,J-3)+(101*J+7)//8
            dense=6+3*254+(101*J+7)//8
            maxima=[max(a,b)for a,b in zip(maxima,(grid,raw,cut,dense))]
            b=(low-1)//512
            buckets[b]=max(buckets[b],grid)
    need(maxima==[3595,4229,4139,4013] and all(a<=512*(i+1+(i<2))for i,a in enumerate(buckets)),'capacity')
    return dict(grid=3595,temporary=4229,compact=4139,dense=4013,delivered=4096,grid_by_min_records=buckets)

def setup_price(data,method):
    J=len(data)
    base=30720+257
    items=[r for k,r in sorted(data.items())]
    for j in range(1,5):
        for row in items:
            base+=1
            if row[j]:break
        else:base+=3
        for row in items:
            base+=5
            if row[0]*items[0][j]!=row[j]*items[0][0]:break
        else:base+=3
    old=0
    rewriting=2*J+1
    for sign in (-1,1):
        live=[sign*k for k in data]
        targets=sorted(t for t in live if t>=2)
        orig,n,ops=schedule(live)
        old+=len(orig)
        rewriting+=2+2*n+int(n!=len(ops))
        if targets:
            rewriting+=2+len(targets)
            y=11
            for k in targets:
                if k>y:
                    rewriting+=2+3*((k-y-1)//11)
                    y=k
    grid=method=='StrandGrid'
    plan=J+128 if grid else J+sum(k<0 for k in data)+254+2*old
    normal=[r for k,r in sorted(data.items())if k!=128 and r[0]<256]
    cost=base+plan+2*J-int(128 in data)+2+4*len(normal)
    direct=[]
    for j in range(5):
        col=[x for x in normal if x[j]]
        found=False
        if j and method!='Local':
            cost+=1
            if len(col)>=8:
                for i,w in direct:
                    cost+=1
                    if w==len(col):
                        cost+=1
                        if col[0][i]:
                            for v in items:
                                cost+=5
                                if v[j]*col[0][i]!=v[i]*col[0][j]:break
                            else:
                                found=True
                                cost+=2
                                break
        if not found:
            direct.append((j,len(col)))
            cost+=len(col)+len({v[j]for v in col})
    return cost+(0 if grid else rewriting)

def verify_grid():
    # For a fixed tick and sign, multiplication of nonnegative inputs is monotone.
    # Minimize over all parent splits to cover all legal multiplication orders.
    K=1<<274
    fees={}
    for q,step in enumerate(branch._STEPS,1):
        a,b=physical.exponential(q)
        need(a>>(physical.WIDTH-656)==step==b>>(physical.WIDTH-656),'public step')
        u=step>>382
        for sign,root in ((1,u),(-1,K*K//(u+1))):
            best=[K,root]
            for j in range(2,129):
                best.append(min(best[t]*best[j-t] for t in range(1,1+j//2))>>274)
            for k,z in enumerate(best):
                lo,hi=physical.exponential(sign*q*k)
                need(1<<268<z<1<<280 and
                     lo>>(physical.WIDTH-250)==z>>24==hi>>(physical.WIDTH-250),'schedule floor')
        v=transition_cost(step)
        need(v==[31]+[37]*255,'all transition prices')
        fees[q]=v
    need(len(fees)==16,'root count')
    return fees

def main():
    cases={}
    max_temp=0
    session=fold.Session()
    ticks=[x for x in range(-16,17) if x]
    charges=verify_grid()
    tests=Counter()
    rejected=[]
    def reject(label,fn,*args):
        try:fn(*args)
        except ValueError:rejected.append(label)
        else:raise ValueError('accepted mutation '+label)
    def alter(packet,i):
        return packet[:i]+bytes([packet[i]^1])+packet[i+1:]
    for name,data in fixtures():
        raw=material(data)
        old=branch.Client(raw)
        original=physical.group(raw)
        arms={}
        cases[name]=dict(raw=digest(raw),arms=arms)
        baseline={}
        for q in ticks:
            bounds=physical.intervals(*original,q)
            nearest,ties=physical.nearest(bounds)
            target=physical.decision(bounds,nearest)[0]
            p=bill.charged(old.packet,q,'Branch102')
            w=tuple(nearest) if target=='YES' else ()
            need((p['outcome'],p['words'])==(target,w),'physical reference '+str((name,q)))
            tests['truth_'+target]+=1
            tests['stage_'+p['stage']]+=1
            baseline[q]=p
        for method in ('Local','Strand','StrandGrid'):
            grid=method=='StrandGrid'
            table=session if grid else None
            public=table.public if grid else None
            pk,s=tariff.setup(raw,method)
            r=parse(pk,data,method)
            need(setup_price(data,method)==s['setup'],'setup '+str((name,method,setup_price(data,method),s['setup'])))
            if not grid:
                initial=wire.reader.seal(raw,method)
                max_temp=max(max_temp,int.from_bytes(initial[:2],'little'))
            if name in ('fits-last-byte','over-last-byte','max-attempt') and not grid:
                need(r['attempt']==dict(zip(('fits-last-byte','over-last-byte','max-attempt'),(4096,4097,4139)))[name],'last-page edge')
            if name=='max-grid':
                need(int.from_bytes(old.packet[:2],'little')==257 and r['old']==254,'dense peak')
                need((r['used']==3595 if grid else r['capacity']==4096),'grid maximum')
            need((r['attempt'],r['reuse'],r['used'])==(s['attempt'],s['reuse'],s['bytes_used']),'attempt record')
            if name.startswith('attempt-')and not grid:
                need(r['attempt']==int(name.split('-')[1]) and r['capacity']==512,'boundary fixture')
            if name=='alias-rescues-page':
                need(bool(r['reuse'])==(method=='Local'),'alias fallback')
            if r['reuse']:
                need(pk==old.packet,'fallback bytes')
                tests['packet_reuses']+=1
            if not grid:
                need(r['used']<=r['capacity'],'records')
            if method=='Strand' and name in ('signed-link-8','midpoint','attempt-513'):
                pos=r['links'][0]+5 if r['links'] else len(pk)-1
                reject(name+' parser mutation',parse,alter(pk,pos),data,method)
                reject(name+' client mutation',wire.Client,raw,method,None,alter(pk,pos))
            if name=='gaps' and method=='Strand':
                for pos,label in [(0,'length'),(1,'tag'),(5,'high endpoint'),(13,'chain')]:
                    reject(label,parse,alter(pk,pos),data,method)
                reject('truncated packet',parse,pk[:-1],data,method)
                reject('wrong input',wire.Client,alter(raw,2),method,None,pk)
            if name=='signed-link-8' and method=='Strand':
                need(len(r['links'])==2,'rational link threshold')
            if name=='signed-link-9' and method=='Strand':
                need(len(r['links'])==1,'wide mismatch')
            client=wire.Client(raw,method,table,pk)
            rows=[]
            for q in ticks:
                base=baseline[q]
                ans=client.ask(q)
                z=tariff.charged(pk,q,method,public)
                for k in ('box','outcome','words','stage','route','core','attempts'):
                    need(z[k]==base[k],'differential '+str((name,method,q,k)))
                need((ans.outcome,ans.words,ans.route)==(base['outcome'],base['words'],base['route']),'plain')
                need(z['denied']is None and z['peak_result']<=1023 and z['peak_multiplier']<=511,'width')
                credit=base['credits']-z['credits']
                pages=base['pages']-z['pages']
                need(credit==predicted(r,method,data,q,z['stage'],charges[abs(q)]),'cost '+str((name,method,q,credit)))
                need(credit>=0 and (grid or pages>=0),'dominance')
                if grid and pages<0:
                    need(pages==-1 and name.startswith('grid-cross-'),'grid exception')
                    tests['grid_extra_reads']+=1
                need(z['pages']==(1 if z['stage']=='mask' else (r['used']+511)//512),'read count')
                if abs(q)==1:
                    need(tariff.charged(pk,q,method,public,z['credits'])==z,'exact cap')
                    tests['exact_caps']+=1
                    for cap in (0,z['credits']-1):
                        y=tariff.charged(pk,q,method,public,cap)
                        need(y['outcome']=='HOLD' and not y['words'] and y['denied'] and y['credits']<=cap,'refusal')
                        tests['denials']+=1
                tests[method+'_equal_cost' if not credit else method+'_saving']+=1
                rows.append([q,z['outcome'],z['words'],z['credits'],z['pages'],credit,pages,z['stage']])
            arms[method]=dict(packet=digest(pk),attempt=r['attempt'],used=r['used'],fallback=r['reuse'],
                links=len(r['links']),wide=r['wide'],nodes=r['n'] if not grid else 0,
                min_credit_saving=min(x[5] for x in rows),max_credit_saving=max(x[5]for x in rows),
                min_record_saving=min(x[6]for x in rows),query_sha256=digest(json.dumps(rows,separators=(',',':')).encode()))
    need(max_temp==4229 and tests['grid_extra_reads']==64,'maximum witnesses')
    need(tests['packet_reuses']==9 and tests['stage_marked'] and tests['stage_refined'],'edge coverage')
    print(json.dumps(dict(status='PASS',bounds=layout_bounds(),cases=cases,checks=tests,grid=dict(nonzero=4096,steps=16,prices=[31,37]),negative=rejected),sort_keys=True,indent=2))

if __name__=='__main__':
    main()
