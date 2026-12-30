"""Audit repeated-geometry extension against signed grouped coefficients and every physical call."""
import sys,os,lzma,json
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate as t
from evaluate import s,need,digest,c,g
import recheck as alt
from recheck import old,v,number,projected_seal,f0,address,packed_bank,roots,inactive
def packets(physical,batch,tabs,counts):
    G=v.group(physical)
    # Identities are critical even for two new packets that happen to be identical.
    for method,tree in batch.items():
        base=inactive(tree)
        f0.seals(physical,{'Subspace':base},counts)
        counts['physical_packets']+=1
        if method=='Early' or base[0]!=3:
            need(tree==base,'full equality')
            continue
        flags=base[4:24]
        selected=roots(G,int.from_bytes(flags,'little'))
        if method=='RayBank':
            pairs=address(tabs[method])
            keys=sorted(selected,key=lambda z:(-len(pairs[z]),z))[:7]
            need(list(tree[72:80])==[len(keys)]+keys+[0]*(7-len(keys)),'priority')
            pos=7680
            for d in keys:
                for q in pairs[d]:
                    need(tree[pos:pos+64]==packed_bank(physical,q,tabs['RayBank']),'variable fields')
                    counts['high_precision_entries']+=1;pos+=64
            need(not any(tree[pos:]),'bank pad')
            continue
        D=old.review_moments({k:z[0]for k,z in G.items()})
        size=tree[72]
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
    s.pin_originals();t.twin.supp.seed()
    new=s.get('rays_review/audit.py','verify_rates')
    base=s.get('stride_review/audit.py','verify_base')
    methods=t.methods(panel);n,l=t.sizes(panel)
    tabs=t.roms(panel);gen,seed=t.matrix(panel)
    meta=json.loads((folder/'summary.json').read_bytes())
    need(meta['panel']==panel and meta['seed']==seed.hex()and tuple(meta['methods'])==methods and meta['records']==l*n*len(methods),'metadata')
    need({k:digest(x)for k,x in tabs.items()}==meta['tables'],'ROM')
    if panel=='confirm':need(tabs['RayBank'][:c.END]==tabs['Twin'][:c.END],'ROM numerical region')
    if 'Sieve16'in tabs:
        e,p,*_=v.b.decode(tabs['Sieve16'],16);v.b.residuals(e,p)
        values={x:sum(w*x**j for j,w in enumerate(p))for x in range(-2048,2049)}
    twins=defaultdict(list);totals=Counter();neg=[];zeros=[]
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
            token=digest(s.dump(sorted(v.group(physical).items())).encode())
            if panel in ('repeat','confirm'):
                twins[token].append((name,rid,digest(batch['Twin']),[]))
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
                    if m in ('Twin','Stencil','RayBank'):
                        need(new.verify('RayBank'if m=='RayBank'else 'Relift',tree,tabs[m],q,z,stats=True),'redirect charges')
                        if m=='Twin'and panel in ('repeat','confirm'):twins[token][-1][3].append((q,digest(s.dump(z).encode())))
                    elif m=='Early':need(base.verify('Early',tree,tabs[m],q,z,stats=True),'grouped charges')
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
            if True:print(ix+1,dict(totals),flush=True)
        need(next(bills,None)is None and next(records,None)is None and not f.read()and not blobs.read(),'extra records')
    need(sorted(neg)==meta['impossible']and sorted(zeros)==meta['zeros']and len(neg)+len(zeros)<=l*n,'labels')
    need(totals['physical_packets']==n*len(methods)and totals['receipts']==l*n*len(methods),'crossing')
    if panel in ('repeat','confirm'):
        need(len(twins)==4 and all(len(pair)==2 for pair in twins.values()),'matching')
        for left,right in twins.values():
            need(left[:2]!=right[:2] and left[1]!=right[1] and left[2:]==right[2:] and len(left[3])==544,'physical invariance')
            totals['physical_pairs']+=1;totals['identical_events']+=544
    record=dict(status='PASS',panel=panel,counts=dict(totals),zeros=len(zeros),impossible=len(neg),
          packets=digest((folder/'packets.bin.xz').read_bytes()),ledger=digest((folder/'ledger.csv').read_bytes()),events=digest((folder/'events.jsonl.xz').read_bytes()))
    s.jwrite(dest,record);print(record)
if __name__=='__main__':verify(sys.argv[1],*map(Path,sys.argv[2:]))
