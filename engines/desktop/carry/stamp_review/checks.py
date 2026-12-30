"""Public synthetic controls for the retrospective motif repair."""
import sys,json
from collections import Counter
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from controls import ROOT,pub,m,x,r,a,c,s,need,K,stencil,labels,example
from stack import Stack

def identity(items,P):
    # Independent convolution for the small, synthetic cases checked here.
    terms={}
    for steps,H in items:
        for (dx,dy),z in stencil(steps).items():
            for (u,v),coef in H.items():
                p=terms.setdefault((u+dx,v+dy),[0]*4)
                for j,w in enumerate(coef):p[j]+=w*z
    need({p:tuple(w)for p,w in terms.items()if any(w)}==P,'synthetic identity')

def check_case(overlap=False,odd=False,h=1):
    rows,known=example(overlap,odd,h)
    P=a.coalesce(rows)
    labels0=x.roots(P)
    shape=m.motif(labels0)
    K0,Z,d=shape
    need(labels(K0)==labels0 and dict(Z)==stencil(K0),'normal directions')
    need(Z[0]==((0,0),1) and Z[-1][1]==(-1)**len(K0),'unit endpoints')
    need(Z[-1][0]==tuple(map(sum,zip(*K0))),'upper anchor')
    need(r.allowed(known),'explicit alternative')
    identity(known,P)
    if overlap:
        residues=Counter(i%9 for (i,j),n in Z)
        need(residues[0]==residues[1]==len(Z)//2 and d<9,'stencil residue classes')
        need(all(i%9==0 for i,j in P),'observed residues')
    tree,info=s.build('Subspace',rows)
    need(tree[0]==3,'exploratory mode')
    trial=Stack(rows)
    original=bytes(trial.buf[:14*trial.total])
    records=[]
    for rev in (False,True):
        trial.start(shape,rev)
        ok=trial.scan()
        got,stats=m.pursue(P,shape,rev)
        need(stats==trial.stats and ok==bool(got)==(not overlap),'frozen scan')
        if ok:
            need(r.allowed(got),'valid repair')
            identity(got,P)
            need(all(trial.history(i)[0]==h for i in range(trial.k)),'scale')
            leftover={trial.key(i):trial.value(i)for i in range(trial.n)}
            need(trial.n==len(K0)+2 and all(x>=54 for x,y in leftover),'tiny residue')
            # The short residual takes the whole path. Exercise the packed
            # compact pass without modifying the descriptor or count areas.
            trial.mem.n=trial.n
            buf,f=trial.mem.visit(s.b,'whole')
            residual,kind,tries,fail=s.select(leftover,3)
            need(kind=='whole' and buf==r.compound(residual) and f==fail,'packed residual')
        records.append(dict(stats))
        trial.restore()
        need(bytes(trial.buf[:14*trial.total])==original,'reversible grouped image')
    result,status=m.repair(P,labels0)
    need(bool(result)==(not overlap),'repair selection')
    if result:identity(result,P)
    return dict(active=len(P),roots=len(K0),dilation_cap=d,stencil=len(Z),steps=K0,
                known_quote=r.cost_bound(known),known_bytes=r.total_size(known),base=tree[0],
                repair_quote=r.cost_bound(result)if result else None,search=records,chosen=status)

def guard_tests():
    # Arithmetic-level stress controls, independent of root selection.
    shape=m.motif(labels(K+((9,4),)))
    Z=shape[1]
    small=[(key,z)for key,z in Z if abs(z)==1][:35]
    rows=pub.p.pad([(*key,128*z,0,0,0)for key,z in small for _ in range(57)],False)
    P=a.coalesce(rows)
    t=Stack(rows)
    t.start(shape,False)
    before=bytes(t.buf)
    need(not t.scan() and bytes(t.buf)==before,'transaction guard')
    items,st=m.pursue(P,shape)
    need(not items and st==t.stats and t.vol[0]==255360,'abort')
    final=(sum(abs(n)for _,n in Z)-35)*57*128
    need(final==269952,'would exceed volume')
    shape=m.motif(labels(K))
    Z=shape[1]
    anchors=Z[:1]+Z[-20:]
    rows=[(*key,z,0,0,0) for key,z in anchors]
    rows.extend((70+i//257,i%257-128,1,0,0,0)for i in range(2048-len(rows)))
    t=Stack(rows)
    before=bytes(t.buf)
    t.start(shape,False)
    t.stats=Counter()
    need(t.n==2048 and t.peel() and t.k==1 and t.n==2046,'full table')
    t.restore()
    need(bytes(t.buf)==before,'full table recovery')
    return dict(start=255360,rejected_volume=final,initial_support=2048,
                sequential_temporary=2048-1+19,final_support=2046)

def run():
    cases={'six':check_case(),'seven':check_case(odd=True),'scaled':check_case(h=2),
           'overlap':check_case(overlap=True),'odd_overlap':check_case(overlap=True,odd=True)}
    paths=('stamps/motifs.py','weave/basis.py','weave/sealer.py','weave_review/arena.py',
           'stride/divide.py','stride/receiver.py','stride_proof/inplace.py',
           'rays/extension.py','rays_review/public.py','weave_review/public.py','stride_review/checks.py')
    return dict(cases=cases,guards=guard_tests(),inputs={p:sha256((ROOT/p).read_bytes()).hexdigest()for p in paths})
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
