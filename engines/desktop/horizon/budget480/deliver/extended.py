"""Optional precalculated projection. Exact Q496 floors give Q487 weights and F349 signed centers."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256
import json
V=run_path(str(Path(__file__).resolve().with_name('verify.py')))
M=V['M']
Meter,Stop,need,box,gate,ratio,table,capmax=(M[k]for k in ('Meter','Stop','need','enclosure','gate','signed_ratio','rom_table','CAP'))
R,Q,F=496,487,349
STEP=2*R-Q

def narrow(sites):
    # 4-bit width tag and the count's complete t+1 bits, including leading 1.
    buf=bytearray(len(sites).to_bytes(2,'little'))
    pos=n=0
    def add(x,bits):
        nonlocal pos,n
        pos|=(x&((1<<bits)-1))<<n
        n+=bits
        while n>=8:
            buf.append(pos&255)
            pos>>=8
            n-=8
    for x,y,c,*v in sites:
        t=c.bit_length()-1
        need(0<=t<=11 and abs(x)<=128 and abs(y)<=128 and len(v)==4 and all(abs(s)<=128*c for s in v),'values')
        add(x,9)
        add(y,9)
        add(t,4)
        add(c,1+t)
        for w in v:add(w,9+t)
    if n:buf.append(pos)
    return bytes(buf)

def unpack(buf):
    p=2
    rem=n=0
    def get(bits,signed):
        nonlocal p,rem,n
        while n<bits:
            need(p<len(buf),'short')
            rem|=buf[p]<<n
            p+=1
            n+=8
        w=rem&((1<<bits)-1)
        rem>>=bits
        n-=bits
        return w-(1<<bits) if signed and w>>(bits-1) else w
    j=int.from_bytes(buf[:2],'little')
    need(1<=j<=1023,'length')
    sites=[]
    for _ in range(j):
        x=get(9,True)
        y=get(9,True)
        t=get(4,False)
        need(t<=11,'tag')
        c=get(1+t,False)
        need(c.bit_length()==1+t,'count')
        sites.append((x,y,c,*(get(9+t,True)for _ in range(4))))
    need(p==len(buf) and rem==0 and sum(r[2]for r in sites)==2048 and narrow(sites)==buf,'packet')
    return sites

def axis(op,a):
    u=[0]*257
    for i in range(1,129):
        u[128+i]=op('Add',u[127+i],a)
        u[128-i]=op('Sub',u[129-i],a)
    return b''.join(x.to_bytes(2,'little',signed=True)for x in u)

def startup():
    m=Meter(8195)
    pool={i:axis(m.op,i) if i else bytes(514)for i in range(-16,17)}
    for i,t in pool.items():
        need(len(t)==514 and all(tick(t,x)==i*x for x in range(-128,129)),'products')
    for n,s in ((1,F-1),(1,F),(15,F)):m.op('LShift',n,s)
    need(m.credits==8195,'startup')
    weights=table(R)
    for i,z in enumerate(weights):
        need(z==int.from_bytes(M['BANK'][83*i+20:83*i+83],'little'),'q496')
    return pool,weights,dict(axis=sum(len(s)for s in pool.values()),weights=129*63,
        axis_sha256=sha256(b''.join(pool.values())).hexdigest(),public_init=M['init']['start']+m.credits)

def tick(t,x):
    q=2*(x+128)
    return int.from_bytes(t[q:q+2],'little',signed=True)

def weight(op,s,weights,r,q):
    u=weights[op('RShift',s,6)+32]
    v=weights[op('BitAnd',s,63)+65]
    return op('RShift',op('Mult',u,v),2*r-q)

def grid(r,q,f):
    w=table(r)
    loss=worst=peak=mul=0
    dg=sha256()
    for s in range(-2048,2049):
        m=Meter(9)
        y=weight(m.op,s,w,r,q)
        l,h=box(s)
        need(y>0 and y*M['U']<=l<<q,'direction')
        v=(1<<q)-y*M['U']//h
        if v>loss:loss,worst=v,s
        peak=max(peak,m.width)
        mul=max(mul,m.mul_width)
        dg.update(y.to_bytes((q+13)//8,'little'))
    need(loss<=56 and (56<<(132+f))<(1<<q)-56,'analytic')
    return dict(R=r,Q=q,F=f,shift=2*r-q,worst=worst,scaled_ceiling=loss,items=4097,
              peak=peak,mul=mul,sha256=dg.hexdigest())

def run(sites,a,b,mode,pool,weights,cap):
    m=Meter(cap)
    op=m.op
    seen={}
    class Power:
        def __getitem__(self,i):
            if i not in seen:
                m.debit('rom')
                seen[i]=weights[i]
            return seen[i]
    block=Power()
    def fetch(t):
        p=bytearray()
        for i in range(0,len(t),82):
            m.debit('rom')
            p.extend(t[i:i+82])
        return bytes(p)
    try:
        if mode=='rom':u,v=fetch(pool[a]),fetch(pool[b])
        elif mode=='table':u,v=axis(op,a),axis(op,b)
        else:need(mode=='direct','mode')
        j=len(sites)
        fixed={'direct':4*j,'rom':56,'table':512}[mode]
        g={}
        for x,y,*vals in sites:
            if mode=='direct':s=op('Add',op('Mult',x,a),op('Mult',y,b))
            else:s=op('Add',tick(u,x),tick(v,y))
            if op('Eq',g[s][0]if s in g else 0,0):g[s]=vals
            else:g[s]=[op('Add',i,k)for i,k in zip(g[s],vals)]
        p=len(g)
        need(m.credits==7*j-5*p+fixed,'projection')
        t=[0]*5
        live=[True]+[False]*4
        for s,vals in g.items():
            w=weight(op,s,block,R,Q)
            for i,x in enumerate(vals):
                if not live[i]:
                    if op('Eq',x,0):continue
                    live[i]=True
                t[i]=op('Add',t[i],op('Mult',w,x))
        need(m.credits<=7*j+19*p+fixed+4+4*len(seen)+(8 if p==1 else 0),'dot')
        need(m.credits<=7*j+19*p+fixed+520,'public')
        old=m.credits
        centers=[ratio(op,n,t[0],F)for n in t[1:]]
        need(m.credits-old<=88,'jam')
        old=m.credits
        y,words,route=gate(op,centers,F)if any(live[1:])else ('YES',[0]*4,'zero')
        need(m.credits-old<=245,'gate')
        need(m.credits+6<=7*j+19*p+fixed+859,'total')
        return dict(centers=centers,words=words,F=F,outcome=y,route=route,fee=m.credits,
            P=p,loads=len(seen),width=m.width,mul=m.mul_width)
    except Stop:return dict(outcome='HOLD',route='cap',fee=m.credits,words=[])

def samples():
    yield from V['probes']()
    for j in (892,910,918,954):
        rows=V['spread'](j,True)
        yield f'dense{j}',rows,(15,1)
        yield f'collision{j}',rows,(1,0)

def checks():
    pool,w,price=startup()
    stats=[]
    checked=deny=cuts=0
    for name,sites,(a,b) in samples():
        buf=narrow(sites)
        need(len(buf)<=7680 and unpack(buf)==sites,'format')
        row=dict(name=name,J=len(sites),bytes=len(buf))
        outcomes=[]
        for method in ('direct','table','rom'):
            ans=run(sites,a,b,method,pool,w,capmax)
            if ans['route']=='cap':
                need(not ans['words']and name.startswith('dense'),'unexpected denial')
                row[method]='denied'
                deny+=1
                continue
            checked+=1
            for cap in (0,ans['fee']-1,ans['fee']):
                result=run(sites,a,b,method,pool,w,cap)
                if cap==ans['fee']:need(result==ans,'exact')
                else:
                    need(result['route']=='cap'and not result['words'],'cut')
                    cuts+=1
            nw=V['independent'](sites,a,b,ans)
            row.update(P=ans['P'],nearest=nw,decision=ans['outcome'],gate=ans['route'],
                       width=ans['width'],mul=ans['mul'],loads=ans['loads'])
            row[method]=ans['fee']
            outcomes.append((ans['centers'],ans['words'],ans['outcome']))
        if outcomes:need(all(x==outcomes[0] for x in outcomes),'same results')
        stats.append(row)
    length=[]
    for j in (1,558,790,818,892,910,954,955):
        counts=M['worst'](j)
        sites=[(i//257-128,i%257-128,n,n,-n,-128*n,128*n)for i,n in enumerate(counts)]
        buf=narrow(sites)
        t=sum(n.bit_length()-1 for n in counts)
        need(len(buf)==(16+59*j+5*t+7)//8 and sites==unpack(buf),'width')
        length.append(dict(J=j,bytes=len(buf),visits=(len(buf)+511)//512,precalc=26*j+1371,
            lookup=26*j+915,query_scratch=4097*12+2*j+129*63+4096))
    need(length[-2]['bytes']<=7680<length[-1]['bytes'],'maximum')
    return dict(physical=stats,charged_calls=checked,denials=deny,negative_tests=cuts,
        pricing=price,layouts=length,grids=[grid(488,480,342),grid(494,486,348),grid(R,Q,F)])
if __name__=='__main__':print(json.dumps(checks(),indent=2,sort_keys=True))

