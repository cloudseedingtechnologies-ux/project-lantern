"""Read-only import of the three pinned sources. Run from a project with input/."""
from pathlib import Path
import sys, os, csv, json, lzma, hashlib, ast
from collections import Counter, defaultdict
from time import perf_counter_ns as clock
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
IN=HOME/'input'
AS=IN/'astra'
CO=IN/'cobalt'/'v2_3_crosspage'
OLD=IN/'old'
sys.path[:0]=[str(AS), str(CO), str(HOME/'referee'),str(HOME/'challenge'), str(HERE)]
import truth
import engine as a
import sparse2 as s
import meter, regulated, pilot, numeric, packed, group, score
from packed import need, digest, ROW, wire
import independent23 as ind
os.environ['ASTRA_V22_DIR']=str(OLD)
import run_v2_3_crosspage as c
def pin_originals():
    for d,n,root in [(OLD,85,'b9e595da63b84c6326aa2fab11fab801517e3d96d8398eb11477ab248710a54d'),(AS,92,'3ea945d0b3755d341f768a3f26d68b7039426b5b308bd9ce6b52814bc3354ac0'),(IN/'cobalt',42,'2f1ebef9eb909aadd02e17a22c62c00a01357a7aaf08890046d631f05bfeef0d')]:
        blob=(d/'SHA256SUMS').read_bytes()
        lines=blob.decode().splitlines()
        need(len(lines)==n and digest(blob)==root,'inputs')
        members={s[66:]:s[:64] for s in lines}
        for f in d.rglob('*'):
            if f.is_file() and f!=d/'SHA256SUMS':
                need(f.resolve().is_relative_to(d) and not f.is_symlink() and digest(f.read_bytes())==members[f.relative_to(d).as_posix()],str(f))
    om={s[66:]:s[:64] for s in (OLD/'SHA256SUMS').read_text().splitlines()}
    for fn in (AS/'old').rglob('*'):
        if fn.is_file() and fn.name!='SHA256SUMS':need(digest(fn.read_bytes())==om[fn.relative_to(AS/'old').as_posix()],'v22 subset')
    need(meter.Meter.op is regulated.arity,'tariff')
def data(panel='dev',seed=None):
    if panel=='dev':
        h,*_=s.hydrate()
        f=list(s.fresh.streams(json.loads((AS/'seed.json').read_text())['seed']))
        rows=h+[('fresh',*x)for x in f]+[('prospective',*x)for x in c.prospective_suite()]
        need(len(rows)==352,'rows')
        for p,n,fam,m,r,qs in rows:
            yield p,n,fam,m,wire(r),tuple(qs),4
    elif panel=='blind':
        import blind
        for n,fam,m,raw,qs in blind.generate(seed):
            yield panel,n,fam,m,raw,tuple(qs),blind.reuse(n)
    else:raise ValueError(panel)
def rows(path):
    with path.open('r',encoding='utf-8',newline='')as f:return list(csv.DictReader(f))
def save(path,data):
    with path.open('x',encoding='utf-8',newline='')as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def dump(a):return json.dumps(a,separators=(',',':'),ensure_ascii=True,allow_nan=False,sort_keys=True)
def jwrite(path,d):
    with path.open('x')as f:f.write(json.dumps(d,indent=2,allow_nan=False,sort_keys=True)+'\n')
def words(ws):return ' '.join('%04x'%t for t in ws) if ws else ''
def baseline_seal(raw,m,methods):
    out={};cost={}
    def build(ids,fun):
        if set(ids)&set(methods):
            start=clock();v=fun();ns=clock()-start
            for d in ids:out[d]=v;cost[d]=ns
    build(['G'],lambda:group.seal_group(raw,m)[0])
    build(['HStack'],lambda:c.seal_H_mmr(raw,m,False)[0])
    build(['GTight'],lambda:c.seal_G_tight(raw,m))
    build(['HTight','HScaled','HSafe'],lambda:c.seal_H_mmr(raw,m,True)[0])
    if any(t in methods for t in ('X','P','S23','S31')):
        start=clock();tree,k=a.build(raw,m);ns=clock()-start
        for t in ('X','P','S23','S31'):
            if t in methods:
                start=clock();out[t]=s.repack(tree,k) if t[0]=='S' and k<=int(t[1:]) else tree
                cost[t]=ns+clock()-start
    return out,cost
def run_base(t,rom,raw,q,m,tree):
    if t in ('G','HStack'):return pilot.read(rom,raw,q,'B',m,tree)
    if t in ('GTight','HTight'):return c.read_tight(rom,raw,q,m,tree)
    if t=='HScaled':return read_scaled(rom,raw,q,m,tree)
    if t=='HSafe':return read_safe(rom,raw,q,m,tree)
    if t in ('P','X'):return a.evaluate(rom,tree,m,q,t)
    if t in ('S23','S31'):return s.reader(rom,tree,m,q)
    raise ValueError(t)
