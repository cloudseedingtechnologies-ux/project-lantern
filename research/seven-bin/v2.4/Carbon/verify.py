"""Read only pinned inputs and saved witnesses. No proposal search, native build or Carbon code."""
import sys,csv,random,json,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from audit import verify_source,sha,format_ok
def reject_or_prove(inputs,rec):
    b,ed,r=inputs;d=len(b[0][2]);tag=rec['outcome']
    low=sum(w-h for w,h,v in b)-ed
    if tag=='invalid_denominator':
        require(low<=0,'denominator')
        return
    require(low>0,'positive mass')
    def moment(signs):
        require(len(signs)==len(b) and all(s in (-1,0,1) for s in signs),'corner signs')
        weights=[w+s*h for (w,h,v),s in zip(b,signs)]
        v=tuple(sum(y*t[j] for y,(_,_,t) in zip(weights,b)) for j in range(d))
        return v,sum(weights)
    if tag in ('center_ball','corner_ball'):
        signs=[0]*len(b) if tag=='center_ball' else rec['proof']
        m,_=moment(signs)
        require(100*r*r>sq(m),'single ball proof')
    else:
        require(tag=='dual','unknown outcome')
        mass=0;avg=[F(0)]*d;E=0
        for weight,idx,direction in rec['proof']:
            require(type(weight)==int and weight>0,'weight')
            if idx==-1:
                p=centroid(inputs)
            else:
                require(len(direction)==d and all(type(v)==int for v in direction) and sq(direction)<=1<<104,'radius')
                idx,sg=divmod(idx,2 if ed else 1)
                require(0<=idx<1<<len(b),'index')
                signs=[1 if idx>>j&1 else -1 for j in reversed(range(len(b)))]
                m,D=moment(signs);D+=ed*(1 if sg else -1)
                p=tuple((a+r*dir_i/(1<<52))/D for a,dir_i in zip(m,direction))
            for j,t in enumerate(p):avg[j]+=weight*t
            E+=weight*sq(p);mass+=weight
        require(99*mass*E>100*sq(avg),'strict infeasibility')
def independent(src,ev):
    verify_source(src);checks=collections.Counter()
    with (ev/'ablation.csv').open() as f:
        for i,(rec,row) in enumerate(zip(csv.DictReader(f),(src/'logs/trials_o0.ndjson').open('rb'),strict=True)):
            r=json.loads(row)
            require(i==int(rec['trial'])==r['trial'] and rec['row_sha256']==sha(row),'id')
            for k in ['m0','m1','m2','m3','m3b','m4','m5']:require(int(rec[k])==r[k],k)
            method,upper,cnt=cert2(prepare(case(r),vec(r['z0_hex'])))
            require(upper<=0 and int(rec['scaled_upper'])==upper and method==rec['new_z0_test'] and cnt==int(rec['triangles_charged']),'triangle')
            checks['trials']+=1
    for i,(rw,row,ans) in enumerate(zip((ev/'boundary.jsonl').open(),(src/'logs/batch512.txt').open('rb'),(src/'logs/batch512_o0.out').open('rb'),strict=True)):
        rec=json.loads(rw)
        require(i==rec['index'] and sha(row)==rec['query_sha256'] and sha(ans)==rec['answer_sha256'],'wire ID')
        inp=batch(row.decode());mode=int(row.split()[3]);tag=rec['outcome']
        require((tag=='kept')==(int(ans.split()[5])==1),'archived outcome')
        if tag in ('kept','certified_same_proposal','new_vector'):
            z=vec(rec['hex']);format_ok(z,mode)
            require((rec['hex']==ans.split()[-1].decode())==(tag!='new_vector'),'proposal binding')
            method,upper,cnt=cert2(prepare(inp,z))
            require(upper<=0 and method==rec['test'] and upper==rec['scaled_upper'],'certificate')
        else:reject_or_prove(inp,rec)
        checks[tag]+=1
    return checks
def controls():
    # Independently generated small cases with exact enumeration as the referee.
    rng=random.Random(20261228);stats=collections.Counter()
    for i in range(3000):
        d=rng.randrange(1,6);B=rng.randrange(1,7)
        a=[rng.randint(-24,24) for j in range(d)]
        b=[(F(1),F(rng.randrange(9),16),tuple(F(t+rng.randint(-4,4)) for t in a)) for k in range(B)]
        ed=F(rng.randrange(6),16);r=F(rng.randrange(24),8)
        z=tuple(F(x)+F(rng.randint(-4,4),4) for x in a)
        data=prepare((b,ed,r),z)
        t,u,_=cert2(data);exact_ok,_=exact(data)
        ok=u is not None and u<=0
        require(not ok or exact_ok,'false positive')
        stats['certified' if ok else ('conservative' if exact_ok else 'invalid_proposal')]+=1
    for x,y,want in [(10,9,True),(10,11,True),(-10,-9,True),(-10,-11,True),(10,F(11)+F(1,1<<48),False),(0,0,True),(0,F(1,1<<1074),False),(F(1,1<<1074),0,False)]:
        data=prepare(([(F(1),F(0),(F(x),))],F(0),F(0)),(F(y),))
        t,u,_=cert2(data)
        require((u is not None and u<=0)==want==exact(data)[0],'edge')
        stats['edge']+=1
    return stats
if __name__=='__main__':
    print(json.dumps(dict(recheck=independent(*map(Path,sys.argv[1:])),controls=controls()),sort_keys=True,indent=2))
