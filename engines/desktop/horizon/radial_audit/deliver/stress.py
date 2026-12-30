"""Post-freeze tests of a finite setup budget. Development data only.
Three diagonal finite-difference lanes precede, or follow, an order-77 contact.
The narrow translations shift every key together and leave the physical target unchanged.
"""
from pathlib import Path
import sys,lzma,json
from collections import Counter,defaultdict
from math import isqrt
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from audit import digest,wire,reader,require,truth,group,order,interval,dec,SCALE,square,packet,verify_claims
from controls import shape,expand

FIRST=('fb17e55f9b80c6f4585f1ffcadd54c562bc908f110e26f85c450363aea4e5f71',
       '0ec18757e59b4d4a0ce97a299563180e2ae1ae67a42f2f2ea5af9cc343c81999')
def residuals(path):
    data=lzma.decompress((path/'wires.xz').read_bytes())
    for lane in range(2):
        raw=data[20480*lane:20480*(lane+1)]
        require(digest(raw)==FIRST[lane],'control seal')
        coeff=Counter()
        for (x,y),v in wire(raw).items():
            coeff[15*x+y+2016]+=(v[2] if lane else 4*v[1]-257*v[0])
        require(sum(coeff.values())==0 and sum(map(abs,coeff.values()))==183420,'contact mass')
        yield coeff

def delta(steps):return dict(shape([(i,1,-1)for i in steps]))
def diagonal(n,old,new,offset):
    t=list(range(1,31-n))+list(range(1,n+1))
    t[t.index(old)]=new
    return {2+3*(offset+i):v for i,v in delta(t).items()}
def midpoint(z,shift):
    # The selected profiles vanish at the missing projected index 611.
    lanes=[diagonal(*s)for s in [(12,14,7,3),(11,18,5,1),(11,18,5,0)]]
    support=set(z)|{671}
    require(all(set(lane)<=support and all((k+shift)%3==0 for k in lane)for lane in lanes),'alignment')
    sites=[]
    for k in sorted(support):
        x,y=divmod(k+shift,3)
        c=1
        while (z[k]+257*c)%4 or abs(z[k]+257*c)>512*c:c+=1
        sites.append([x+y,x,c,[*(b.get(k,0)for b in lanes),(z[k]+257*c)//4]])
    return sites
def signed(z):
    rows=defaultdict(lambda:[0]*4)
    for j,(m,n)in enumerate([(19,11),(20,9),(18,12)]):
        t=list(range(1,m+1))+list(range(1,n+1))
        for i,v in delta(t).items():rows[i-128,i-128][j]=v
    for k,r in z.items():
        x,y=divmod(k-378,6)
        rows[x+y,x][3]=r
    items=[]
    for (x,y),v in rows.items():
        c=(max(map(abs,v))+126)//127
        items.append([x,y,c,v])
    spare=2048-sum(v[2]for v in items)
    require(spare>=0,'sign row count')
    items[-1][2]+=spare
    return items
def cases(path):
    p,r=residuals(Path(path))
    for name,sites,v in (('tie374',midpoint(p,-374),2),('tie365',midpoint(p,-365),2),('sign',signed(r),5)):
        yield name,expand(sites),[(1,v),(-1,-v)]
        yield name+'_first',expand([(x,y,c,[w[3],*w[:3]])for x,y,c,w in sites]),[(1,v),(-1,-v)]

def floor_log(n,d):
    a=n.bit_length()-d.bit_length()
    return a-int(n<<max(-a,0)<d<<max(a,0))
def bound(proj,index,words):
    D0,D1=interval({s:v[0]for s,v in proj.items()})
    m=sum(v[1+index]for v in proj.values())
    require(m in (0,257<<9),'center')
    # y_j - m/2^18 = sum( (2048 V_j - m c) w ) / (2^18 sum(c w)).
    l,h=interval({s:2048*v[index+1]-m*v[0]for s,v in proj.items()})
    require(l*h>0,'strict side')
    x=floor_log(min(abs(l),abs(h)),D1<<18)
    y=floor_log(max(abs(l),abs(h)),D0<<18)
    lower=upper=0
    for j,w in enumerate(words,1):
        a,b=interval({s:v[j]for s,v in proj.items()})
        a*=SCALE;b*=SCALE
        z=dec(w)
        lower+=square(a,b)[0]
        upper+=square(a-max(z*D0,z*D1),b-min(z*D0,z*D1))[1]
    require(lower and 100*upper<=lower,'10 percent')
    return dict(center_ticks=m,sign=1 if l>0 else -1,
        absolute_dyadic_exponents=[x,y+1],relative_error_upper_1e12=isqrt(10**24*upper//lower)+1)

def main(path):
    records=[]
    totals=Counter()
    matches={}
    order_rows={}
    for name,raw,qs in cases(path):
        physical=wire(raw)
        first=name.endswith('_first')
        hard=0 if first else 3
        base=reader.ck.make(raw)
        ev,notes=reader.witness.prepare(base)
        r=reader.make(raw,len(qs))
        require(r.route=='Arc'and ev.seal.packet==r.state.packet,'route')
        terms=packet(r.state,physical)
        approved=verify_claims(raw,terms)
        require(len(approved)==len(terms),'witnesses')
        if name.startswith('tie'):
            shifted={(x-(3 if '365'in name else 0),y-(3 if '365'in name else 0)):v for (x,y),v in physical.items()}
            require(order_rows.setdefault(first,shifted)==shifted,'translation')
        calls=[]
        for q in qs:
            a=reader.ask(r,*q)
            price=a['credits']
            require(price<=a['reserve']<=24576 and reader.ask(r,*q,price)==a,'cap')
            for c in (0,price-1):
                b=reader.ask(r,*q,c)
                require(b['decision']=='HOLD'and b['denied']and not b['words']and not b['stages']and b['credits']<=c,'short cap')
            proj=group(physical,*q)
            t=sum(v[hard+1]for v in physical.values())
            require(abs(order(proj,hard,t))==77,'order')
            target,possible=truth(proj,a)
            require(possible and a['decision']=='YES','accuracy')
            norm=target[1:]+target[:1]if first else target
            require(matches.setdefault(q,norm)==norm,'transformation')
            w=a['words']
            mismatch=sum(1<<i for i in range(4)if w[i]!=target[i])
            require(mismatch in (0,1<<hard),'other discrepancy')
            signed=bool(mismatch and dec(w[hard])==dec(target[hard]))
            totals['calls']+=1;totals['feasible']+=possible
            totals['uncertain']+=bool(a['uncertain'])
            totals['numeric']+=bool(mismatch and not signed)
            totals['sign_only']+=signed
            totals['altered_if_first']+=bool(first and mismatch)
            calls.append(dict(query=q,plan=a['plan'],price=price,words=w,nearest=target,gate=a['decision'],
                mismatch=mismatch,uncertain=a['uncertain'],fixes=a['fixes'],**bound(proj,hard,w)))
        records.append(dict(id=name,wire=digest(raw),sites=len(physical),packet=r.state.digest,
            prepare=r.setup,proof_price=ev.fee,status=ev.status,proofs=terms,trace=notes,calls=calls))
    require(totals==dict(calls=12,feasible=12,uncertain=6,numeric=2,sign_only=1,altered_if_first=0),'stress outcomes')
    print(json.dumps(dict(controls=FIRST,statistics=totals,streams=records),sort_keys=True,indent=2))
if __name__=='__main__':main(sys.argv[1])
