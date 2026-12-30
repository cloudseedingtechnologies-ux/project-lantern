"""Stored evidence checker for the four grouped-frame panels.

Alternate x-outer contraction, direct ray aggregation, sparse Laurent multiplication,
Taylor and Padé raw enclosures, explicit charges and byte-bound request joins.
"""
import sys,os,lzma,json,math
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_all as t
from run_all import s,c,need,digest,PROGS
sys.modules['study']=s
old=s.get('oblique/check.py','previous_checker')
v=old.v
def flat(groups):
    mask=0
    terms=[(x,y,sum(v[j+1]<<(20*j)for j in range(4))) for (x,y),v in groups.items() if any(v[1:])]
    for h,(a,b) in enumerate(v.a.DIRECTIONS):
        line=defaultdict(int)
        for x,y,w in terms:line[x*a+y*b]+=w
        mask|=(not any(line.values()))<<h
    return mask.to_bytes(20,'little'),b''
# Previous check only reads the masks. Independent explicit sum at every ray.
v.exact_rays=flat
def number(blob,i,n,signed=False):
    need(i>=0 and i+n<=len(blob),'record offset')
    return int.from_bytes(blob[i:i+n],'little',signed=signed)
def recovered(tree,flags,original,mass,counts):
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
        for k,z in H.items():total[k]+=z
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
def seals(physical,trees,counts):
    fall={}
    group=v.group(physical)
    flags=flat(group)[0]
    original={p:sum(x<<(j*88)for j,x in enumerate(r[1:]))for p,r in group.items()if any(r[1:])}
    mass=old.review_moments({p:r[0]for p,r in group.items()})
    for name,b in trees.items():
        if name in PROGS and b[0]==4:
            recovered(b,flags,original,mass,counts)
        else:
            key='Ladder'if name in PROGS else name
            need(key not in fall or fall[key]==b,'fallback mismatch')
            fall[key]=b
            counts['base_equivalents']+=1
    if fall:
        k=Counter()
        need(old.verify_seals(physical,fall,k)==flags,'directions')
        counts['base_fields']+=k['verified_fields']
        counts['base_factors']+=k['checked_binomials']
    counts.update(dict(rays=160,trees=len(trees)))
def verify(panel,folder,dest):
    s.pin_originals();t.seed()
    new=s.get('stride_review/audit.py','verify_rates')
    methods=t.methods(panel);n=t.slots(panel)
    tabs=t.buffers(panel);gen,seed=t.matrix(panel)
    meta=json.loads((folder/'summary.json').read_bytes())
    need(meta['panel']==panel and meta['seed']==seed.hex()and tuple(meta['methods'])==methods and meta['records']==4*n*len(methods),'metadata')
    need({k:digest(x)for k,x in tabs.items()}==meta['tables'],'ROM')
    if 'Sieve16'in tabs:
        e,p,*_=v.b.decode(tabs['Sieve16'],16);v.b.residuals(e,p)
        values={x:sum(w*x**j for j,w in enumerate(p))for x in range(-2048,2049)}
    totals=Counter();neg=[];zeros=[]
    bills=iter(s.rows(folder/'ledger.csv'));records=iter(s.rows(folder/'builds.csv'))
    pairs={}
    with lzma.open(folder/'events.jsonl.xz','rb')as f:
        for ix,(name,fam,physical,qs)in enumerate(gen.generate(seed)):
            raw=v.encode_raw(physical);rid=digest(raw)
            batch={}
            for _ in methods:
                b=next(records);m=b['method']
                tree,info=t.build(raw,m)
                need((b['name'],b['family'],b['raw'],b['tree'])==(name,fam,rid,digest(tree)),'seal identity')
                need(all(b[k]==str('' if x is None else x) for k,x in info.items()),'diagnostics')
                batch[m]=tree
            need(set(batch)==set(methods),'build set')
            seals(physical,batch,totals)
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
                    if m in PROGS:need(new.verify('Early',tree,tabs[m],q,z,stats=True),'stride charges')
                    elif m in s.METHODS:need(old.ind.verify(m,tree,tabs[m],q,z),'legacy charges')
                    else:
                        v.a.verify(z,'Sieve',16,q,tree,tabs[m])
                        first=z['trace'][0]
                        if first['action']=='polynomial':need([l+h for l,h in first['box']]==[u*2 for u in v.direct_centers(values,st)],'sieve')
                    x=s.judge(z,ref)
                    need(all(str(a)==row[k]for k,a in x.items()),'reported result')
                    missed=0
                    for proposal in z['trace']:
                        correct=decision(proposal['words'])=='PASS'
                        need(correct or not proposal['ok'],'delivery')
                        if correct and not proposal['ok']:missed+=1
                        totals['boxes']+=1
                    need(x['nearest']==s.words(nearest)and x['feasible']==feas and missed==x['accurate_skipped'],'closest')
                    if x['verdict']=='IMPOSSIBLE':need(feas=='IMPOSSIBLE','false impossibility')
                    if fam in ('plain','split')and panel=='new':
                        # Keep only the event and exact bytes of the seal, removing physical identity.
                        key=(name.split('_')[0],q,m)
                        if fam=='plain':pairs[key]=tree,z
                        else:
                            need(pairs.pop(key)==(tree,z),'physical-split instability')
                            totals['identical_pair_checks']+=1
                    totals[x['verdict']]+=1
                    totals['receipts']+=1;seen.add(m)
                need(seen==set(methods),'full crossing')
            if ix%16==15:print(ix+1,dict(totals),flush=True)
        need(next(bills,None)is None and next(records,None)is None and not f.read(),'extra records')
    need(not pairs and (panel!='new'or totals['identical_pair_checks']==32*4),'paired coverage')
    need(sorted(neg)==meta['impossible']and sorted(zeros)==meta['zeros']and len(neg)+len(zeros)<=4*n,'labels')
    need(totals['trees']==n*len(methods)and totals['receipts']==4*n*len(methods),'crossing')
    record=dict(status='PASS',panel=panel,counts=dict(totals),zeros=len(zeros),impossible=len(neg),
          ledger=digest((folder/'ledger.csv').read_bytes()),events=digest((folder/'events.jsonl.xz').read_bytes()))
    s.jwrite(dest,record);print(record)
if __name__=='__main__':verify(sys.argv[1],*map(Path,sys.argv[2:]))
