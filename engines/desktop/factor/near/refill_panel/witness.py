"""Independent physical stress checks. No candidate code or old oracle is imported.
Default input is a separate all-zero pilot. A positional directory may supply raw
streams.xz and streams.json from a scored draw after that draw is fixed.
"""
from pathlib import Path
from functools import cache
from hashlib import sha256
from math import factorial
import struct, json, sys, lzma

def need(ok, label):
    if not ok:raise ArithmeticError(label)
def digest(x):return sha256(x).hexdigest()
def read(directory):
    if directory is None:
        import runpy
        return list(runpy.run_path(str(Path(__file__).resolve().with_name("generate.py")))["cases"](bytes(32)))
    index=json.loads((directory/'streams.json').read_bytes())
    rows=[]
    with lzma.open(directory/'streams.xz','rb')as f:
        for x in index:
            b=f.read(20480)
            need(len(b)==20480 and x['raw']==digest(b),'identity')
            rows.append((x['name'],x['family'],b,tuple(x['queries'])))
        need(not f.read(1),'suffix')
    return rows
def bins(raw):
    need(len(raw)==20480,'size')
    b={}
    for k,*v in struct.iter_unpack('<5h',raw):
        need(-128<=k<=128 and all(-128<=x<=128 for x in v),'domain')
        row=b.setdefault(k,[0,0,0,0,0])
        for i,a in enumerate((1,*v)):row[i]+=a
    return sorted(b.items())
# Exact sum of terms 0 to 152, in common-denominator units, with outward error.
N=152
D=512**N*factorial(N)
@cache
def ex(t):
    need(abs(t)<=2048,'weight')
    p=1;d=1
    for j in range(N,0,-1):
        d*=j*512
        p=p*t+d
    r=0 if t==0 else 1+2*abs(t)**(N+1)//(512*(N+1))
    need(d==D and p>r,'mass')
    return p-r,p+r
@cache
def expfloor(t,f):
    u,v=ex(t)
    x=(u<<f)//D
    need(x==(v<<f)//D,'weight floor')
    return x
def physical(group,q):
    lo=[0]*5;hi=[0]*5
    for key,row in group:
        a,b=ex(q*key)
        for i,val in enumerate(row):
            lo[i]+=min(a*val,b*val)
            hi[i]+=max(a*val,b*val)
    need(lo[0]>0,'mass')
    f=480;Q=1<<f
    l=h=0;words=[];cell=[]
    for i in range(1,5):
        u=min((lo[i]<<(126+f))//den for den in (lo[0],hi[0]))
        v=max(-((-hi[i]<<(126+f))//den)for den in (lo[0],hi[0]))
        a=(u+Q//2)//Q
        need(abs(a)<100 and 2*max(abs(u-a*Q),abs(v-a*Q))<Q,'unique nearest')
        words.append(a if a>=0 else 32768-a)
        # Q^2 M = 200 a Q x - 100 a^2 Q^2 - 99 x^2 in each lane.
        x=200*a*Q*u;y=200*a*Q*v
        l+=min(x,y)-100*a*a*Q*Q-99*max(u*u,v*v)
        h+=max(x,y)-100*a*a*Q*Q-99*(min(u*u,v*v)if u*v>0 else 0)
        cell.append([u>>(f-226),v>>(f-226)])
    l>>=2*f-400;h=-((-h)>>(2*f-400))
    need(l>0 or h<0,'margin')
    return dict(q=q,truth="YES"if l>0 else"IMPOSSIBLE",nearest=words,slack_q400=[l,h],cell=cell)
def all_lanes(group):
    # Full untrimmed packet reconstruction only for the two 4-lane groups.
    need(len(group)==256 and group[-1][0]-group[0][0]==255,'consecutive')
    flags=0;ordinary=bytearray();marks=[]
    for i,q in enumerate((*range(-16,0),*range(1,17))):
        raw=[0]*5
        for k,row in group:
            w=expfloor(k*q,250)
            for j,x in enumerate(row):raw[j]+=x*w
        m,*values=raw
        if m<=max(map(abs,values))<<128<m*64:
            flags|=1<<i;marks.append(q)
            continue
        bits=0
        for j,x in enumerate(values):
            num=abs(x)<<129
            shift=max(0,(num//m).bit_length()-10)
            a,b=divmod(num,m<<shift)
            jam=a|int(b!=0)
            need(1<jam<1024 and shift<128,'no shortened fields')
            bits|=(jam+(shift<<10)+((x<0)<<17))<<(18*j)
        ordinary.extend(bits.to_bytes(9,'little'))
    need(marks==[-1,1] and len(ordinary)==270,'marks')
    payload=bytearray([2,29,0])+flags.to_bytes(4,'little')+ordinary
    step=expfloor(1,480)
    for q in marks:
        w=1<<480
        accum=[0]*5
        for _,row in (group if q>0 else group[::-1]):
            for j,x in enumerate(row):accum[j]+=x*w
            w=w*step>>480
        for x in accum[1:]:
            v=(x<<352)//accum[0]
            need(2**223<=abs(v)<2**231,'width')
            payload.extend(v.to_bytes(29,'little',signed=True))
    need(len(payload)==509,'payload')
    return bytes(payload).ljust(15872,b'\0')
def run(root):
    data=read(root)
    need(len(data)==80,'count')
    report=[];packets=[];counts={}
    for i,(name,family,raw,qs) in enumerate(data):
        need(name==f'refill{i:02d}' and len(set(qs))==4 and 1 in qs and -1 in qs and all(1<=abs(x)<=16 for x in qs),'panel')
        g=bins(raw)
        row=dict(name=name,family=family,raw=digest(raw),queries=qs,occupied=len(g))
        if i<64:
            a,b=sorted((physical(g,q)for q in (1,-1)),key=lambda y:abs(y['slack_q400'][0]))
            need(max(map(abs,a['slack_q400']))<1<<(400-(210 if i<32 else 330)),'stress')
            need(min(map(abs,b['slack_q400']))>1<<300,'opposite')
            row.update({k:v for k,v in a.items()if k!='cell'})
            need(all(u==v for u,v in a['cell']),'cell floors')
            row['f226']=[u for u,_ in a['cell']]
            if i<24:
                p=all_lanes(g)
                packets.append(p)
                row['projected_packet']=digest(p)
            if i%2:
                prev=report[i-1]
                need(prev['q']==row['q'] and prev['truth']!=row['truth'] and prev['nearest']==row['nearest'],'opposed')
                if i<24:
                    row['same_packet']=packets[-1]==packets[-2]
                    if i<16:need(row['same_packet'],'expected alias')
            if 32<=i and i%4>=2:
                rotated=report[i-2]
                need(rotated['truth']==a['truth'] and rotated['q']==a['q'],'paired control')
                l,h=a['slack_q400'];u,v=rotated['slack_q400']
                need(2*l<=v and 2*h>=u,'scaling')
            stats=counts.setdefault(family,dict(YES=0,IMPOSSIBLE=0))
            stats[a['truth']]+=1
        elif i%2:
            need(bins(data[i-1][2])==g,'permutation')
        report.append(row)
    return dict(status='PASS',source='raw'if root else'zero-seed development pilot',contacts=counts,
                identical_full_packets=sum(s.get('same_packet',0)for s in report),streams=report)
if __name__=='__main__':
    root=Path(sys.argv[1])if sys.argv[1:]else None
    print(json.dumps(run(root),sort_keys=True,indent=2))
