"""Generate both views without consulting the archived votes. Input generator pinned by verify.sh."""
from pathlib import Path
import sys,random,json,hashlib,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import *
def groups():
    for label in ('initial','plain','two_cell'):
        for f,name in enumerate(fx.FAMILIES):
            rows=fx.rows(f) if label=='initial' else cp.data(f)
            for n in (fx.STOPS if label=='initial' else (128,512)):
                yield (label,name,n),[(a,b,v,256 if label=='two_cell' and i<2 else 1) for i,(a,b,v) in enumerate(rows[:n])],list(fx.queries(f if label=='initial' else f+9,n))
    for j in range(4):
        fx.SEEDS=(0,0,23301+j)
        rows=[(a,b,v,1) for a,b,v in fx.rows(2)]
        for name in ('original','permuted'):
            if name=='permuted':random.Random(23401+j).shuffle(rows)
            yield (name,23301+j,512),rows,list(fx.queries(230+j,512))
def oldbank(rows):
    Z=[0]*84;M=[[0]*183 for _ in range(35)]
    for a,b,v,mult in rows:
        vec=pack([1,*v])*mult
        for i,p in enumerate(le.indices(6)):Z[i]+=le.mon(a,p)*vec
        cols=j.nonzeros(b)[1]
        for i,p in enumerate(le.indices(4)):
            f=le.mon(a,p)*vec
            for k,x in cols:M[i][k]+=x*f
    return Z,M
def legacy(B,u,r,T):
    Z,M=B
    c=le.kernel(u,6,T)[0];d=le.kernel(u,4,T)[0]
    v=dot(c,Z)*j.UNIT
    t=tuple(dot(d,col)*1024 for col in zip(*M))
    def get(g):
        D,*N=unpack(v+dot(t,j.axes(r,g)))
        return [cast(x,16*D) for x in N]
    return get
def setup(v):
    global fx,cp,le,j
    sys.path.insert(0,str(v.resolve()))
    import fixtures as fx,challenge as cp,lantern as le,lift as j
def go(v,path):
    setup(v)
    path.mkdir(exist_ok=False)
    with (path/'answers.jsonl').open('x') as file,(path/'ladder.jsonl').open('x') as ab:
        for key,rows,queries in groups():
            B=oldbank(rows)
            seen=collections.Counter()
            for draw,T,g,u,r in queries:
                if g==0:
                    st=Summary(u)
                    for row in rows:st.append(*row)
                    st.seal()
                    X=st.project(r);get=legacy(B,u,r,T)
                old=get(g)
                sched=[]
                for d in (1,2,3,4):
                    vals=[st.test(X,d,g,k,old) for k in ((0,) if d==1 and g==16 else (0,2,8,32,128,512))]
                    sched.append(max(vals,key=lambda v:v['slack']))
                win=next((x for x in sched if x['accept']),sched[-1])
                seen[win['degree'] if win['accept'] else 0]+=1
                z=dict(key=[*key,draw,T,g],old=encode(old),route='tilt',**win)
                file.write(json.dumps(z,separators=(',',':'))+'\n')
                ab.write(json.dumps([z['key'],[len(b) for b in st.bank],[[q['accept'],q['old_pass'],q['coeff_id'][2],q['new']] for q in sched]],separators=(',',':'))+'\n')
            file.flush();print(key,seen,flush=True)
if __name__=='__main__':go(*map(Path,sys.argv[1:]))
