"""Joint per-request comparison. The checker is outside all online budgets."""
from pathlib import Path
import sys, time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
def fixed(panel):
    if panel!='dev':return {}
    idx={(*key(r),r['method']):r for r in rows(AS/'results/ledger.csv')}
    idx.update({(*key(r),'S31'):r for r in rows(AS/'sparse.csv')})
    need(len(idx)==1152*4,'pinned sizes')
    return idx
def verify_old(r,z):
    need(r['words']==z['words'] and r['tree']==z['tree'],'old words or tree')
    need(int(r.get('cost',r.get('credits')))==z['credits'] and int(r['visits'])==z['visits'] and int(r['div'])==z['div'],'old cost')
    if 'pages' in r:need(int(r['pages'])==z['opens'] and int(r['rom'])==z['rom'],'old visits')
def ccheck(records):
    r=json.loads(next(CO.glob('*_receipt.json')).read_text())['panels']
    total=0
    for panel,methods in r.items():
        panel='prospective' if panel=='prospective_256' else panel
        for m,audit in methods.items():
            t=m.replace('-','')
            rr=[z for z in records if z['panel']==panel and z['method']==t]
            if not rr:continue
            need(len(rr)==audit['total'] and sum(z['status']=='YES' for z in rr)==audit['certified'],'cobalt')
            need(sum(z['opens']for z in rr)==audit['raw_opens'] and max(z['credits']for z in rr)==audit['max_credits'],'Cobalt cost')
            need(round(sum(z['credits']for z in rr)/len(rr),1)==audit['mean_credits'],'Cobalt mean')
            total+=len(rr)
    return total
def run(out,panel,methods,seed=None,only=None):
    out.mkdir(exist_ok=False)
    pin_originals()
    init=clock()
    rom=meter.table()
    need(len(rom)==69649,'rom')
    setup=clock()-init
    new=set(methods)-set(BASE)
    if new:
        import device as d
        start=clock();alt=d.tables(new,rom);alt_setup=clock()-start
    else:alt_setup=0
    records=[];work=[];requests=set();idx=fixed(panel);pins=0
    t0=clock()
    with lzma.open(out/'events.jsonl.xz','xb',preset=2) as f:
        for ix,item in enumerate(data(panel,seed)):
            p,n,fam,m,raw,qs,reuse=item
            if only and not only(p,n):continue
            base=inputs_check(item)
            trees,build_ns=baseline_seal(raw,m,methods)
            if new:
                ext,ns=d.seal_many(raw,m,new,alt)
                trees.update(ext);build_ns.update(ns)
            tree_ids={t:digest(tree) for t,tree in trees.items()}
            for t in methods:
                need(len(trees[t])==15872,t)
                work.append(dict(**base,q=0,method=t,action='seal',elapsed=build_ns[t],order=0))
            for j,q in enumerate(qs):
                ident=(*key(dict(**base,q=q)),)
                need(ident not in requests,'duplicate');requests.add(ident)
                ref=truth.reference(raw,q)
                shift=(ix*4+j)%len(methods)
                for pos,t in enumerate(methods[shift:]+methods[:shift]):
                    tree=trees[t]
                    start=clock()
                    z=run_base(t,rom,raw,q,m,tree) if t in BASE else d.read(t,alt,q,m,tree)
                    elapsed=clock()-start
                    work.append(dict(**base,q=q,method=t,action='read',elapsed=elapsed,order=pos))
                    info=dict(**base,q=q,index=j+1,method=t,tree=tree_ids[t])
                    try:r=check_event(z,ref)
                    except Exception:
                        jwrite(out/'disagreement.json',dict(**info,event=z));raise
                    r.update(info)
                    r.update(feasible=ref.feasibility,nearest=words(ref.closest))
                    evt=dump(dict(**info,event=z))
                    r.update(proof=digest(evt.encode()))
                    if (ident+(t,)) in idx:
                        verify_old(idx[ident+(t,)],r);pins+=1
                    records.append(r)
                    f.write((evt+'\n').encode())
            if ix%40==39:print(ix+1,len(records),flush=True)
    ncheck=ccheck(records) if panel=='dev' and not only else 0
    meta=dict(methods=list(methods),panel=panel,pinned_Astra=pins,pinned_Cobalt_aggregate=ncheck,
              requests=len(requests),rows=len(records),rom=digest(rom),seed=seed.hex() if seed else None)
    save(out/'ledger.csv',records)
    save(out/'host.csv',work)
    jwrite(out/'host.json',dict(python=sys.version,wall=clock()-t0,setup=setup,extra=alt_setup))
    jwrite(out/'meta.json',meta)
    print(dump(meta))
    for t in methods:
        rt=[r for r in records if r['method']==t]
        print(t,Counter((r['panel'],r['result'])for r in rt),sum(r['credits']for r in rt),sum(r['opens']for r in rt))
    return records
if __name__=='__main__':
    os.umask(0o077)
    out,task,*methods=sys.argv[1:]
    if task=='old':
        run(Path(out),'dev',tuple(methods) or BASE)
    elif task=='blind':
        lock=json.loads(Path('seed.json').read_bytes())
        run(Path(out),task,tuple(methods),bytes.fromhex(lock['hex']))
    else:
        run(Path(out),'dev',tuple(methods) or BASE,only=lambda p,n:p==task or n.startswith(task))
