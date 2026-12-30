"""Full recorded-event audit using a second grouping, a third physical enclosure and independently rebuilt seals."""
import os,json,lzma,sys,math,heapq
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s
from study import ROOT,need,c,clock,words,digest,rows,save,jwrite
was=sys.modules.get('run')
sys.modules['run']=s.old
v=s.get('plane/verify.py','verify_prior')
if was is None:sys.modules.pop('run')
else:sys.modules['run']=was
ind=s.get('oblique_review/audit.py','ind_bills')
def quotient(P,u,v):
    # Long division with a lexicographic priority queue. The nonconstant coefficient
    # is -1. A valid factor cancels every terminal coefficient before leaving the box.
    z=dict(P);queue=list(P.keys());heapq.heapify(queue)
    out={}
    while queue:
        k=heapq.heappop(queue)
        val=z.pop(k)
        if not any(val):continue
        need(-128<=k[0]<=128 and -128<=k[1]<=128 and len(out)<2048,'Laurent division')
        out[k]=val
        target=k[0]+u,k[1]+v
        if target in z:z[target]=tuple(x+y for x,y in zip(z[target],val))
        else:z[target]=val;heapq.heappush(queue,target)
    need(out and all(sum(abs(z[j])for z in out.values())<=262144 for j in range(4)),'quotient support')
    return out
@lru_cache(maxsize=257)
def powers(a):return tuple(a**i for i in range(23))
def review_moments(vec):
    # Contract y first. Match each column to the exact mixed moment before bit truncation.
    cols=defaultdict(lambda:[0]*23)
    for (x,y),z in vec.items():
        if z:
            col=cols[x]
            for i,a in enumerate(powers(y)):col[i]+=z*a
    return tuple(sum(powers(x)[i]*row[j]for x,row in cols.items())for r in range(23)for i,j in ((k,r-k)for k in range(r+1)))
