"""Audit all physical bytes, including every unrequested direction's optional summary."""
import sys,lzma,math,json
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_grid as t
from trial_grid import need,digest,s,c
import check_frame as f0
from check_frame import old,v,number
def projected_seal(tree,flags,original,mass,counts,dx,dy):
    need(len(tree)==15872 and tree[0]==4 and 1<=tree[1]<=64 and tree[4:24]==flags and not any(tree[24:32]),'header')
    off=number(tree,2,2)
    index=32
    # Base 2^88 scalarization in offline algebra, with <=64 x 2^48 x 2^18 per lane.
    # The coefficient of every lattice position must equal the signed raw aggregate.
    B=88
    total=defaultdict(int)
    score=0
    for _ in range(tree[1]):
        depth=tree[index];n=number(tree,index+1,2)
        need(depth<=48 and 1<=n<=2048,'size')
        score+=208+70*depth+35*n
        vol=[number(tree,index+3+3*i,3)for i in range(4)]
        index+=15
        dirs=[(number(tree,i,1,True),number(tree,i+1,1,True)) for i in range(index,index+depth*2,2)]
        need(all((u>0 or u==0 and w>0) and abs(w)<=127 for u,w in dirs),'direction')
        need(all(sum(abs(p[j])for p in dirs)<=256 for j in (0,1)),'support')
        index+=2*depth
        mag=[0]*4
        H={}
        for i in range(n):
            a=number(tree,index,13);index+=13
            x,y=(a&511)-128,((a>>9)&511)-128
            a>>=18
            need(-128<=x<=128 and -128<=y<=128 and a>>80==0 and (x,y)not in H,'coefficient')
            q=0
            for j in range(4):
                u=(a>>20*j)&1048575
                z=u-(1<<20)if u>=1<<19 else u
                q+=z<<(B*j)
                mag[j]+=abs(z)
            need(q!=0,'sparsity')
            H[x,y]=q
        need(mag==vol and max(vol)<=262144,'variation')
        for u,w in dirs:
            tmp=defaultdict(int,H)
            for (x,y),p in H.items():tmp[x+u,y+w]-=p
            H={k:z for k,z in tmp.items()if z}
        for k,z in H.items():total[dx*k[0]+dy*k[1]]+=z
        counts['factors']+=depth
        counts['quotient_points']+=n
    need(score<=16000 and index==off,'quote')
    need(original=={k:z for k,z in total.items()if z},'coefficient mismatch')
    for r in range(23):
        wid=(13+min(64,7*r)+7)//8
        step=2**max(0,7*r-64)
        for j in range(r+1):
            here=number(tree,index,wid,True);index+=wid
            exact=mass[(r*r+r)//2+j]
            need(-step<=2*(exact-step*here)<step,'axis moment')
    need(index<=7680 and not any(tree[index:]),'padding')
    counts.update(dict(reconstructions=1,components=tree[1],fields=276))

def inactive(tree):
    b=bytearray(tree[:7680])
    if b[0]==3:b[72:80]=bytes(8)
    return bytes(b)+bytes(8192)
def roots(G,flags):
    # Collect moments by x before y using the validation implementation.
    vec=[old.review_moments({k:t[j]for k,t in G.items()if t[j]})for j in range(1,5)]
    for d in range(23):
        lo=(d*d+d)//2
        for q in vec:
            F=[q[lo+d-i]*math.comb(d,i)for i in range(d+1)]
            if any(F):
                return {h for h,(a,b)in enumerate(v.a.DIRECTIONS)
                        if not (flags>>h)&1 and sum(t*a**(d-j)*b**j for j,t in enumerate(F))==0}
    return set()
def address(buf):
    allpairs=defaultdict(list)
    for a in range(-16,17):
        for b in range(-16,17):
            if not 0<abs(a)+abs(b)<=16:continue
            n=math.gcd(a,b)
            k=n if a>0 or (a==0 and b>0)else -n
            ray=v.a.DIRECTIONS.index((a//k,b//k))
            need(buf[50000+(a+16)*33+b+16]==2*(n-1)+int(k<0),'multiple address')
            allpairs[ray].append((n,k<0,(a,b)))
    need(len(allpairs)==160,'angles')
    pairs={h:[q for _,_,q in sorted(z)]for h,z in allpairs.items()}
    need(all(buf[51089+i]==len(pairs[i])for i in range(160)),'ROM lengths')
    return pairs
def packed_bank(physical,q,buf):
    a,b=q
    # Independently sum the original rows, with no reused projected buckets.
    agg=[0]*5
    for u,v,*vals in physical:
        hi,lo=divmod(u*a+v*b,64)
        x=number(buf,(hi+32)*44,44)
        y=number(buf,(65+lo)*44,44)
        w=(x*y)//(1<<344)+29
        agg[0]+=w
        for i,z in enumerate(vals):agg[i+1]+=z*w
    d,*nums=agg
    p=0
    while max(map(abs,nums))>=2**(99+p):p+=1
    need(p<=269,'exponent')
    parts=[d//2**261]+[(x//2**p)%2**100 for x in nums]
    need(all(0<=x<2**100 for x in parts),'field')
    code=p
    for x in reversed(parts):code=code*(1<<100)+x
    return code.to_bytes(64,'little')
def packets(physical,batch,tabs,counts):
    base=inactive(batch['RayBank'])
    need(all(inactive(batch[m])==base for m in t.METHODS),'base packet')
    if 'Subspace'in batch:need(base==batch['Subspace'],'Subspace')
    cores=dict(Subspace=base)
    if 'Ladder'in batch:cores['Ladder']=batch['Ladder']
    f0.seals(physical,cores,counts)
    counts['physical_packets']+=len(batch)
    flags=base[4:24]
    if base[0]!=3:
        need(all(batch[m]==base for m in t.METHODS),'unused')
        return
    G=v.group(physical)
    pairs=address(tabs['RayBank'])
    selected=roots(G,int.from_bytes(flags,'little'))
    keys=sorted(selected,key=lambda z:(-len(pairs[z]),z))[:7]
    need(list(batch['RayBank'][72:80])==[len(keys)]+keys+[0]*(7-len(keys)),'priority')
    pos=7680
    for d in keys:
        for q in pairs[d]:
            need(batch['RayBank'][pos:pos+64]==packed_bank(physical,q,tabs['RayBank']),'bank field')
            counts['high_precision_entries']+=1;pos+=64
    need(not any(batch['RayBank'][pos:]),'tail padding')
    D=old.review_moments({k:z[0]for k,z in G.items()})
    for m in ('Project','Relift'):
        tree=batch[m];size=tree[72]
        if not size:
            need(tree==base,'no projected bytes')
            continue
        need(1<=size<=7,'directions')
        dirs=tree[73:73+size]
        need(len(set(dirs))==size and set(dirs)<=selected and not any(tree[73+size:80]),'direction binding')
        span=min(10//size,8)*512
        used=7680
        for h in dirs:
            u,w=v.a.DIRECTIONS[h]
            orig=defaultdict(int)
            for x,y,*z in physical:
                orig[x*u+y*w]+=sum(q<<(j*88)for j,q in enumerate(z))
            off=number(tree,used+2,2)
            need(off<=span and not any(tree[used+off:used+span]),'piece')
            virt=(tree[used:used+off]+tree[12800:]).ljust(15872,b'\0')
            projected_seal(virt,flags,{k:z for k,z in orig.items()if z},D,counts,u,w)
            counts['integral_maps']+=1
            used+=span
        need(not any(tree[used:12800]),'gap')
def verify(panel,folder,dest):
    s.pin_originals();t.seed()
    new=s.get('rays_review/audit.py','verify_rates')
    base=s.get('stride_review/audit.py','verify_base')
    methods=t.methods(panel);n,l=t.sizes(panel)
    tabs=t.roms(panel);gen,seed=t.matrix(panel)
    meta=json.loads((folder/'summary.json').read_bytes())
    need(meta['panel']==panel and meta['seed']==seed.hex()and tuple(meta['methods'])==methods and meta['records']==l*n*len(methods),'metadata')
    need({k:digest(x)for k,x in tabs.items()}==meta['tables'],'ROM')
    need(tabs['RayBank'][:c.END]==tabs['Project'][:c.END],'ROM numerical region')
    if 'Sieve16'in tabs:
        e,p,*_=v.b.decode(tabs['Sieve16'],16);v.b.residuals(e,p)
        values={x:sum(w*x**j for j,w in enumerate(p))for x in range(-2048,2049)}
    totals=Counter();neg=[];zeros=[]
    bills=iter(s.rows(folder/'ledger.csv'));records=iter(s.rows(folder/'builds.csv'))
    with lzma.open(folder/'events.jsonl.xz','rb')as f,lzma.open(folder/'packets.bin.xz','rb')as blobs:
        for ix,(name,fam,physical,qs)in enumerate(gen.generate(seed)):
            raw=v.encode_raw(physical);rid=digest(raw)
            batch={}
            for _ in methods:
                b=next(records);m=b['method']
                tree,info=t.build(raw,tabs[m],m)
                need(tree==blobs.read(15872),'stored packet')
                need((b['name'],b['family'],b['raw'],b['tree'])==(name,fam,rid,digest(tree)),'seal identity')
                need(all(b[k]==str('' if x is None else x) for k,x in info.items()),'diagnostics')
                batch[m]=tree
            need(set(batch)==set(methods),'build set')
            packets(physical,batch,tabs,totals)
            for j,q in enumerate(qs,1):
                nearest,decision,st=v.tt(physical,q)
                if not any(any(x[1:])for _,x in st):zeros.append([name,list(q)])
                feas='POSSIBLE'if decision(nearest)=='PASS'else'IMPOSSIBLE'
                if feas=='IMPOSSIBLE':neg.append([name,list(q)])
                seen=set()
                ref=s.oracle.reference(physical,q)
                need(ref.closest==nearest and ref.feasibility==feas,'two truth oracles')
                for _ in methods:
                    row=next(bills);m=row['method']
                    line=f.readline();ev=json.loads(line)
                    z=ev.pop('event');tree=batch[m]
                    tag=s.case_tag(name,fam,rid,j,q,m,digest(tree))
                    need(tag==ev and digest(line.rstrip(b'\n'))==row['proof']and all(row[k]==str(x)for k,x in tag.items()),'call mismatch')
                    if m in t.METHODS:need(new.verify(m,tree,tabs[m],q,z,stats=True),'ray charges')
                    elif m=='Subspace':need(base.verify('Early',tree,tabs[m],q,z,stats=True),'grouped charges')
                    elif m in s.METHODS:need(old.ind.verify(m,tree,tabs[m],q,z),'legacy charges')
                    else:
                        v.a.verify(z,'Sieve',16,q,tree,tabs[m])
                        first=z['trace'][0]
                        if first['action']=='polynomial':need([l+h for l,h in first['box']]==[u*2 for u in v.direct_centers(values,st)],'sieve')
                    x=t.x.judge(z,ref)
                    red=z.get('redirect')
                    need(row['redirect']==('' if red is None else str(red)),'path')
                    if red is not None:totals[m+'_redirects']+=1
                    need(all(str(a)==row[k]for k,a in x.items()),'reported result')
                    missed=0
                    for proposal in z['trace']:
                        correct=decision(proposal['words'])=='PASS'
                        need(correct or not proposal['ok'],'delivery')
                        if correct and not proposal['ok']:missed+=1
                        totals['boxes']+=1
                    need(x['nearest']==s.words(nearest)and x['feasible']==feas and missed==x['accurate_skipped'],'closest')
                    if x['verdict']=='IMPOSSIBLE':need(feas=='IMPOSSIBLE','false impossibility')
                    totals[x['verdict']]+=1
                    totals['receipts']+=1;seen.add(m)
                need(seen==set(methods),'full crossing')
            if panel=='grid'or ix%16==15:print(ix+1,dict(totals),flush=True)
        need(next(bills,None)is None and next(records,None)is None and not f.read()and not blobs.read(),'extra records')
    need(sorted(neg)==meta['impossible']and sorted(zeros)==meta['zeros']and len(neg)+len(zeros)<=l*n,'labels')
    need(totals['physical_packets']==n*len(methods)and totals['receipts']==l*n*len(methods),'crossing')
    record=dict(status='PASS',panel=panel,counts=dict(totals),zeros=len(zeros),impossible=len(neg),
          packets=digest((folder/'packets.bin.xz').read_bytes()),ledger=digest((folder/'ledger.csv').read_bytes()),events=digest((folder/'events.jsonl.xz').read_bytes()))
    s.jwrite(dest,record);print(record)
if __name__=='__main__':verify(sys.argv[1],*map(Path,sys.argv[2:]))
