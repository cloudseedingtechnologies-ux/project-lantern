"""Unbudgeted fixture witness, independent of all reader code. Integer intervals only."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial
from pathlib import Path
import bisect,json,lzma,runpy,struct,sys
BASE=Path(__file__).resolve().parent
def need(ok,reason):
    if not ok:raise ArithmeticError(reason)
def digest(b):return sha256(b).hexdigest()
def streams(path):
    if path is None:
        need(digest((BASE/'generate.py').read_bytes())=='5ce6c5371d46ade6136b1d2f1de6986f16093b8de6686d4750bf29209f18612b','pilot generator')
        yield from runpy.run_path(str(BASE/'generate.py'))['cases'](bytes(32))
        return
    with lzma.open(path/'streams.xz','rb')as f:
        for item in json.loads((path/'streams.json').read_bytes()):
            raw=f.read(20480)
            need(item['raw']==digest(raw),'raw SHA-256')
            yield item['name'],item['family'],raw,tuple(item['queries'])
        need(not f.read(1),'extra raw bytes')
N=192
D=(512**N)*factorial(N)
B=448
Q=1<<B
@lru_cache(None)
def expbounds(t):
    need(abs(t)<=2048,'exponent')
    a=1;d=1
    for j in range(N,0,-1):
        d*=512*j
        a=a*t+d
    r=(2*abs(t)**(N+1)+512*(N+1)-1)//(512*(N+1))
    need(a>r and d==D,'weight')
    return a-r,a+r
def group(raw):
    g={}
    for k,*v in struct.iter_unpack('<5h',raw):
        need(max(map(abs,[k,*v]))<=128,'domain')
        a=g.setdefault(k,[0]*5)
        a[0]+=1
        for j,x in enumerate(v,1):a[j]+=x
    return g
def enclosure(g,q):
    lo=[0]*5;hi=[0]*5
    for k,row in g.items():
        l,h=expbounds(k*q)
        for j,v in enumerate(row):
            lo[j]+=min(l*v,h*v)
            hi[j]+=max(l*v,h*v)
    need(lo[0]>0,'denominator')
    first=next(iter(g.values()))
    for j in range(1,5):
        if all(a[j]*first[0]==first[j]*a[0]for a in g.values()):
            exact,rem=divmod(first[j]<<(126+B),first[0])
            need(rem==0,'dyadic')
            yield exact,exact
        else:
            l=min((lo[j]<<(126+B))//d for d in (lo[0],hi[0]))
            u=max(-((-hi[j]<<(126+B))//d)for d in (lo[0],hi[0]))
            need(l<=u and u-l<=2,'precision')
            yield l,u
TICKS=tuple(range(-16,0))+tuple(range(1,17))
def decode(w):
    a=w&32767
    if a<128:u=a
    else:u=(128+(a&127))<<((a>>7)-1)
    return -u if w&32768 else u
MAGS=[decode(w)*Q for w in range(0x3f81)]
def nearest(x):
    # Binary search the complete nonnegative BF16 domain through 1.
    sign=32768 if x<0 else 0
    m=abs(x)
    i=bisect.bisect_left(MAGS,m)
    need(i<len(MAGS),'range')
    if i==0:return sign,False
    e=2*m-MAGS[i-1]-MAGS[i]
    return sign+(i-int(e<0 or (e==0 and bool(i&1)))),e==0
def margin(Y,z):
    l=h=0
    for (a,b),w in zip(Y,z,strict=True):
        x=Q*decode(w)
        l+=min(200*x*a,200*x*b)-100*x*x-99*max(a*a,b*b)
        h+=max(200*x*a,200*x*b)-100*x*x-99*(0 if a<=0<=b else min(a*a,b*b))
    need(l<=h and (l>=0 or h<0),'decision')
    return l,h
def neighbors(w):
    a=w&32767;s=w&32768
    if a:return (s+a-1,s+a+1)
    return (1,32769)
def judge(g,q):
    Y=list(enclosure(g,q));z=[];ties=[]
    for i,(a,b)in enumerate(Y):
        word,t=nearest(a)
        need(nearest(b)[0]==word,'round ambiguity')
        if a==b and t:
            need(not(word&1),'ties to even')
            ties.append(i)
        z.append(word)
    l,h=margin(Y,z)
    valid=[]
    for i,w in enumerate(z):
        for v in neighbors(w):
            m=z.copy();m[i]=v
            if margin(Y,m)[0]>=0:valid.append([i,v])
    need(not valid or l>=0,'nearest dominates')
    return dict(nearest=z,tied=ties,decision='FEASIBLE'if l>=0 else 'IMPOSSIBLE',
                valid_adjacent=valid,Y=Y,margin=[l,h])
def changes(a,b):return [i for i,(x,y)in enumerate(zip(a,b))if x!=y]
def opposite(rows):
    switches=[]
    for index in range(0,20,2):
        ra,rb=rows[index:index+2]
        need(ra['queries']==rb['queries'],'pair queries')
        same=None
        for q in TICKS:
            a=ra['targets'][q];b=rb['targets'][q]
            c=changes(a['nearest'],b['nearest'])
            if same is None:same=c
            need(c==same and len(c)==2,'two changed words')
            need(all(abs(a['nearest'][j]-b['nearest'][j])==1 for j in c),'adjacency')
            need(a['tied']==b['tied'] and len(a['tied'])==1,'fixed midpoint')
            for p,o in ((a,b),(b,a)):
                need(margin(p['Y'],o['nearest'])[0]>=0,'paired delivery')
            if index<12:
                u,v=sorted((min(a['nearest'][j],b['nearest'][j])&32767)for j in c)
                need(v==u+1 and v%128==0,'binade transition')
        if index>=12:
            t=(2,5,6,14)[(index-12)//2]
            for row in (ra,rb):
                side=[]
                for s in (-1,1):
                    flips=[]
                    for j in range(1,16):
                        a=row['targets'][s*j]['nearest']
                        b=row['targets'][s*(j+1)]['nearest']
                        flips.extend((j,l)for l in changes(a,b)if l in same)
                    need(len(flips)==1 and flips[0][0]==t,'sign transition')
                    side.append(flips[0][1])
                need(sorted(side)==same,'reflected lanes')
                switches.append([row['name'],t,side])
    return switches
TINY=[(1,1,155,2),(2,255,111,1),(3,511,87,2),(6,514,45,3),(12,1022,15,1)]
def locate(p,m,b):
    # Returns the lane and side when within +/-1/16 of one specified offset.
    ans=[]
    for i,(a,c)in enumerate(p['Y']):
        for s in (-1,1):
            if all(15*Q<=s*(2*abs(y)-m*Q)*(1<<(b+3))<=17*Q for y in (a,c)):
                ans.append([i,s])
    return ans
def tiny(rows):
    contacts=[]
    for j,(q,m,b,n)in enumerate(TINY):
        a,r=rows[20+2*j:22+2*j]
        need(a['queries']==r['queries'],'tiny ticks')
        hits=[]
        for t in (q,-q):
            x=a['targets'][t];y=r['targets'][t]
            u=locate(x,m,b);v=locate(y,m,b)
            if len(u)!=n or len(v)!=n:continue
            c=changes(x['nearest'],y['nearest'])
            need(c==[i for i,s in u]and v==[[i,-s]for i,s in u],'calibration')
            for i,s in u:
                l=x['nearest'][i];h=y['nearest'][i]
                need(abs(l-h)==1 and abs(decode(l))+abs(decode(h))==m,'tiny words')
            need(x['decision']==y['decision']==('IMPOSSIBLE'if j==0 else 'FEASIBLE'),'tiny feasibility')
            hits.append([a['name'],r['name'],t,m,b,u])
        need(len(hits)==1,'calibrated tick')
        contacts.extend(hits)
    return contacts
def exact(rows):
    for row,count in zip(rows[30:],(4,3),strict=True):
        need(all(x==row['targets'][1] and len(x['tied'])==count for x in row['targets'].values()),'exact ties')
        for p in row['targets'].values():
            for i in p['tied']:
                need(p['Y'][i][0]%(1<<(B+115))==0,'physical midpoint divisibility')
def run(path=None,full=False):
    rows=[];counts=Counter()
    for j,(name,label,raw,qs) in enumerate(streams(path)):
        family='edge' if j<12 else 'cross' if j<20 else 'tiny' if j<30 else 'exact'
        need(name==f'side{j:02d}'and label==family and len(raw)==20480,'wire')
        need(len(qs)==len(set(qs))and len(qs)in(4,32)and all(type(q)is int and q in TICKS for q in qs),'diagnostics')
        g=group(raw);observed={q:judge(g,q)for q in TICKS}
        for p in observed.values():
            counts[p['decision']]+=1
            counts['with_valid_adjacent']+=bool(p['valid_adjacent'])
            counts['valid_adjacent_vectors']+=len(p['valid_adjacent'])
            counts['ties']+=len(p['tied'])
            counts['negative_zero']+=p['nearest'].count(32768)
            counts['positive_zero']+=p['nearest'].count(0)
        rows.append(dict(name=name,family=label,raw=digest(raw),keys=len(g),queries=qs,targets=observed))
    need(len(rows)==len({r['raw']for r in rows})==32,'coverage')
    switches=opposite(rows)
    contacts=tiny(rows)
    exact(rows)
    if not full:
        for r in rows:
            for p in r['targets'].values():
                p.pop('Y');p.pop('margin')
    return dict(status='PASS',source='external'if path else 'pilot zero',counts=counts,
                Y_fraction_bits=B,margin_fraction_bits=2*B,switches=switches,contacts=contacts,rows=rows)
if __name__=='__main__':
    args=[s for s in sys.argv[1:]if s!='--full']
    need(len(args)<=1,'usage')
    print(json.dumps(run(Path(args[0])if args else None,'--full'in sys.argv),sort_keys=True,separators=(',',':')))
