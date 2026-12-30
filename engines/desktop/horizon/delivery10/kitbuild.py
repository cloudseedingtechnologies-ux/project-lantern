"""Build portable reader kit with pinned sample records and the original reader sources."""
from pathlib import Path
import sys,json,lzma,hashlib,shutil
D=Path(__file__).resolve().parent
R=D.parent
target=Path(sys.argv[1]);target.mkdir(mode=0o700)
def put(p,s):
    if type(s)is not bytes:s=(json.dumps(s,sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb')as f:f.write(s)
    if p.read_bytes()!=s:raise ValueError('save')
def copy(k,out=None):
    p=target/(out or k);p.parent.mkdir(exist_ok=True,parents=True);put(p,(R/k).read_bytes())
for d,names in [('after13','anchor harbor tide tidesign slope crest'),('meridian12','affine arc fast reader12 sign12'),
 ('horizon13','beam ripple shore wave64'),('horizon_fix','compact hybrid moment reach repair scatter spectrum tensor'),
 ('delivery9','negative_zero'),('demand6','charge_gate'),('dense_accuracy/deliver','facet facet_horner facet_read wide'),
 ('orbit_prior/deliver','taylor'),('orbit9','kernel powers reader switch'),('dense_design/deliver','live paired'),
 ('stripe_study/deliver','stripe stripe_core')]:
    for k in names.split():copy(d+'/'+k+'.py')
for p in sorted((R/'orbit_split/deliver').rglob('*')):
    if p.is_file():copy(p.relative_to(R))
for n in ['smoke','probe']:copy('delivery10/'+n+'.py',n+'.py')
copy('delivery10/KIT.md','README.md')
sam=target/'samples';sam.mkdir()
targets={'valley04':(5,3),'valley10':(-2,-2),'valley13':(-2,1),'valley16':(-2,1),'valley19':(-2,-9),
         'fog00':(4,3),'sky00':(-4,1),'sky05':(-1,1)}
refs=[]
for k in ('sky','valley','fog'):
    r=R/'work'/('f'+k)
    w=lzma.decompress((r/'wires.xz').read_bytes())
    for i,row in enumerate(map(json.loads,(r/'streams.jsonl').read_text().splitlines())):
        name=row['id']
        if name not in targets:continue
        wire=w[20480*i:20480*(i+1)]
        if hashlib.sha256(wire).hexdigest()!=row['raw']:raise ValueError('input')
        put(sam/(name+'.bin'),wire)
        a,b=targets.pop(name)
        choices=[('Harbor','Shore')]
        if name=='valley04':choices+=[('Tide','Shore'),('Tide','Ripple'),('Harbor','Ripple')]
        for method,bank in choices:
            sub=('ha'if method=='Harbor'else'td')+k
            src=R/'work'/sub
            line=json.loads((src/'streams.jsonl').read_text().splitlines()[i])
            if line['raw']!=row['raw']:raise ValueError('source')
            pin=name+'-'+method+'-'+bank+'.json'
            put(sam/pin,line[bank]['binding'])
            def rec(path):
                with lzma.open(path,'rt')as f:
                    return next(x for x in map(json.loads,f)if x['id']==name and x['q']==[a,b])
            prior=rec(r/'ledger.jsonl.xz');call=rec(src/'calls.jsonl.xz')[bank]
            refs.append([name,method,bank,row['planner']['horizon'],a,b,call['y'],prior['nearest'],
                         bool(call['cert']),call['w']or None,call['v'],pin])
if targets:raise ValueError(targets)
put(sam/'cases.json',refs)