def unpack_matches(blob,D,N):
    q=int.from_bytes(blob,'little')
    bits=0;idx=0
    for r in range(23):
        for _ in range(r+1):
            for j,vec in enumerate((D,*N)):
                width,step=ind.format_for(r,j==0)
                x=q>>bits&(2**width-1)
                if x>=2**(width-1):x-=2**width
                actual=vec[idx]
                need(2*x*(1<<step)-(1<<step)<=2*actual<(2*x+1)*(1<<step),'packed moment')
                bits+=width
            idx+=1
    need(len(blob)==(bits+7)//8 and q>>bits==0,'moment suffix')
def check_list(tree,items,pos,mass):
    w=14 if mass else 13
    for (x,y),t in sorted(items.items()):
        a=0
        for v0 in t[-4:][::-1]:a=(a<<20)|(v0%1048576)
        if mass:a=(a<<12)|t[0]
        a=(a<<18)|((y+128)<<9)|(x+128)
        need(int.from_bytes(tree[pos:pos+w],'little')==a,'list entry')
        pos+=w
    return pos
def verify_seals(physical,seals,counts):
    g=v.group(physical)
    P={k:z[1:]for k,z in g.items()if any(z[1:])}
    flags,unused=v.exact_rays(g)
    D=review_moments({k:z[0]for k,z in g.items()})
    cache={};vals={}
    totals=Counter()
    for name,tree in seals.items():
        if name not in s.METHODS:
            d=int(name[-2:])
            left=v.tally(physical,g)[2]+flags+v.body(d,g)
            need(tree==left.ljust(15872,b'\0'),'Sieve bytes')
            continue
        mode,m=tree[:2]
        num=int.from_bytes(tree[2:4],'little')
        d=tuple((int.from_bytes(tree[i:i+1],'little',signed=True),int.from_bytes(tree[i+1:i+2],'little',signed=True))
                 for i in range(36,36+2*m,2))
        need(m<=18 and (not m or name in ind.FACTORED) and not any(tree[36+m*2:80]),'header')
        need(tree[4:24]==flags,'exact zero mask')
        if d not in cache:
            H=P
            for u,w in d:
                need((u>0 or u==0 and w>0)and math.gcd(u,w)==1 and max(abs(w),u)<=64,'direction')
                H=quotient(H,u,w)
            need(c.check(P,H,d),'coefficient identity')
            cache[d]=H
        H=cache[d]
        totals['checked_binomials']+=m
        want_mode=(0 if not P else 1 if name in ind.SPARSE and len(g)<=128 else 2 if name in ind.SPARSE and len(H)<=128 else 3)
        need(mode==want_mode and num==(len(g) if mode==1 else len(H)),'support')
        for j in range(4):need(ind.uint(tree,24+3*j,3)==sum(abs(z[j])for z in H.values()),'charge')
        size=ind.packet_size(mode,num,22)
        need(size<=7680 and not any(tree[size:]),'length')
        if mode==1:need(check_list(tree,g,80,True)==size,'full list')
        elif mode==2:unpack_matches(tree[check_list(tree,H,80,False):size],D,())
        elif mode==3:
            if d not in vals:
                vals[d]=[review_moments({k:z[j] for k,z in H.items()})for j in range(4)]
            unpack_matches(tree[80:size],D,vals[d])
        counts['verified_fields']+=276*(1 if mode==2 else 5 if mode==3 else 0)
    counts.update(totals)
    counts['trees']+=len(seals);counts['rays']+=160
    return flags
def verify(which,folder,dst):
    s.pin_originals()
    s.locked()
    gen,seed=s.matrix(which)
    bills=iter(rows(folder/'ledger.csv'));records=iter(rows(folder/'builds.csv'))
    meta=json.loads((folder/'summary.json').read_bytes())
    need(meta['panel']==which and meta['seed']==seed.hex() and tuple(meta['methods'])==s.NAMES,'metadata')
    common=c.make()
    c.certify(common)
    tabs={k:common for k in s.METHODS}
    ps={}
    for tag in s.NAMES[:2]:
        d=int(tag[-2:]);tabs[tag]=s.reader.make(d)
        e,p,*_=v.b.decode(tabs[tag],d)
        v.b.residuals(e,p)
        ps[tag]={x:sum(w*x**j for j,w in enumerate(p))for x in range(-2048,2049)}
    need({k:digest(b)for k,b in tabs.items()}==meta['tables'],'ROM')
    totals=Counter();neg=[];zeros=[]
    with lzma.open(folder/'events.jsonl.xz','rb')as f:
        for ix,(name,fam,physical,qs)in enumerate(gen.generate(seed)):
            raw=v.encode_raw(physical);rid=digest(raw)
            seals={}
            for _ in s.NAMES:
                r=next(records);t=r['method']
                tree,info=s.prepare(raw,t)
                need(r['name']==name and r['family']==fam and r['raw']==rid and r['tree']==digest(tree),'identity')
                need(all(str(vv if vv is not None else '')==r[k]for k,vv in info.items()),'build diagnostics')
                seals[t]=tree
            need(set(seals)==set(s.NAMES),'all readers')
            flags=verify_seals(physical,seals,totals)
            for j,q in enumerate(qs,1):
                nearest,decision,st=v.tt(physical,q)
                if not any(any(x[1:])for _,x in st):zeros.append([name,list(q)])
                feas='POSSIBLE'if decision(nearest)=='PASS'else'IMPOSSIBLE'
                if feas=='IMPOSSIBLE':neg.append([name,list(q)])
                methods=set()
                for _ in s.NAMES:
                    row=next(bills)
                    t=row['method']
                    line=f.readline()
                    event=json.loads(line)
                    ev=event.pop('event')
                    tree=seals[t]
                    wanted=s.case_tag(name,fam,rid,j,q,t,digest(tree))
                    need(digest(line.rstrip(b'\n'))==row['proof']and wanted==event and all(row[k]==str(z)for k,z in wanted.items()),'record identity')
                    if t in s.METHODS:
                        need(ind.verify(t,tree,tabs[t],q,ev),'word and bill')
                    else:
                        v.a.verify(ev,'Sieve',int(t[-2:]),q,tree,tabs[t])
                        g=ev['trace'][0]
                        if g['action']=='polynomial':
                            need([l+h for l,h in g['box']]==[u*2 for u in v.direct_centers(ps[t],st)],'center')
                    need(int(row['gates'])==len(ev['trace']) and row['actual']==words(ev['words']) and row['verdict']==ev['outcome'],'report')
                    missed=0
                    for g in ev['trace']:
                        totals['boxes']+=1
                        pass_true=decision(g['words'])=='PASS'
                        if g['ok']:need(pass_true,'true target failed')
                        elif pass_true:missed+=1
                    if ev['words']:totals['deliveries']+=1
                    if ev['outcome']=='IMPOSSIBLE':
                        need(feas=='IMPOSSIBLE','false negative')
                        totals['impossible']+=1
                    need(row['nearest']==words(nearest)and row['feasible']==feas and int(row['accurate_skipped'])==missed,'truth')
                    summary=dict(reason=ev['reason'],proposal=words(ev['trace'][-1]['words']),rom=ev['units']['rom'],rom_bytes=ev['rom_bytes'],
                                 mult=ev['mult'],peak=ev['peak'],credits=ev['credits'],visits=len(ev['visits']))
                    need(all(str(x)==row[k]for k,x in summary.items()),'costs')
                    totals['bills']+=1
                    methods.add(t)
                need(methods==set(s.NAMES),'coverage')
            if ix%32==31:print(ix+1,dict(totals),flush=True)
        need(next(bills,None)is None and next(records,None)is None and not f.read(),'end')
    need(sorted(neg)==meta['impossible'] and sorted(zeros)==meta['zeros'] and len(neg)+len(zeros)<=512,'truth markers')
    need(totals['trees']==1024 and totals['bills']==4096,'receipt count')
    res=dict(status='PASS',panel=which,counts=dict(totals),zeros=len(zeros),impossible=len(neg),
             ledger=digest((folder/'ledger.csv').read_bytes()),events=digest((folder/'events.jsonl.xz').read_bytes()))
    jwrite(dst,res)
    print(res)
if __name__=='__main__':verify(sys.argv[1],*map(Path,sys.argv[2:]))
