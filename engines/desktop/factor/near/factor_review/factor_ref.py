"""Full-budget Factor498 oracle. Independent exact corners, nearest-word search and tariff."""
from collections import Counter

PRICE = dict.fromkeys('Add Sub USub RShift LShift BitAnd abs min max bit_length Compare'.split(),1)
PRICE.update(Mult=2,FloorDiv=8,isqrt=64,rom=4,wide=2)
def need(ok,why):
    if not ok:raise ValueError(why)

def fee(c):
    return sum(PRICE[k]*v for k,v in c.items())

def amount(w):
    e,m=divmod(w,128)
    return ((128+m)<<(e-1)) if e else m

def closest(h,u):
    """Physical range includes both endpoints. Ties pick the even BF16 index."""
    lo,hi=0,0x3f80
    while hi>lo+1:
        k=(hi+lo)//2
        if amount(k)*u<=abs(h):lo=k
        else:hi=k
    w=min((lo,hi),key=lambda t:(abs(amount(t)*u-abs(h)),t&1))
    return (w+32768 if h<0 and w else w),amount(w)*u

def wide(*v):
    return int(max(map(int.bit_length,v))>511)

def square(c,total,v):
    n=v.bit_length()
    need(n<=511,'square operand')
    c['wide']+=int(2*n>511)+wide(total,v*v)
    need((total+v*v).bit_length()<=1023,'square sum')
    return total+v*v

