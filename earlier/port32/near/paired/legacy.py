"""Execute Astra v2.4 and Cobalt H-Tight in an isolated interpreter.
Do not import the Desktop program into this interpreter. The next reader checks
every reported box and delivery independently from the source stream.
"""
from pathlib import Path
import ast,sys,struct,csv,json,lzma,os
from collections import Counter
HERE=Path(__file__).resolve().parent
UP=HERE.parent/'upstream'
sys.path[:0]=[str(UP),str(HERE)]
from export import read,need,digest
import compare as a,local
from math import comb
MAIN=('HTight','P','S31','Astra13','Local13')
TAGS=dict(HTight='H',Astra13='A13',P='P',S31='S31')
def verifier():
    # Only the pure verifier from the pinned file, avoiding its CLI at import.
    source=ast.parse((UP/'local_seal_audit.py').read_bytes())
    code=[p for p in source.body if isinstance(p,ast.FunctionDef) and p.name=='verify']
    need(len(code)==1,'root checker')
    d=dict(comb=comb,need=need)
    exec(compile(ast.Module(code,type_ignores=[]),'local_seal_audit.py','exec'),d)
    return d['verify']
def prepare(raw,m):
    t,k=a.build(raw,m)
    p=a.sparse2.repack(t,k)if k<=31 else t
    h,_=a.co.seal_H_mmr(raw,m,True)
    return dict(HTight=h,P=t,S31=p,Astra13=a.abel.seal(t,13),Local13=local.seal(t,13)),k
def one(t,raw,m):
    if t=='HTight':return a.co.seal_H_mmr(raw,m,True)[0]
    x,k=a.build(raw,m)
    if t=='S31'and k<=31:return a.sparse2.repack(x,k)
    if t=='Astra13':return a.abel.seal(x,13)
    if t=='Local13':return local.seal(x,13)
    need(t in ('S31','P'),'method')
    return x
def vote(t,p,rom,raw,q,m):
    return local.read(p,rom,q,True)if t=='Local13'else a.request(TAGS[t],raw,p,rom,q,m)
def key(panel,name,q,t):return panel,name,int(q),t
def expected():
    d={};side={}
    with (UP/'measured/ledger.csv').open()as f:
        for r in csv.DictReader(f):
            if r['method'] in TAGS.values():
                t={v:k for k,v in TAGS.items()}[r['method']]
                d[key(r['panel'],r['name'],r['q'],t)]=r
    with (UP/'local.csv').open()as f:
        for r in csv.DictReader(f):d[key(r['panel'],r['name'],r['q'],'Local13')]=r
    with (UP/'translation.csv').open()as f:
        for r in csv.DictReader(f):
            for t,tag in (('Astra13','A'),('Local13','local')):
                side[(r['raw'],int(r['q']),t)]=dict(raw=r['raw'],**{
                     ('visits'if k=='slots'else k):r[tag+'_'+k]for k in ('words','stage','slots','credits','div')})
    need(len(d)==8320 and len(side)==1024,'classical ledger')
    return d,side
def event(v):return (json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def run(src,out,count=None):
    out.mkdir(mode=0o700)
    verify=verifier();rom=a.meter.table();d,side=expected()
    total=Counter();which=set()
    with lzma.open(out/'events.jsonl.xz','xb',preset=2)as ev,lzma.open(out/'packets.xz','xb',preset=2)as packets:
        for ix,(panel,name,family,m,raw,qs,reuse)in enumerate(read(src)):
            if count is not None and ix>=count:break
            which.add(panel)
            trees,k=prepare(raw,m)
            rows=list(struct.iter_unpack('<5h',raw))
            need(a.independent23.check(rows,m,trees['P']),'tree')
            need(k>31 or a.sparse2.verify(trees['P'],trees['S31'],m,rows),'S31')
            need(a.checkroot.check(trees['Astra13'],rows,13),'A13')
            verify(trees['Local13'],rows)
            need(trees['Local13'][512:]==trees['P'][512:],'detail')
            hashes={k:digest(v)for k,v in trees.items()}
            for t in MAIN:
                need(len(trees[t])==15872,'bytes')
                packets.write(trees[t])
            h=digest(raw)
            for q in qs:
                total['queries']+=1
                for t in MAIN:
                    z=vote(t,trees[t],rom,raw,q,m)
                    # Preserve the actual producer records before independent grading.
                    f=key(panel,name,q,t)
                    prior=d.pop(f,None)if panel!='sweep'else side.pop((h,q,t),None)
                    if prior is not None:
                        info=dict(raw=h,tree=hashes[t],visits=len(z['visits']),stage=z['reason'],
                             words=' '.join('%04x'%x for x in z['words']),credits=z['credits'],
                             pages=len(z['opens']),div=z['units']['FloorDiv'],rom=z['units']['rom'],
                             yes=int(bool(z['words'])),gates=len(z['trace']),attempts=z['attempts'])
                        for k0,val in info.items():
                            if k0 in prior:need(str(val)==prior[k0],(f,k0,val,prior[k0]))
                        total['compared']+=1
                    ev.write(event(dict(panel=panel,name=name,raw=h,q=q,method=t,tree=hashes[t],event=z)))
                    total['events']+=1
            total['streams']+=1
            if ix%100==99:print(ix+1,total,flush=True)
    if count is None and 'primary'in which:need(not d and not side,'missing row')
    result=dict(status='SEALED',totals=total,panels=sorted(which),methods=MAIN,
                files={k.name:digest(k.read_bytes())for k in out.iterdir()})
    (out/'receipt.json').write_bytes(event(result))
    print(total)
if __name__=='__main__':run(*(Path(k)for k in sys.argv[1:3]),*map(int,sys.argv[3:]))
