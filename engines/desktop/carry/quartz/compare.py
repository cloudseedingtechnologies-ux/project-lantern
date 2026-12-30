"""Exploratory fixed-alphabet comparison. Source panels are already scored. No new seed."""
from pathlib import Path
from collections import Counter
import sys,runpy,json,time,lzma,os
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'lift')]
import builder as b
import evaluate as h
from evaluate import need,s,reader,digest
from builder import atlas
qa=runpy.run_path(str(HOME/'quartz_review/audit.py'))
variants=('All544','Active','QuartzDense','Quartz')
def grid():
    for tag in ('grid','repeat','confirm'):
        gen,key=h.matrix(tag)
        for name,fam,p,qs in gen.generate(key):
            yield tag,name,fam,p,qs
    # Stress controls exercise symmetry, full occupancy, asymmetry and exact subnormal boundaries.
    L=atlas['ALL']
    B=runpy.run_path(str(HOME/'atlas_refine/close.py'))
    for n,p in B['controls']():yield 'control','edge'+n,'threshold',p,[(1,0)]
    for name in ('upper','lower'):
        yield 'control',name,'threshold',tuple(reader.unpack((HOME/'bank_boundary'/(name+'.bin')).read_bytes())),[(1,0)]
    guard=tuple([(0,0,128,0,0,0),(1,-1,-128,0,0,0)]*1024)
    yield 'control','orthogonal','zero-screen',guard,[(i,i)for i in range(-8,9)if i]
    for k in range(4):
        p=[]
        for i in range(2048):
            x=i%257-128;y=(i*i*17+i*21+i//257)%257-128
            u=(i*67+5)%257-128
            v=((i+7)*(i+53))%257-128
            z=(i*101+83)%257-128
            if k==0:p.append((0,x,u,v,z,128))
            if k==1:p.append((x,0,u,v,z,128))
            if k==2:p.append((x,(i*111+31)%257-128,u,v,z,128))
            if k==3:p.append((x,y,u,v,z,128))
        yield 'control','support'+str(k),'support',tuple(p),L
def tables():return {t:b.make()if t.startswith('Quartz')else b.old()for t in variants}
def shrink(meta):
    return dict(estimated=meta['credits'],rom=meta['rom_bytes'],raw_bytes=meta['logical_raw_bytes'],
                first=meta['x_weights'],second=meta['y_weights'],witness=meta['projected_witness_passes'],details=s.dump(meta))
def pilot():
    h.seed()
    p=next(grid())[3]
    table=tables()
    for t in variants:
        start=time.process_time();tree,v=b.build(p,table[t],t)
        print(t,v['credits'],round(time.process_time()-start,5),digest(tree))
def run(dst):
    h.seed();s.pin_originals();dst.mkdir()
    stored=tables();weights=qa['verify_rom'](stored['Quartz'])
    # Spot check with the independent raw-row oracle, then audit every read below.
    builds=[];votes=[];truth=Counter();stat=Counter()
    times=[];hashes={}
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log,lzma.open(dst/'packets.bin.xz','xb',preset=2)as packets:
        for ix,(p,name,fam,rows,qs)in enumerate(grid()):
            raw=reader.pack(rows);rid=digest(raw);TT={}
            nx=len({r[0]for r in rows});ny=len({r[1]for r in rows})
            for t in variants[ix%4:]+variants[:ix%4]:
                wall=time.monotonic_ns();start=time.process_time_ns()
                tree,meta=b.build(rows,stored[t],t)
                elapsed=time.process_time_ns()-start;ws=time.monotonic_ns()-wall
                times.append(dict(panel=p,name=name,method=t,cpu=elapsed,wall=ws))
                TT[t]=tree;packets.write(tree)
                builds.append(dict(panel=p,name=name,family=fam,raw=rid,method=t,tree=digest(tree),nx=nx,ny=ny,**shrink(meta)))
                need(len(tree)==15872 and meta['y_weights']==544*(min(nx,ny)if t in ('Active','Quartz')else 257),'dimensions')
                if t=='QuartzDense':need(meta['credits']==4726420+26632*meta['projected_witness_passes']+meta['projected_witness_queries'],'dense tariff')
            need(TT['Quartz']==TT['QuartzDense']and TT['All544']==TT['Active'],'occupancy changed packet')
            tree=TT['Quartz'];old=TT['All544']
            tid=digest(tree);oid=digest(old)
            hashes[(p,name)]=tid
            # Unused bytes must be zero.
            need(all(not any(tree[i*512+28*18:(i+1)*512])for i in range(30))and not any(tree[30*512+112:]),'pad')
            for j,q in enumerate(qs,1):
                base=atlas['read'](old,stored['All544'],q)
                ev=b.read(tree,stored['Quartz'],q)
                need(qa['verify'](rows,q,weights,tree,ev),'independent audit')
                ref=s.oracle.reference(rows,q)
                need(ref.feasibility in ('POSSIBLE','IMPOSSIBLE'),'unknown')
                def judge(e):
                    y=e['outcome']
                    need(bool(e['words'])==(y=='YES'),'positive receipt')
                    if y=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','false negative')
                    if y=='YES':need(ref.check(e['words'])[0]=='PASS','false acceptance')
                    return y
                before=judge(base);after=judge(ev)
                if name=='orthogonal':need(after=='YES' and ev['words']==(0,0,0,0)and ev['trace'][0]['box'][1]==(0,0),'screen')
                key=dict(panel=p,name=name,family=fam,raw=rid,a=q[0],b=q[1],index=j,method='Quartz',tree=tid,original_tree=oid)
                data=s.dump(dict(**key,event=ev,original=base)).encode()
                log.write(data+b'\n')
                ok,upper=ref.check(ev['trace'][0]['words'])
                votes.append(dict(**key,verdict=after,actual=s.words(ev['words']),credits=ev['credits'],feasible=ref.feasibility,
                    nearest=s.words(ref.closest),reason=ev['reason'],upper=upper if after=='YES'else'',
                    visits=len(ev['visits']),before=before,old_actual=s.words(base['words']),old_cost=base['credits'],
                    proof=digest(data)))
                stat[p+'_'+after]+=1;truth[p+'_'+ref.feasibility]+=1
                stat[p+'_lost']+=int(before=='YES'and after!='YES')
                stat[p+'_changed']+=int(before==after=='YES'and ev['words']!=base['words'])
            print(p,name,len(votes),flush=True)
    need(len(votes)==15259 and len(builds)==160,'row count')
    for t in ('repeat','confirm'):
        ids=[x for (panel,_),x in hashes.items()if panel==t]
        need(ids[::2]==ids[1::2]and len(set(ids))==4,'packet symmetry')
    for fn,data in [('builds',builds),('ledger',votes),('host',times)]:s.save(dst/(fn+'.csv'),data)
    info=dict(status='PASS',records=len(votes),builds=len(builds),trees=len(hashes),counts=stat,feasibility=truth,rom=digest(b.make()),
              bindings={str(k.relative_to(HOME)):digest(k.read_bytes())for k in (HERE/'builder.py',HOME/'quartz_review/audit.py',Path(__file__).resolve())})
    s.jwrite(dst/'summary.json',info);print(dict(stat),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='pilot':pilot()
    else:run(Path(sys.argv[1]))
