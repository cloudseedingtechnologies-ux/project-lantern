"""Unbudgeted fixture witness, independent of all reader code. Integer intervals only."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial
from pathlib import Path
import json,lzma,runpy,struct,sys
BASE=Path(__file__).resolve().parent
def need(ok,reason):
    if not ok:raise ArithmeticError(reason)
def digest(b):return sha256(b).hexdigest()
def streams(path):
    if path is None:
        need(digest((BASE/'generate.py').read_bytes())=='5b2c504cd02f3d1d361c8c2de691a3a7ce9f350732c7782addfc76de7bd66881','pilot generator')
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
def nearest(x):
    e=max(0,abs(x).bit_length()-8-B)
    step=Q<<e
    a,b=divmod(abs(x),step)
    if 2*b>step or (2*b==step and a%2):a+=1
    w=e*128+a
    need(0<=w<=0x3f80,'BF16 range')
    return w+int(x<0)*32768,(-1 if x<0 else 1)*(a<<e),2*b==step
def judge(g,q):
    intervals=list(enclosure(g,q));words=[];lo=hi=ties=0
    for a,b in intervals:
        w,z,t=nearest(a)
        need(nearest(b)[:2]==(w,z),'RNE ambiguity')
        words.append(w)
        ties+=int(a==b and t)
        z*=Q
        lo+=min(200*z*a,200*z*b)-100*z*z-99*max(a*a,b*b)
        hi+=max(200*z*a,200*z*b)-100*z*z-99*(0 if a<=0<=b else min(a*a,b*b))
    need(lo<=hi and (lo>=0 or hi<0),'decision')
    return dict(nearest=words,midpoints=ties,decision='FEASIBLE'if lo>=0 else 'IMPOSSIBLE',
                zero=all(a==b==0 for a,b in intervals),Y=intervals,margin=[lo,hi])
def equivalent(g,h):
    # Exact coefficient test for N_g D_h - N_h D_g, independently per coordinate.
    diff={}
    for i,a in g.items():
        for j,b in h.items():
            x=diff.setdefault(i+j,[0]*4)
            for u in range(4):x[u]+=a[u+1]*b[0]-a[0]*b[u+1]
    return all(not any(x)for x in diff.values())
RAYS=[(1,11,[1,2,3,4],141),(2,9,[1,3,4],92),(3,11,[1,3],68),(4,9,[1,1,2,2],46),
      (6,11,[1,1],32),(8,9,[1,1,1],21),(12,11,[1],14),(16,9,[1],7)]
def side(x,d,L,b):
    units=sorted(w&32767 for w in x['nearest']if w&32767)
    u=sorted((min(abs(a),abs(c)),max(abs(a),abs(c)))for a,c in x['Y'] if a or c)
    if units!=L or len(u)!=len(L):return 0
    for sign in (1,-1):
        if all(15*d*k*Q<=sign*(d*y-10*k*Q)*(1<<(b+4))<=17*d*k*Q
               for k,interval in zip(L,u)for y in interval):
            return sign
    return 0
def audit_rays(rows):
    for j,(tick,d,L,bits) in enumerate(RAYS):
        a,b=rows[2*j:2*j+2]
        need(a['queries']==b['queries'],'calibrated queries')
        hit=[]
        for q in a['queries']:
            if abs(q)!=tick: continue
            sa,sb=[side(t['targets'][q],d,L,bits)for t in (a,b)]
            if not sa or sb!=-sa:continue
            need(a['targets'][q]['nearest']==b['targets'][q]['nearest'],'matched nearest')
            for t,s in ((a,sa),(b,sb)):
                need((t['targets'][q]['decision']=='FEASIBLE')==(s*(d-10)>0),'threshold')
                t['contact']=[q,d,L,bits,s]
            hit.append(q)
        need(len(hit)==1,'designated endpoint')
def audit_lifts(rows,gs):
    for j,n in enumerate((8,15,23,32)):
        a=16+j*4
        need([r['keys']for r in rows[a:a+4]]==[n,n+7,n*3,n*8],'lift support')
        for b in range(a+1,a+4):
            need(rows[a]['queries']==rows[b]['queries'],'lift ticks')
            need(equivalent(gs[a],gs[b]),'rational-function identity')
            for q,x in rows[a]['targets'].items():
                y=rows[b]['targets'][q]
                need(x['nearest']==y['nearest'] and x['decision']==y['decision'],'lift result')
                need(all(max(r,u)<=min(s,v)for(r,s),(u,v)in zip(x['Y'],y['Y'])),'lift enclosure')
def audit_neighbors(rows):
    for i in range(32,41,3):
        group=rows[i:i+3]
        need(all(r['queries']==group[0]['queries']for r in group),'midpoint ticks')
        for q in group[0]['queries']:
            off,opp,center=sorted((r['targets'][q]for r in group),key=lambda x:x['midpoints'])
            need([off['midpoints'],opp['midpoints'],center['midpoints']]==[1,1,3],'exact ties')
            changed=0
            for x,y,z in zip(off['nearest'],opp['nearest'],center['nearest']):
                need(abs(x-y)<=1 and z in (x,y),'neighboring words')
                if x!=y:
                    changed+=1
                    need(z%2==0,'ties to even')
            need(changed==2,'switch count')
def run(path=None):
    result=[];counts=Counter();gs=[];families=Counter()
    for i,(name,family,raw,qs) in enumerate(streams(path)):
        need(name==f'relay{i:02d}'and len(raw)==20480 and len(qs)==len(set(qs))==4
             and all(type(q)is int and 1<=abs(q)<=16 for q in qs),'contract')
        need(family==('ray'if i<16 else 'lift'if i<32 else 'neighbor'if i<41 else 'varied'),'stratum')
        g=group(raw);gs.append(g)
        t={q:judge(g,q)for q in qs}
        for x in t.values():
            counts[x['decision']]+=1
            counts['exact_zero']+=int(x['zero'])
            counts['exact_midpoint_coordinates']+=x['midpoints']
            families[family+'_'+x['decision']]+=1
        result.append(dict(name=name,family=family,keys=len(g),raw=digest(raw),queries=qs,targets=t))
    need(len(result)==len({x['raw']for x in result})==48,'coverage')
    audit_rays(result)
    audit_lifts(result,gs)
    audit_neighbors(result)
    return dict(status='PASS',source='external' if path else 'zero-seed pilot',measure=counts,
                strata=families,Y_fraction_bits=B,margin_fraction_bits=2*B,rows=result)
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])if sys.argv[1:]else None),sort_keys=True,separators=(',',':')))
