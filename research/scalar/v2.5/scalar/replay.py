"""Run with python3 -IBS replay.py PATH_TO_V24 PATH_TO_SWARM NEW_OUTPUT_DIR"""
import csv,json,sys,os,math,time,hashlib,itertools
from collections import defaultdict,Counter
from pathlib import Path
B=Path(__file__).resolve().parent
P,G,O=map(lambda s:Path(s).resolve(),sys.argv[1:])
G=G/'v25_selective_translation'
sys.path.insert(0,str(B));sys.path.insert(1,str(P));sys.path.insert(2,str(G))
import seal25,radii
from seal25 import require
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,a):p.open('x').write(json.dumps(a,sort_keys=True,indent=2)+'\n')
def checkpins():
    for k,h in load(B/'pins.json').items():
        root,f=k.split('/',1)
        require(h==digest((dict(S=B,G=G,P=P)[root]/f).read_bytes()),f)
    s=load(B/'draw.json')
    require(s['pins']==digest((B/'pins.json').read_bytes()),'draw lock')
    return s['seed']
SEED=checkpins()
import compare as parent
import run_v25_frozen_comparison as cobalt
import independent23, abel, engine
import reader25 as r
import kernel25 as kernel
if Path(cobalt.__file__).resolve().parent!=G:raise ImportError('wrong inputs')
for z in range(1,2049):
    require(kernel.tail(z)==-(-(5*z**19<<38)//(304*r.W*128**19)),'tail')
modes=('selective-shift','coarse','support','weighted','centered')
def groups():
    yield 'hist',parent.inputs(load(P/'draw24.json')['seed'])
    def sweep():
        for q in (-16,16):
            u,v=(65,-63) if q>0 else (-63,65)
            for k in range(-128,128):
                yield ('v24_translation',str(k),'translation_pair',7,[(k,u,0,0,0),(k+1,v,0,0,0)]+[(0,0,0,0,0)]*2046,(q,))
    yield 'sweep',sweep()
    yield 'cobalt',(('v25_unseen',*x) for x in cobalt.v25_streams(cobalt.UNSEEN_SEED))
    yield 'fresh',radii.challenge(SEED)
def audit(z,ref):
    require(z['credits']==sum(engine.PRICE[k]*v for k,v in z['units'].items())<=24576,'tariff')
    require(len(z['visits'])<=9 and len(z['trace'])<=2,'limit')
    require(z['reason']!='budget','budget')
    upper=None
    for t in z['trace']:
        box=t['box'];scale=t['scale'] if 'scale'in t else 1<<t['bits']
        require(ref.contains(*box[0],*zip(*box[1:]),scale),'containment')
        independent23.gate_check(box,t['words'],t['ok'])
        if t['ok']:
            v,upper=ref.check(t['words'])
            require(v=='YES' and z['words']==t['words'],'accuracy')
    require((upper is not None)==bool(z['words']),'gate')
    return upper
def controls(raw,m,t,mode):
    exp=seal25.prepare(raw,m)(mode)
    n=0
    for slot in range(31):
        for j in (0,1,177,511):
            w=bytearray(t);w[512*slot+j]^=4
            try:seal25.bind(bytes(w),exp)
            except ValueError:n+=1
            else:raise ValueError('corruption')
    require(n==124,'test')
    return n
def checknested(a,b):
    A=a['trace'][0];B=b['trace'][0]
    x=A['scale'] if 'scale'in A else 1<<192;y=B['scale']
    require(all(l*y<=u*x<=v*x<=h*y for (l,h),(u,v)in zip(A['box'],B['box'])),'box nesting')
def summaries(recs):
    d={}
    for meth in modes:
        rs=[x for x in recs if x['method']==meth]
        d[meth]=dict(n=len(rs),root=sum(a['stage']=='root'for a in rs),accepted=sum(a['yes']for a in rs),credits=sum(a['credits'] for a in rs),div=sum(a['div'] for a in rs),
        peak=max(a['credits'] for a in rs),divmax=max(a['div']for a in rs),maxerr=max((a['upper'] or 0) for a in rs),
        changed=sum(a['changed']for a in rs),lost=sum(a['lost']for a in rs),added=sum(a['added']for a in rs),gained_root=sum(a['gain']for a in rs),lost_root=sum(a['loss']for a in rs))
    return d
def main():
    O.mkdir()
    rom=engine.meter.table()
    orig=load(G/'v25_results_receipt.json')
    ledger={(a['name'],int(a['q'])):a for a in csv.DictReader((G/'v25_unseen_ledger.csv').open()) if a['method']=='selective-shift'}
    records=[];muts=0;seals=Counter();times=[];stats={};clock=time.perf_counter_ns
    for suite,items in groups():
        for i,(panel,name,fam,m,rows,qs) in enumerate(items):
            raw=engine.wire(rows);start=clock();base,_=engine.build(raw,m);base_ns=clock()-start
            expected=seal25.prepare(raw,m)
            trees={}
            for mode in ('A13',*modes):
                start=clock()
                if mode=='A13':t=abel.seal(base,13)
                elif mode=='selective-shift':t=cobalt.seal_v25(base,mode)[0]
                else:t=r.seal(base,mode)
                used=clock()-start
                start=clock();seal25.bind(t,expected(mode));seals[mode]+=1
                times.append([suite,i,mode,base_ns,used,clock()-start])
                if i==0:muts+=controls(raw,m,t,mode)
                trees[mode]=t
            for q in qs:
                ref=parent.referee.reference(rows,q)
                declared=suite=='cobalt' and fam=='impossible_subnormal' and cobalt.check_subnormal_impossibility(rows,q)=='PROVABLY_IMPOSSIBLE'
                results={}
                for mode in modes:
                    tr=trees[mode]
                    z=cobalt.read_v25(tr,rom,q)if mode=='selective-shift' else r._read(tr,rom,q)
                    results[mode]=z
                    if mode in ('coarse','support','weighted'):checknested(results[modes[modes.index(mode)-1]],z)
                    upper=audit(z,ref)
                    b=results[modes[0]];yes=bool(z['words']);yesb=bool(b['words'])
                    rec=dict(suite=suite,panel=panel,name=name,family=fam,m=m,q=q,raw=digest(raw),method=mode,tree=digest(tr),stage=z['reason'],yes=int(yes),
                             words=' '.join('%04x'%x for x in z['words']),div=z['units']['FloorDiv'],credits=z['credits'],visits=len(z['visits']),upper=upper,
                             impossible=int(declared),changed=int(yes and yesb and z['words']!=b['words']),lost=int(yesb and not yes),added=int(not yesb and yes),
                             gain=int(b['reason']!='root' and z['reason']=='root'),loss=int(b['reason']=='root' and z['reason']!='root'))
                    if suite=='cobalt'and mode=='selective-shift':
                        src=ledger.pop((name,q))
                        for k in ('raw','method','tree','stage','words','div','credits','yes','visits'):
                            require(str(rec[k])==src[k],k)
                    records.append(rec)
        stats[suite]=summaries([a for a in records if a['suite']==suite])
        if suite!='fresh':
            key=dict(hist='v24_historical_6panels',sweep='v24_translation_512',cobalt='v25_unseen_challenge')[suite]
            f=orig[key]['summary']['selective-shift'];d=stats[suite]['selective-shift']
            require((f['credits_total'],f['divs_total'],f['root_certified'])==(d['credits'],d['div'],d['root']),'parity')
        print(suite,[(s['root'],s['accepted'],s['credits'],s['div'])for s in stats[suite].values()],flush=True)
    require(not ledger and len(records)==3472*5,'panel')
    stats['all']=summaries(records)
    for f in ('edges','skew','central','needle'):stats[f]=summaries([a for a in records if a['suite']=='fresh'and a['family']==f])
    with (O/'paired.csv').open('x',newline='')as fp:
        w=csv.DictWriter(fp,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    with (O/'times.csv').open('x',newline='')as fp:
        w=csv.writer(fp);w.writerow(['suite','index','mode','base_ns','seal_extra_ns','audit_extra_ns']);w.writerows(times)
    save(O/'summary.json',dict(stats=stats,seal_checks=seals,mutations=muts,tail_checks=2048,seed=SEED,ledger_sha256=digest((O/'paired.csv').read_bytes())))
if __name__=='__main__':main()
