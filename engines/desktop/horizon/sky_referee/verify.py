"""Offline Summit-only numerical audit. No imports or labels from candidate readers."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json, lzma, sys

PINS = (
    '917ed8405148f0156bf53fb4f963402a08e528741b6e3cfe1c99053a5fc48b0d',
    '9d20e28df0ae899082873500983ecd8728ea64c2628ceac04c349cce4730e38c',
    'dc6fd5cc57ad606e12a7286164b80ab1bd18c84e079ca1783e009bc8bc2bd1c3',
    '0cbfca76c5e63da3aeb8877f58d1dc655e9d3843e2a126fbc7c68779e68eb5f8')
ARMS = ('Arc12', 'Shore', 'Ripple')
BITS = 2048
Q = 1 << BITS

def need(ok, detail):
    if not ok:
        raise ValueError(detail)

def digest(b):
    return sha256(b).hexdigest()

def exp_unit(q):
    # Exactly sum 0..180. First omitted term times two strictly bounds the tail.
    a = b = 1
    for j in range(1,181):
        a,b = a*(512*j)+1, b*(512*j)
    m = 512*181
    l,h = q*a//b, -(-(q*(m*a+2))//(b*m))
    need(l>q and h==l+1, 'exp bracket')
    return l,h

def powers():
    l,h = exp_unit(Q)
    p = [(Q,Q)]
    for _ in range(4096):
        x,y = p[-1]
        p.append((x*l//Q, -(-y*h//Q)))
    return p

def read(stream):
    wire = stream.read(20480)
    need(len(wire)==20480 and not any(wire[2048*7:]), 'wire framing')
    rows = []
    for i in range(0,2048*7,7):
        n = int.from_bytes(wire[i:i+7], 'little')
        v = tuple(((n>>(9*j)) & 511)-128 for j in range(6))
        need(n>>54==0 and max(v)<=128, 'physical range')
        rows.append(v)
    return rows,digest(wire)

def project(rows, addr):
    a,b = addr
    need(type(a) is type(b) is int and 1<=abs(a)+abs(b)<=16, 'address')
    groups = {}
    for x,y,*v in rows:
        s = a*x+b*y
        t = groups.setdefault(s, [0]*5)
        t[0]+=1
        for j in range(4):
            t[j+1]+=v[j]
    start = min(groups)
    return start,{i-start:v for i,v in groups.items()}

def sum_bounds(c, ps):
    # N is in units of 2^-133 times the shared denominator D.
    d=e=0
    x=[0]*4
    y=[0]*4
    for s,(n,*v) in c.items():
        l,h = ps[s]
        d+=l*n
        e+=h*n
        for j,k in enumerate(v):
            x[j]+=k*(h if k<0 else l)
            y[j]+=k*(l if k<0 else h)
    return (d,e),[(a<<126,b<<126) for a,b in zip(x,y)]

def word(w):
    need(0<=w<65536 and (w&0x7fff)<0x7f80, 'nonfinite')
    e=(w>>7)&255
    m=w&127
    n=((128+m)<<(e-1)) if e else m
    return -n if w&0x8000 else n

def sub(x, k, den):
    a,b=x
    d,e=den
    return (a-k*d, b-k*e) if k<0 else (a-k*e, b-k*d)

def nearest(x, den, c, lane):
    def side(k):
        l,h=sub((2*x[0],2*x[1]), k, den)
        if l>0:return 1
        if h<0:return -1
        need(all((v[lane+1]<<127)==k*v[0] for v in c.values()), 'unresolved side')
        return 0
    s=side(0)
    if not s:
        return 0,False,True
    lo,hi=0,0x3f81
    while hi-lo>1:
        m=(lo+hi)//2
        if s*side(s*2*word(m))>=0:
            lo=m
        else:
            hi=m
    direction=s*side(s*(word(lo)+word(hi)))
    result=hi if direction>0 or (direction==0 and lo%2) else lo
    return result|(32768 if s<0 else 0),direction==0,False

def square(x):
    a,b=x
    return (0 if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)

def pass10(xs,d,words):
    l=h=0
    for x,w in zip(xs,words,strict=True):
        a,b=square(sub(x,word(w),d))
        c,e=square(x)
        l+=100*a-e
        h+=100*b-c
    need(h<=0 or l>0, 'unresolved 10%')
    return h<=0

def text(ws):
    return ' '.join('%04x'%w for w in ws)

def factored(c, lane, target):
    # Coefficients of P = sum (4v-target)*T^s, divided exactly by (1-T)^r.
    p=[0]*(max(c)+1)
    for s,v in c.items():
        p[s]=4*v[lane+1]-target*v[0]
    order=0
    while p and sum(p)==0:
        for j in range(1,len(p)):
            p[j]+=p[j-1]
        p.pop()
        order+=1
    need(p and sum(p)!=0, 'factoring')
    b=680
    q=1<<b
    u,v=exp_unit(q)
    l=h=w=0
    for z in reversed(p):
        l=z*q+l*(u if l>=0 else v)//q
        h=z*q-(-h*(v if h>=0 else u)//q)
        w=max(w,l.bit_length(),h.bit_length())
    need(l<=h and (l>0 if order%2 else h<0), 'factor sign')
    return dict(order=order,quotient_degree=len(p)-1,scale_bits=b,
                interval=[l,h],max_state_bits=w)

def midpoint(start,c,xs,d):
    out=[]
    for j,(target,p) in enumerate(zip((257,0,0,-259),(870,740,772,760))):
        k=target<<124                       # target/512 in BF16 quanta
        l,h=sub(xs[j],k,d)
        need(h<0,'not below contact')
        a=(l<<(p-133))//d[0]
        b=-((-h<<(p-133))//d[1])
        need(a+1==b and b<0,'uncertain offset')
        out.append(dict(lane=j,target_ticks_512=target,offset_scale_bits=p,
                        offset=[a,b],factored=factored(c,j,target)))
    return dict(id='sky00',q=[-4,1],s_min=start,s_max=start+max(c),lanes=out)

def compare(rec,xs,d,near,possible):
    status=rec['y']
    need(status in ('YES','IMPOSSIBLE','HOLD'), 'verdict')
    risk=rec['risk']
    need(risk is None or type(risk) is int and 0<=risk<=15, 'risk')
    offered=status=='YES'
    ws=[int(w,16) for w in rec['w'].split()]
    need(len(ws)==4*offered and rec['w']==text(ws), 'words')
    if offered:
        need(possible and pass10(xs,d,ws),'false delivery')
    if status=='IMPOSSIBLE':
        need(not possible, 'false impossibility')
    mask=sum((u!=v)<<j for j,(u,v) in enumerate(zip(ws,near)))
    numeric=offered and list(map(word,ws))!=list(map(word,near))
    cert=offered and risk==0
    need(rec['cert']==cert and rec['miss']==numeric and rec['mismatch']==mask
         and rec['sign']==(bool(mask) and not numeric), 'flags')
    need(risk is None or not mask&~risk, 'unflagged disagreement')
    return Counter({status:1,'cert':int(cert),'miss':int(numeric),
                    'sign':int(bool(mask) and not numeric),
                    'exact_signed':int(offered and not mask),
                    'flagged_matches':int(offered and risk is not None and risk>0 and not mask)})

def data(folder,pin):
    rr=(folder/'receipt.json').read_bytes()
    need(digest(rr)==pin, 'receipt hash')
    r=json.loads(rr)
    for key,h in r['files'].items():
        need(digest((folder/key).read_bytes())==h, 'artifact hash')
    m=list(map(json.loads,(folder/'streams.jsonl').read_text().splitlines()))
    with lzma.open(folder/('ledger.jsonl.xz' if 'wires.xz' in r['files'] else 'calls.jsonl.xz')) as fh:
        calls=iter(list(map(json.loads,fh)))
    return r,m,calls

def main(paths):
    (f,z,q,r),streams,calls=zip(*(data(p,h) for p,h in zip(paths,PINS,strict=True)))
    need(z['parent']==PINS[0] and q['sources']==r['sources']==list(PINS[:2]), 'pins')
    expect={**f['counts'],**{k:v for k,v in z['counts'].items() if k!='Horizon12'},
            'Shore':q['calls'],'Ripple':r['calls']}
    got={k:Counter() for k in expect}
    ps=powers()
    totals=Counter()
    losses={k:[] for k in ('Shore','Ripple')}
    uncertain=[]
    results=[]
    wire_ids=set()
    addresses=set()
    contact=None
    with lzma.open(paths[0]/'wires.xz') as wires:
        for m,*arms in zip(*streams,strict=True):
            rows,raw=read(wires)
            key=m['id']
            n=m['planner']['horizon']
            need(m['raw']==raw and raw not in wire_ids,'identical wire')
            wire_ids.add(raw)
            for meta,arm in zip(arms,ARMS):
                need((meta['id'],meta['raw'],meta['route'])==(key,raw,arm)
                     and meta['binding']['length']==n, 'branch')
            for i in range(1,n+1):
                base,zz,qq,rr=(next(it) for it in calls)
                addr=base['q']
                need((key,i)==(base['id'],base['index']) and all(
                    (u['id'],u['i'],u['q'])==(key,i,addr) for u in (zz,qq,rr)), 'mispaired')
                ident=(raw,*addr)
                need(ident not in addresses,'repeated address')
                addresses.add(ident)
                start,c=project(rows,addr)
                d,xs=sum_bounds(c,ps)
                near,ties,zeros=zip(*(nearest(x,d,c,j) for j,x in enumerate(xs)))
                flags=lambda bits:sum(k<<j for j,k in enumerate(bits))
                possible=pass10(xs,d,near)
                verdict='POSSIBLE' if possible else 'IMPOSSIBLE'
                need((verdict,text(near),flags(ties),flags(zeros))==
                     (base['truth'],base['nearest'],base['ties'],base['zeros']), 'reference conflict')
                totals.update({verdict:1,'ties':sum(ties),'zeros':sum(zeros),
                               'negative_underflow':near.count(32768)})
                results.append([raw,*addr,verdict,text(near),flags(ties),flags(zeros)])
                if key=='sky00' and addr==[-4,1]:
                    contact=midpoint(start,c,xs,d)
                rows_by_arm={**base['results'],'Horner':zz['Horner'],'Wide':zz['Wide'],
                             'Arc12':zz['Arc12'],'Shore':qq['Shore'],'Ripple':rr['Ripple']}
                for arm,count in got.items():
                    row=rows_by_arm[arm]
                    count.update(compare(row,xs,d,near,possible))
                for arm in losses:
                    row=rows_by_arm[arm]
                    if zz['Arc12']['w']==text(near) and row['w']!=text(near):
                        losses[arm].append([key,addr])
                    if row['risk']:
                        uncertain.append([arm,key,addr,text(near),row['w'],row['risk']])
        need(not wires.read() and all(next(it,None) is None for it in calls),'trailing input')
    need(len(wire_ids)==24 and len(addresses)==294 and contact, 'coverage')
    for arm,t in got.items():
        for tag in ('YES','IMPOSSIBLE','HOLD','miss','sign','cert'):
            need(t[tag]==expect[arm].get(tag,0), (arm,tag,t[tag],expect[arm].get(tag,0)))
    return dict(pins=PINS,streams=len(wire_ids),addresses=len(addresses),truth=totals,
                independent_digest=digest(json.dumps(results,separators=(',',':')).encode()),
                totals=got,signed_losses_vs_Arc12=losses,midpoint=contact,flagged=uncertain)

if __name__=='__main__':
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),sort_keys=True,indent=2))
