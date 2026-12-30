"""Run all independent checks into an absent result directory."""
from collections import Counter,defaultdict
from pathlib import Path
from contextlib import redirect_stdout
from hashlib import sha256
import json,csv,sys,io,subprocess
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
def digest(p):return sha256(p.read_bytes()).hexdigest()
def check(x,detail):
    if not x:raise ValueError(detail)
def save(p,obj):p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n',encoding='ascii')
freeze=root/'freeze.json'
draw=json.loads((root/'draw.json').read_bytes())
check(draw["method_digest"]==digest(freeze),"method changed")
for name,code in json.loads(freeze.read_bytes()).items():
    check(digest(root/name)==code,name)
from data import original,fresh,old,key,frozen
from vector import fast,exact
from exactref import gray
import exactref,heads,circle
out=Path(sys.argv[1])
out.mkdir(exist_ok=False)
with redirect_stdout(io.StringIO()):
    exactref.main(root/'original/check.py',out/'ref')
with redirect_stdout(io.StringIO()) as t:
    circle.main(str(root/'original/check.py'))
save(out/'planar.json',json.loads(t.getvalue()))
ref={a:list(csv.DictReader((out/'ref'/f'{a}.csv').open())) for a in ('single','multi','scalar')}
st=defaultdict(Counter)
dims=defaultdict(Counter)
source=defaultdict(dict)
columns='cohort id sha256 dimension pages old fast fast_stage fast_merges exact oracle scalar_min square_min peak_mask stars splits exact_merges leaves dense_margin'.split()
csvfile=(out/'decisions.csv').open('x',newline='')
writer=csv.writer(csvfile,lineterminator='\n')
writer.writerow(columns)
rescued=(out/'recovered.csv').open('x',newline='')
gains=csv.writer(rescued,lineterminator='\n')
gains.writerow(columns)
def judge(a,i,C,P,expected=None,physical=None):
    h=key(C,P)
    base=(frozen['scalar_support'](C,P) if a=='scalar' else old(C,P))
    quick,stage,merges=fast(C,P)
    final,mask,val,stats=exact(C,P)
    label=(a,i,h)
    if a in ref:
        r=ref[a][i]
        check((int(r['k']),r['sha256'],int(r['baseline']))==(i,h,base),label)
        truth,mint,mins=[int(r[s]) for s in ('safe','min_time','min_slack')]
    else:
        truth,mint,mins,_,_=gray(C,P)
    check(expected is None or truth==expected,label)
    check((not base or final) and (not quick or final) and truth==final,label)
    check((val is None and mint<0) or (mint>=0 and val==-mins),label)
    # Independently check the back-substitution mask and squared peak.
    x,t=C
    for j,((g,s),w) in enumerate(P):
        if (mask>>j)&1:
            t+=w*s
            x=tuple(u+w*v for u,v in zip(x,g))
    check(mask < (1<<len(P)) and (t==mint if mint<0 else t*t-sum(v*v for v in x)==mins),label)
    if len(x)==2:check(circle.planar(C,P)[0]==truth,label)
    if len(x)==1:check(frozen['scalar_support'](C,P)==truth,label)
    row=[a,i,h,len(x),len(P),int(base),int(quick),stage,merges,int(final),truth,mint,mins,mask,
         stats["stars"],stats["splits"],stats["merges"],stats["leaves"],physical]
    writer.writerow(row)
    if a=='multi' and not base and final:
        gains.writerow(row)
        # ceil(lambda*q)-1 < lambda*q, so this certifies true share overspend.
        cost=sum(frozen["minimum_grid"](C,g,w,2**20) for g,w in P)
        if cost-len(P)>=2**20:st[a]["recovered_even_vs_continuous_shares"]+=1
    for b in (st[a],dims[a+'_'+str(len(x))]):
        b['cases']+=1;b['old']+=base;b['exact']+=final;b['fast']+=quick
        b['new']+=final and not base;b['unsafe']+=not final
        b['old_lost']+=base and not final;b['false_pass']+=final and not truth
        b['fast_old_lost']+=base and not quick
        b['union_old_fast']+=base or quick
        b['safe_needing_exact_after_union']+=final and not (base or quick)
        b['safe_fast_missed']+=final and not quick
        b['fast_'+stage]+=1
        if final and not base:
            b['new_via_'+stage]+=1
            b['new_touch']+=mins==0
        b['split_cases']+=stats['splits']>0
        b['star_cases']+=stats['stars']>0
        b['fast_max_merges']=max(merges,b['fast_max_merges'])
        b['max_leaves']=max(b['max_leaves'],stats['leaves'])
        b['corners']+=2**len(P)
        b['unsafe_if_sign_ignored']+=mint<0<=mins
        b['safe_touch']+=final and mins==0
        if physical is not None:
            check(not final or physical>=0,label)
            b['dense_pass']+=physical>=0
            b['dense_exact_boundary']+=physical==0
            b['dense_boundary_pass']+=physical==0 and final
            b['dense_pass_held']+=physical>=0 and not final
    if a=='multi' and i in (2709,6308):source[str(i)]=dict(C=C,pages=P,details=dict(zip(columns,row)))
for a,i,C,P in original():judge(a,i,C,P)
for a in ref:check(st[a]['cases']==len(ref[a]),a)
for label,C,P,margin in heads.details():judge('heads',label,C,P,physical=margin)
for label,C,P,truth in fresh(draw['seed']):judge('fresh',label,C,P,expected=truth)
csvfile.close()
rescued.close()

def controls():
    # Tetrahedral residuals. At the hardest corner two pages add to a vector of norm 2.
    tet=[((v,0),1) for v in ((1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1))]
    tests=[("tetra",((0,0,0),2),tet,True),("axes_do_not_suffice",((0,0),1),[(((1,1),0),1)],False),
           ("scalar_sign",((0,0),1),[(((0,0),-2),1)],False),("origin",((0,0),0),[],True),
           ("nonzero_at_zero",((0,0),0),[(((0,1),0),1)],False)]
    ans={}
    for name,C,P,safe in tests:
        ok,m,v,f=exact(C,P)
        check(ok==safe==gray(C,P)[0],name)
        ans[name]=dict(fast=fast(C,P),exact=ok,mask=m,peak=v,counts=f)
    check(not ans['tetra']['fast'][0] and ans['tetra']['counts']['stars']==1,'tetra')
    for bad in [[(((1,0),1),-1)],[(((0,),0),1)],[(((0,0),0.0),1)]]:
        for method in (fast,exact):
            try:method(((0,0),1),bad)
            except ValueError:continue
            raise ValueError('invalid input was accepted')
    return ans
save(out/'controls.json',dict(controls=controls(),cases=source))
save(out/'dimensions.json',dims)
save(out/'summary.json',dict(results=st,frozen_draw=draw,ordered_decisions=digest(out/'decisions.csv'),
     ordered_recoveries=digest(out/'recovered.csv'),threshold="1/10 inclusive",release="Real V72 HOLD"))
print(json.dumps(st,indent=2))