# Separate function globals and a new AST for a scale-aware port, no change to Cobalt.
def scaled(positive=False):
    import types
    src=c._TIGHT_KERNEL_SRC
    need(src.count('return R, c\n')==1,'expected prep')
    src=src.replace('return R, c\n','W = 1\n    for k in g:\n        W = W * (128 - k)\n    return R * W, [scale(z,W) for z in c]\n')
    if positive:
        need(src.count('    return out\n\ndef direct')==1,'expected output')
        src=src.replace('    return out\n\ndef direct','    out[0] = (max(out[0][0],v[0]<<122),out[0][1])\n    return out\n\ndef direct')
    tree=ast.parse(src)
    for i,n in enumerate(tree.body):
        if isinstance(n,ast.FunctionDef):tree.body[i]=meter.Instrument().visit(n)
    code=compile(ast.fix_missing_locations(tree),'scaled.py','exec')
    class Scaled(meter.Meter):
        def __init__(self,cap,table):
            self.cap=cap;self.rom_bytes=table;self.cost=0;self.t={k:0 for k in meter.PRICE};self.denied=None
            self.fn=types.ModuleType('scale_copy')
            self.fn.charge=self.op
            exec(code,self.fn.__dict__)
    f=c.read_tight
    return types.FunctionType(f.__code__,dict(f.__globals__,TightMeter=Scaled),'read_scaled',f.__defaults__)
read_scaled=scaled()
read_safe=scaled(True)
BASE=('G','GTight','HStack','HTight','HScaled','HSafe','P','X','S23','S31')
def summary(event):
    vs,op=event['visits'],event['opens']
    nu=event['units']
    tr=event['trace']
    t=event.get('table_bytes',17*nu['rom'])
    return dict(status=event['status'],result=event.get('outcome',event['status']),reason=event['reason'],
        words=words(event['words']),visits=len(vs),opens=len(op),attempts=event['attempts'],gates=len(tr),
        credits=event['credits'],div=nu['FloorDiv'],rom=nu['rom'],rom_bytes=t,read_bytes=512*len(vs)+1280*len(op),
        wide=nu['wide'],denied=event.get('denied') or '')
def check_event(z,t):
    r=summary(z)
    need(0<=r['credits']==sum(z['units'][k]*v for k,v in meter.PRICE.items())<=24576,'credits')
    for seq,n,lo,hi in [(z['visits'],15,1,31),(z['opens'],2,0,15)]:
        need(len(seq)<=n and len(set(seq))==len(seq) and all(lo<=i<=hi for i in seq),'physical traffic')
    need(len(z['trace'])<=r['attempts']<=10 and 0<=r['attempts']-r['gates']<=1,'attempts')
    delivered=bool(z['words'])
    need(z['status']==('YES'if delivered else 'HOLD'),'status')
    upper='';hit=0;prev=0;missed=0
    for g in z['trace']:
        need(not hit and prev<g['cost']<=r['credits'],'order')
        prev=g['cost']
        scale=g.get('scale',1<<128)
        box=g['box']
        ind.gate_check(box,g['words'],g['ok'])
        dl,du=box[0];l,h=zip(*box[1:],strict=True)
        need(t.contains(dl,du,l,h,scale),'containment')
        if g['words']:
            v,u=t.check(g['words'])
            need(v in ('PASS','FAIL'),'unknown verdict')
            if g['ok']:
                hit+=1
                need(tuple(g['words'])==tuple(z['words']) and v=='PASS','delivery')
                upper=u
            elif v=='PASS':missed+=1
    need(hit==int(delivered),'proof')
    if t.feasibility=='IMPOSSIBLE':need(not delivered,'impossible')
    if r['result']=='IMPOSSIBLE':need(t.feasibility=='IMPOSSIBLE' and not delivered,'wrong negative')
    return dict(**r,upper=upper,accurate_failed_proposals=missed)
def inputs_check(item):
    p,n,f,m,raw,qs,reuse=item
    need(len(raw)==20480 and m in (6,7) and len(qs)==len(set(qs))==4 and 1<=reuse<=4,'input')
    need(all(type(q)is int and 1<=abs(q)<=16 for q in qs),'q')
    need(all(-128<=k<=128 for r in ROW.iter_unpack(raw) for k in r),'ticks')
    return dict(panel=p,name=n,family=f,m=m,raw=digest(raw),keys=len({r[0] for r in ROW.iter_unpack(raw)}),reuse=reuse)
def key(r):return r['panel'],r['name'],r['raw'],int(r['q'])
