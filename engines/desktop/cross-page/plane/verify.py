"""Independent record builder and certificate reader for the frozen plane study."""
import json,sys,lzma,math,hashlib,functools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run as run1
from run import need,load,ROOT,bank,json,digest,jwrite,save,rows,words,Counter
from itertools import groupby,product
from operator import itemgetter
from collections import defaultdict
a=load(ROOT/'plane_math/audit.py','audit_exact')
b=load(ROOT/'plane_math/bounds.py','rebuild_tables')
t=load(ROOT/'plane_truth/controls.py','rows_taylor')
@functools.lru_cache(maxsize=1)
def Qseries():return t.all_weights()
def tt(physical,q):
    # Independent exact Taylor enclosures. Handle zero and ties by grouping every equal projection.
    dl,du,L,H,lo,hi,den=t.direct(physical,q,Qseries())
    sums={}
    for x,y,*v in physical:
        k=x*q[0]+y*q[1]
        z=sums.setdefault(k,[0]*5)
        z[0]+=1
        for j,w in enumerate(v,1):z[j]+=w
    n,*u=next(iter(sums.values()))
    U,V=list(lo),list(hi)
    mult=128*n
    den*=mult
    for j,s in enumerate(u):
        U[j]*=mult;V[j]*=mult
        if all(r[j+1]*n==r[0]*s for r in sums.values()):
            U[j]=V[j]=den//mult*s*t.U
    nn=tuple(t.rounded(x,den)for x in U)
    need(nn==tuple(t.rounded(x,den)for x in V),'endpoint nearest tie')
    low,high=t.error_range(U,V,den,t.ZERO)
    def check(ws):
        l,h=t.error_range(U,V,den,ws)
        if 100*h<=low:return 'PASS'
        need(100*l>high,'Taylor overlap')
        return 'FAIL'
    return nn,check,tuple(sums.items())
def encode_raw(physical):
    # Concatenate fields in reverse order. Independent of producer's packed reader.
    out=bytearray()
    for row in physical:
        n=0
        for x in reversed(row):n=n*512+128+x
        out.extend(n.to_bytes(7,'little'))
    return bytes(out)+bytes(6144)
def group(physical):
    m={}
    for k,g in groupby(sorted(physical),key=itemgetter(0,1)):
        sl=list(g);m[k]=(len(sl),*map(sum,list(zip(*sl))[2:]))
    return m
def tally(physical,groups):
    h0=[sum(abs(v[j]) for v in physical)for j in range(2,6)]
    h1=[sum(abs(v[j]) for v in groups.values())for j in range(1,5)]
    h2=[]
    for j in range(1,5):
        residual={k:s[j] for k,s in groups.items() if s[j]}
        charged=[0]*4
        for k in sorted(residual):
            for index,(dx,dy) in enumerate(((1,0),(0,1),(1,1),(1,-1))):
                other=k[0]+dx,k[1]+dy
                b=residual.get(other,0);a=residual[k]
                cancelled=(abs(a)+abs(b)-abs(a+b))//2
                if cancelled:
                    value=cancelled*(1 if a>0 else -1)
                    residual[k]-=value;residual[other]+=value
                    charged[index]+=cancelled
        e=sum(map(abs,residual.values()))
        need(e+2*sum(charged)==h1[j-1],'pair accounting')
        h2.extend([e,*charged])
    def enc(L):
        z=0
        for u in L[::-1]:z=z*(2**19)+u
        return z.to_bytes(48,'little')
    return (enc([x for c in h0 for x in (c,0,0,0,0)]),
            enc([x for c in h1 for x in (c,0,0,0,0)]),enc(h2))
def exact_rays(groups):
    # Four parallel signed sums, encoded in one integer and decoded via balanced remainders.
    zero=0;caps=bytearray()
    active=[(x,y,sum(v<<(20*j)for j,v in enumerate(vs[1:]))) for (x,y),vs in groups.items() if any(vs[1:])]
    for i,(u,v) in enumerate(a.DIRECTIONS):
        m=defaultdict(int)
        for x,y,w in active:m[u*x+v*y]+=w
        if not any(m.values()):zero|=1<<i
        cost=[0]*4
        for w in m.values():
            for j in range(4):
                w,y=divmod(w+524288,1048576)
                cost[j]+=abs(y-524288)
            need(w==0,'balanced')
        for j in (0,2):
            caps.append(sum(16**h*sum(c<r for c in a.LEVELS)for h,r in enumerate(cost[j:j+2])))
    return zero.to_bytes(20,'little'),bytes(caps)
@functools.lru_cache(maxsize=None)
def col(x,d):return [a.feature(x,j,d) for j in range(d+1)]
def body(d,groups):
    # Independently contract x first. Loop by physical key rows after an exact separable transform.
    v=defaultdict(lambda:[[0]*5 for j in range(d+1)])
    for (x,y),w in groups.items():
        if not w[0]:continue
        for i,h in enumerate(col(x,d)):
            xy=v[y][i]
            for k in range(5):xy[k]+=h*w[k]
    out=bytearray()
    for k,widths in enumerate(a.layout(d)):
        for (i,j),sz in zip(((i,j)for j in range(d+1) for i in range(d+1-j)),widths,strict=True):
            m=sum(w[i][k]*col(y,d)[j]for y,w in v.items())
            out.extend(m.to_bytes(sz,'little',signed=True))
    return bytes(out)
