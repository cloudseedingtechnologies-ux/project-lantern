"""Physical and arithmetic controls for assess.py, generated only from fixed test formulas."""
from pathlib import Path
from runpy import run_path
import json,collections,math,itertools
M=run_path(str(Path(__file__).resolve().with_name('assess.py')))
need,wt,rom,gate,query,encode,decode,box,worst,grid=(M[k] for k in
    ('need','wt','rom_table','gate','query','pack','decode','enclosure','worst','grid'))
Meter=M['Meter']
CAP=M['CAP']

def value(word):
    k=word&32767
    a,b=divmod(k,128)
    x=(b+128)<<(a-1) if a else b
    return -x if word>>15 else x

def nearest(num,den):
    left=0
    right=0x4000
    amt=abs(num)
    need(amt<=value(right)*den,'range')
    while right-left>1:
        mid=(left+right)//2
        if value(mid)*den<=amt:left=mid
        else:right=mid
    pick=min((left,right),key=lambda k:(abs(value(k)*den-amt),k&1))
    return pick+32768*(num<0)

def bounds(rows,a,b):
    # Full signed interval on the physical ratio. All endpoints share a denominator.
    groups=collections.defaultdict(lambda:[0]*5)
    for x,y,c,*values in rows:
        g=groups[a*x+b*y]
        g[0]+=c
        for j,z in enumerate(values,1):g[j]+=z
    lo=[0]*5
    hi=[0]*5
    for score,vals in groups.items():
        l,h=box(score)
        for j,z in enumerate(vals):
            lo[j]+=min(l*z,h*z)
            hi[j]+=max(l*z,h*z)
    d=lo[0]*hi[0]
    centers=[]
    ref=next(iter(groups.values()))
    for j in range(1,5):
        cc=ref[0]
        if all(g[j]*cc==ref[j]*g[0]for g in groups.values()):
            u=v=(ref[j]*d)<<126
        else:
            u=min(lo[j]*lo[0],lo[j]*hi[0])*cc<<126
            v=max(hi[j]*lo[0],hi[j]*hi[0])*cc<<126
        centers.append((u,v))
    return centers,d*cc

def independent(rows,a,b,ans):
    f=ans['F']
    ranges,d=bounds(rows,a,b)
    words=[]
    for (l,h),mu in zip(ranges,ans['centers']):
        need((mu-2)*d<l<<f<=h<<f<(mu+2)*d,'enclosure')
        w=nearest(l,d)
        need(w==nearest(h,d),'reference resolution')
        words.append(w)
    if ans['outcome']=='YES':need(words==ans['words'],'nearest')
    for point in itertools.product(*ranges):
        err=sum((x-value(w)*d)**2 for w,x in zip(words,point))
        signal=sum(x*x for x in point)
        if ans['outcome']=='YES':need(100*err<=signal,'pass')
        if ans['outcome']=='IMPOSSIBLE':need(100*err>signal,'strict')
    # Strict exclusion additionally needs a box-wide positive minimum.
    if ans['outcome']=='IMPOSSIBLE':
        residual=sum(max(0,l-value(w)*d,value(w)*d-h)**2 for (l,h),w in zip(ranges,words))
        signal=sum(max(abs(l),abs(h))**2 for l,h in ranges)
        need(100*residual>signal,'exclusion')
    return [f'{w:04x}' for w in words]

