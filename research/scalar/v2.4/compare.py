"""Run from kit with python3 -IBS compare.py PATH. No oracle feeds the readers."""
import sys,json,os,lzma,hashlib,time,platform
from pathlib import Path
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
os.environ['ASTRA_V22_DIR']=str(B/'old')
import abel,short,sparse2,study,challenge,checkroot,independent23
import run_v2_3_crosspage as co
from study import need,digest,wire,build,referee,PRICE,evaluate,meter,dump,save,fresh
POL=('H','P','X','S23','S31','T14','A14','T18','A1','A13')
def inputs(seed):
    old,_,_=study.hydrate()
    oldseed=json.loads((B/'parent_seed.json').read_bytes())['seed']
    return old+[(p,*r)for p,ls in [('astra',fresh.streams(oldseed)),('cobalt',co.prospective_suite()),('new',challenge.streams(seed))]for r in ls]
def check(z,ref):
    need(z['credits']==sum(v*PRICE[k] for k,v in z['units'].items())<=24576,'arith')
    need(len(z['visits'])<=15 and len(z['opens'])<=2 and len(z['trace'])<=z['attempts']<=10,'access')
    for t in z['trace']:
        box=t['box'];bits=t.get('bits',128)
        independent23.gate_check(box,t['words'],t['ok'])
        need(ref.contains(*box[0],*zip(*box[1:]),1<<bits),'containment')
        ok,u=ref.check(t['words']) if t['words'] else ('empty',None)
        need(not t['ok'] or ok=='YES','wrong')
        t.update(verdict=ok,upper=u if t['ok'] else None)
    need(bool(z['words'])==(z['status']=='YES') and (not z['words'] or z['trace'][-1]['ok'] and z['trace'][-1]['words']==z['words']),'vector')
def prep(rows,m,times):
    raw=wire(rows);tic=time.perf_counter_ns
    a=tic();h,_=co.seal_H_mmr(raw,m,True);b=tic()
    t,k=build(raw,m);c=tic()
    need(independent23.check(rows,m,t),'histogram')
    trees={'H':h,'P':t,'X':t}
    expense={'H':b-a,'P':c-b,'X':c-b}
    for n in [23,31]:
        start=tic();s=sparse2.repack(t,k) if k<=n else t
        expense['S'+str(n)]=c-b+tic()-start
        need((k>n and t==s) or sparse2.verify(t,s,m,rows),'S packing')
        trees['S'+str(n)]=s
    for label,p in [('T18',0),('A1',1),('A13',13)]:
        start=tic();buf=abel.seal(t,p);expense[label]=c-b+tic()-start
        need(checkroot.check(buf,rows,p),'factor')
        trees[label]=buf
    for u,v in [('T14','T18'),('A14','A13')]:
        trees[u]=trees[v];expense[u]=expense[v]
    times.update(expense)
    need(all(len(x)==15872 for x in trees.values()),'space')
    return raw,k,trees
def request(label,raw,t,rom,q,m):
    if label=='H':return co.read_tight(rom,raw,q,m,t)
    if label in ('P','X'):return evaluate(rom,t,m,q,label)
    if label.startswith('S'):return sparse2.reader(rom,t,m,q)
    if label.endswith('14'):return short.read(t,rom,q)
    return abel.read(t,rom,q,detail=label=='A13')
def controls(rom):
    counts={'coeff_reject':0,'budget':0,'impossible':0}
    for rows in (study.witness(),[(k%257-128,128,-128,-1,1) for k in range(2048)],[(0,0,0,0,0)]*2048):
        t,_=build(wire(rows),7)
        x=abel.seal(t,13)
        for i in [0,97,194,291,388,506]:
            b=bytearray(x);b[i+3]^=1
            try:checkroot.check(b,rows,13)
            except ValueError:counts['coeff_reject']+=1
            else:raise ValueError('corrupt field')
        for q in (1,16,-1,-16):
            z=abel.read(x,rom,q,True)
            check(z,referee.reference(rows,q))
            need(abel.read(x,rom,q,True,z['credits']-1)['reason']=='budget','budget')
            counts['budget']+=1
            if rows[0][1]==-1 and q==1:
                need(z['reason']=='hold','order15')
                counts['impossible']+=1
    need(counts['impossible']==1,'negative control')
    return counts
def run(out):
    data=json.loads((B/'draw24.json').read_bytes())
    fr=(B/'freeze24.json').read_bytes()
    need(digest(fr)==data['binding'] and all(digest((B/k).read_bytes())==h for k,h in json.loads(fr).items()),'freeze')
    out.mkdir()
    clock=time.perf_counter_ns;start=clock()
    rom=meter.table();tests=controls(rom)
    inp=inputs(data['seed']);need(len(inp)==416,'panels')
    rec=[];builds=[];timings=[];ids=set();extra=bytearray()
    with lzma.open(out/'proofs.xz','xb',preset=2)as f:
        for i,(panel,name,family,m,rows,qs)in enumerate(inp):
            times={};raw,n,trees=prep(rows,m,times)
            need(len(raw)==20480 and len(set(qs))==len(qs)==4,'format')
            if panel in ('new','cobalt'):extra.extend(raw)
            info=dict(panel=panel,name=name,family=family,m=m,raw=digest(raw),keys=n)
            dig={label:digest(t)for label,t in trees.items()}
            builds.append(dict(**info,multiset=digest(wire(sorted(rows))),root=digest(trees['A13'][:512]),
                          powers=' '.join(map(str,trees['A13'][97:485:97])),**dig))
            timings.extend(dict(panel=panel,name=name,q=0,method=k,action='seal',ns=v)for k,v in times.items())
            for j,q in enumerate(qs):
                ident=panel,name,q;need(ident not in ids,'dupe');ids.add(ident)
                ref=referee.reference(rows,q)
                shift=(4*i+j)%len(POL)
                for label in POL[shift:]+POL[:shift]:
                    tick=clock();z=request(label,raw,trees[label],rom,q,m);elapsed=clock()-tick
                    timings.append(dict(panel=panel,name=name,q=q,method=label,action='query',ns=elapsed))
                    check(z,ref)
                    if label!='H':need(z['reason']!='budget' and not z['opens'],'cap hit')
                    key=dict(**info,q=q,method=label,tree=dig[label])
                    rec.append(dict(**key,yes=int(bool(z['words'])),zero=int(ref.zero),stage=z['reason'],
                          words=' '.join('%04x'%x for x in z['words']),upper=z['trace'][-1]['upper'] if z['words'] else '',
                          visits=len(z['visits']),pages=len(z['opens']),attempts=z['attempts'],credits=z['credits'],
                          div=z['units']['FloorDiv'],rom=z['units']['rom'],gates=len(z['trace'])))
                    f.write((dump(dict(**key,event=z))+'\n').encode())
            if (i+1)%64==0:print('streams',i+1,flush=True)
    need(len(rec)==16640,'complete')
    save(out/'ledger.csv',rec);save(out/'builds.csv',builds);save(out/'times.csv',timings)
    (out/'supplement.bin').write_bytes(extra)
    (out/'controls.json').write_text(dump(tests)+'\n')
    (out/'host.json').write_text(dump(dict(elapsed_ns=clock()-start,python=platform.python_version()))+'\n')
    print('readers checked',len(rec))
if __name__=='__main__':run(Path(sys.argv[1]))