def reassemble(physical):
    g=group(physical)
    r,p,tally2=tally(physical,g)
    f,h=exact_rays(g)
    out={}
    for d in a.DEGREES:
        payload=body(d,g)
        for policy,head in zip(a.POLICIES,(r,p,tally2,tally2+f,tally2+h),strict=True):
            need(len(payload)+len(head)==a.size(policy,d),'length')
            out[d,policy]=(head+payload).ljust(15872,b'\0')
    return out,f,h
def direct_centers(table,sums):
    vals=[0]*5
    for x,row in sums:
        y=table[x]
        for j,v in enumerate(row):vals[j]+=y*v
    return vals
def verify(folder,dst):
    from sources import pin_originals
    pin_originals()
    totals=Counter()
    s=run1.seed()
    led=iter(rows(folder/'ledger.csv'))
    gen=run1.generator
    info=json.loads((folder/'summary.json').read_bytes())
    need(info['seed']==s.hex(),'panel seed')
    tabs={d:run1.make(d)for d in a.DEGREES}
    polys={}
    for d,buf in tabs.items():
        prices,c,*_=b.decode(buf,d)
        b.residuals(prices,c)
        polys[d]={x:sum(w*x**j for j,w in enumerate(c))for x in range(-2048,2049)}
        need(info['grid'][str(d)]==digest(buf),'table')
    builds=iter(rows(folder/'builds.csv'))
    with lzma.open(folder/'events.jsonl.xz','rb')as log:
        for name,fam,physical,qs in gen.generate(s):
            tid=digest(encode_raw(physical))
            acc,z,cps=reassemble(physical)
            for d in a.DEGREES:
                rec=next(builds)
                need(rec['name']==name and int(rec['d'])==d and rec['raw']==tid and rec['family']==fam,'seals')
                need(int(rec['zeros'])==int.from_bytes(z,'little').bit_count() and rec['zero_digest']==digest(z) and
                     rec['caps_digest']==digest(cps) and int(rec['keys'])==len(set(r[:2]for r in physical)),'directions')
            totals['all_rays']+=160
            totals['trees']+=len(acc)
            for i,q in enumerate(qs,1):
                nearest,test,sums=tt(physical,q)
                possible='POSSIBLE' if test(nearest)=='PASS' else 'IMPOSSIBLE'
                is_zero=all(not any(v[1:])for _,v in sums)
                need(is_zero==bool((int.from_bytes(z,'little')>>a.DINDEX[q])&1),'zero')
                totals[possible]+=1
                if is_zero:totals['exact_zero']+=1
                scope=set()
                expect={d:direct_centers(polys[d],sums) for d in a.DEGREES}
                for _ in acc:
                    r=next(led)
                    line=log.readline()
                    need(digest(line.rstrip(b'\n'))==r['proof'],'event')
                    x=json.loads(line)
                    k=(int(r['d']),r['policy'])
                    d,p=k
                    tree=acc[k]
                    scope.add(k)
                    wanted=dict(name=name,family=fam,raw=tid,a=q[0],b=q[1],index=i,d=d,policy=p,tree=digest(tree))
                    ev=x.pop('event')
                    need(x==wanted and all(r[j]==str(v)for j,v in wanted.items()),'id')
                    a.verify(ev,p,d,q,tree,tabs[d])
                    g=ev['trace'][0]
                    if g['action']=='polynomial':
                        need([l+h for l,h in g['box']]==[v*2 for v in expect[d]],'projection center')
                        totals['centers']+=1
                    else:need(is_zero,'unproved zero')
                    ver=test(g['words'])
                    want=dict(verdict=ev['status'],reason=ev['reason'],actual=words(ev['words']),proposal=words(g['words']),feasible=possible,
                              nearest=words(nearest),proposal_verdict=ver,visits=len(ev['visits']),rom=ev['units']['rom'],
                              rom_bytes=ev['rom_bytes'],credits=ev['credits'],mult=ev['mult'],peak=ev['peak'])
                    need(all(r[j]==str(v)for j,v in want.items()),'ledger')
                    need(not ev['words'] or ver=='PASS','accuracy')
                    totals['bills']+=1;totals['delivered']+=int(g['ok'])
                need(scope==acc.keys(),'policy coverage')
        need(next(led,None)is None and next(builds,None)is None and not log.read(),'EOF')
    need(totals['bills']==7680 and totals['trees']==1920,'panel')
    out=dict(status='PASS',totals=dict(totals),events=digest((folder/'events.jsonl.xz').read_bytes()),ledger=digest((folder/'ledger.csv').read_bytes()))
    jwrite(dst,out)
    print(out)
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