def coords(s):
    x=max(-128,min(128,s//15))
    y=s-15*x
    need(abs(y)<=128,'score')
    return x,y
def spread(j,fill):
    # Hit all 129 ROM locations. Counts maximize packet size for this J.
    scores=sorted(set(range(-2048,2049,64))|set(range(64)))
    for s in range(-2048,2049):
        if len(scores)==j:break
        if s not in scores:scores.append(s)
    need(len(scores)==j,'scores')
    rows=[]
    for s,c in zip(scores,worst(j)):
        vals=(128*c,-128*c,7*c,-c)if fill else (c,-c,0,0) if s==0 else (0,0,0,0)
        rows.append((*coords(s),c,*vals))
    return sorted(rows)

def diff(order,scale):
    seq=[(-1)**i*math.comb(order,i)*scale for i in range(order+1)]
    out=[(i,i,(abs(x)+127)//128,x,0,0,0)for i,x in enumerate(seq)]
    out.append((0,1,2048-sum(r[2]for r in out),0,0,0,0))
    return out

def probes():
    yield 'width',[(128,128,2048,262144,-262144,1,-1)],(15,1)
    yield 'zero',[(1,1,1024,1,-2,1,-2),(-1,-1,1024,-1,2,-1,2)],(1,-1)
    yield 'ties',[(1,1,1024,65792,66304,-65792,-66304),(-1,0,1024,65792,66304,-65792,-66304)],(-1,-2)
    for order,k in ((13,2),(13,4),(13,5),(13,8),(14,1),(15,1)):
        yield f'small{order}_{k}',diff(order,k),(1,0)
    for j in (558,697,790,818):
        rows=spread(j,True)
        yield f'dense{j}',rows,(15,1)
        yield f'collision{j}',rows,(1,0)
    yield 'sparse790',spread(790,False),(15,1)

def physical(q,f):
    table=rom(q)
    scores=[]
    shortened=0
    for name,rows,(a,b) in probes():
        need(len(set((x,y)for x,y,*u in rows))==len(rows),'distinct')
        buf=encode(rows)
        need(rows==decode(buf)and len(buf)<=7680,'packet')
        # Price both witness policies on precisely the same seal.
        r={}
        for mode in ('first','always'):
            v=query(rows,a,b,q,f,mode,table,CAP)
            if v['route']=='cap':
                need(v['words']==[] and (name=='dense818' or (name=='dense790'and mode=='always')),'cap')
                r[mode]='cap'
                continue
            nrows=len(rows)
            bound=(11*nrows+19*v['P']+859 if mode=='first' else 11*nrows+23*v['P']+855)
            need(v['fee']+6<=bound,'tariff')
            need(query(rows,a,b,q,f,mode,table,v['fee'])==v,'exact')
            for credit in (v['fee']-1,0):
                x=query(rows,a,b,q,f,mode,table,credit)
                need(x['route']=='cap'and x['words']==[],'withdraw')
                shortened+=1
            nw=independent(rows,a,b,v)
            if 'nearest'in r:need(nw==r['nearest'],'methods')
            r.update(nearest=nw,peak=v['peak'],mul=v['mul'],route=v['route'],outcome=v['outcome'],P=v['P'],rom=v['cache'])
            r[mode]=v['fee']
        scores.append(dict(probe=name,J=len(rows),bytes=len(buf),**r))
    return dict(q=q,f=f,shortened=shortened,cases=scores)

def arithmetic(f):
    # The signed half-integer constructions are arithmetic probes, not necessarily physical inputs.
    K=1<<f
    vals=collections.Counter()
    peak=0
    for k in range(15):
        for d in (-2,-1,0,1,2):
            for sign in (-1,1):
                c=((2*k+1)*K//2+d)*sign
                for x in ((c,0,0,0),(c,)*4,(c,-K//2,2*K+1,-4*K+1)):
                    m=Meter(245)
                    y,w,route=gate(m.op,x,f)
                    if y=='YES':need(w==[nearest(z,K) for z in x],'rounding')
                    peak=max(peak,m.credits)
                    vals[route]+=1
    for sign in (-1,1):
        for d in (-8,-4,-2,-1,0,1,2,4,8):
            x=((10*K//9+d)*sign,0,0,0)
            m=Meter(245)
            y,w,route=gate(m.op,x,f)
            hi=abs(x[0])+2
            lo=abs(x[0])-2
            if y=='YES':need(100*((hi-K)**2+12)<=hi**2,'inside')
            if y=='IMPOSSIBLE':need(100*(lo-K)**2>hi**2+12,'outside')
            peak=max(peak,m.credits)
            vals[route]+=1
    need(vals['overlap']>0 and vals['strict']>0 and vals['small']>0,'boundaries')
    return dict(f=f,counts=dict(vals),peak_gate=peak)

def run():
    return dict(pins=M['PINS'],packet=M['lengths'](),grid=[grid(480,341),grid(486,347)],
        arithmetic=[arithmetic(f)for f in (340,341,347)],
        physical=[physical(q,f)for q,f in ((480,340),(480,341),(486,347))])
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))