def analyze(box):
    xs,f,r,mask=box
    need(type(f)is int and f in (102,498) and type(r)is int and r==2,'fraction or radius')
    need(type(mask)is int and 0<=mask<16 and len(xs)==4,'mask or dimension')
    u=1<<f
    lanes=[];words=[];a=upper=lower=0
    for i,h in enumerate(xs):
        need(type(h)is int and (abs(h)<=1<<235 if f==102 else abs(h)<17*u),'range')
        if mask>>i&1:
            need(not h,'masked value')
            words.append(0)
            continue
        w,z=closest(h,u)
        x=abs(h);d=abs(x-z)
        words.append(w)
        lanes.append((h,x,z,w))
        a+=100*d*d-x*x
        upper+=max(100*(p-z)**2-p*p for p in (x-r,x+r))
        lower+=100*max(0,d-r)**2-(x+r)**2
    tiny=all(x+r<=u//2 for h,x,z,w in lanes)
    result='YES' if upper<=0 else 'IMPOSSIBLE' if tiny or lower>0 else 'HOLD'
    return dict(words=words,lanes=lanes,center=a,upper=upper,lower=lower,tiny=tiny,result=result)

def ordinary(xs,mask,lanes):
    c=Counter(Compare=1)
    if mask==15:return 'YES',0,c
    high=max(map(abs,xs))
    c.update(abs=4,max=3,Add=1,LShift=1,Compare=1)
    if high+2<=1<<101:return 'IMPOSSIBLE',high,c
    c.update(LShift=1,Compare=1)
    if high<15<<102:return 'MORE',high,c
    c.update(BitAnd=4,LShift=4)
    for h,x,z,w in lanes:
        c.update(abs=1,max=1,bit_length=1,Sub=3,Add=4+int(w>=32768),RShift=2,
                 LShift=2,BitAnd=1,Compare=1+int(h<0))
    return 'YES',high,c

def marked(lanes,center):
    c=Counter(LShift=6,Sub=1,BitAnd=4,USub=1,Compare=1)
    partial=0
    for h,x,z,w in lanes:
        c.update(abs=1,Add=4+int(w>=32768),RShift=2,BitAnd=1,Compare=1+int(h<0),
                 LShift=1,Sub=2,Mult=2)
        a,b=9*x-10*z,11*x-10*z
        need(max(a.bit_length(),b.bit_length())<=503,'factor operand')
        term=100*(x-z)**2-x*x
        need(term==a*b,'factor identity')
        c['wide']+=int(a.bit_length()+b.bit_length()>511)+wide(partial,term)
        partial+=term
        need(partial.bit_length()<=1007,'sum')
    need(partial==center,'center sum')
    t=1073<<498
    c['wide']+=wide(center)
    if center<=-t:return 'YES',center,c
    c.update(Compare=1,wide=wide(center))
    return ('IMPOSSIBLE' if center>t else 'MORE'),center,c

def fallback(f,info):
    p=Counter(Mult=1,LShift=4,BitAnd=4,Compare=1)
    l=t=0
    for h,x,z,w in info['lanes']:
        s=max(f,x.bit_length()-8)
        n,rem=divmod(x,1<<s)
        twice=rem*2
        p.update(abs=2,bit_length=1,Sub=4,max=1,RShift=1,LShift=5,Mult=5,
                 Add=5+int(z>n<<s)+int(w>=32768),BitAnd=int(twice==1<<s),
                 Compare=2+int(twice<=1<<s)+int(h<0))
        l=square(p,l,abs(99*x-100*z)+198)
        t=square(p,t,10*z)
    p['wide']+=wide(l,t)
    need(l-t==99*info['upper'],'corner equality')
    if l<=t:return p,Counter()
    n=Counter(LShift=1,Sub=1)
    l=t=0
    for h,x,z,w in info['lanes']:
        n.update(Sub=2,abs=1,max=1,Mult=3,Add=3,Compare=1)
        l=square(n,l,10*max(0,abs(x-z)-2))
        t=square(n,t,x+2)
    if not info['tiny']:n.update(Compare=1,wide=wide(l,t))
    need(l-t==info['lower'],'distance equality')
    return p,n

def predict(box,address=1):
    need(type(address)is int and 1<=address<=16,'address')
    info=analyze(box)
    x,f,r,m=box
    w=info['words']
    name='factor' if f==498 else 'ordinary'
    verdict,proof,c=(marked(info['lanes'],info['center']) if f==498 else ordinary(x,m,info['lanes']))
    base=dict(centers=list(x),fraction=f,radius=r,mask=m)
    first=w if f==498 or verdict=='YES' else []
    traces=[dict(base,action=name,words=first,proof=proof,verdict=verdict,cost=fee(c))]
    negative=None
    result=info['result']
    if verdict=='MORE':
        p,n=fallback(f,info)
        c.update(p)
        traces.append(dict(base,action='fallback',words=w,ok=result=='YES',cost=fee(c)))
        if n:
            c.update(n)
            negative=dict(rule='least words or distance',impossible=result=='IMPOSSIBLE',cost=fee(c))
            traces[-1]['negative']=negative.copy()
        name='uncertain' if result=='HOLD' else 'fallback'
    else:need(verdict==result,'short verdict disagrees with original gate')
    need(fee(c)<=388,'full budget cap')
    return dict(outcome=result,status='YES' if result=='YES' else 'HOLD',reason=name,
                words=w.copy() if result=='YES' else [],trace=traces,negative=negative,
                units={k:c[k] for k in PRICE},credits=fee(c),denied=None,attempts=len(traces),
                visits=[address],opens=[],table_bytes=0)

def same(actual,expected,path='event'):
    if type(expected)is list:
        need(type(actual) in (list,tuple) and len(actual)==len(expected),path)
        for i,(x,y) in enumerate(zip(actual,expected)):same(x,y,path+'['+str(i)+']')
    elif type(expected)is dict:
        need(type(actual)is dict and actual.keys()==expected.keys(),path+' keys')
        for k in expected:same(actual[k],expected[k],path+'.'+k)
    else:need(type(actual)is type(expected) and actual==expected,path)

def audit(box,event,address=None):
    """Validate a completed call. Pass the independent one-based address to bind q's magnitude."""
    if address is None:
        visits=event.get('visits') if isinstance(event,dict) else None
        need(type(visits) in (tuple,list) and len(visits)==1,'visits')
        address=visits[0]
    expected=predict(box,address)
    same(event,expected)
    return True
