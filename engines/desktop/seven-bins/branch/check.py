"""Post-study delivery-only gate. Exact joins and interval rechecks.
The 16,882 development examples precede E. Density controls and analytic
counterexamples are separate. No held-out interpretation.
"""
import sys,os,json,math,lzma,hashlib
from pathlib import Path
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"engineering"),str(R/"post"),str(R/"scripts")]
import quick,centered,fast_center,check_center as cc,density,trial,judge
from truth import need,js,sha,dump,ref,pin
from judge2 import dot
from fractions import Fraction
S=1<<192
def experiments():
    # Four and three token exact counterexamples. Ones are minimum BF16 units.
    for tick in [1,-1,0]:
        rows=[[-144,j,[16256,1 if j!=1 else 0]+[0]*62, 2 if j==1 else 1] for j in range(3)]
        yield "even",tick,rows
    for k in [99,100,120,144]:
        rows=[[-44,0,[1024,0]+[0]*62,1],[-144,0,[1024,0]+[0]*62,1],[-44,1,[1024,1]+[0]*62,1]]
        rows[0][0]=rows[2][0]=k-144
        yield "adjacent",1<<(149-k),rows
    for j in range(7):
        for tick in (0,1,1<<149,-(1<<149)):
            for word in [511,512,514,16256,16256+32768]:
                yield "gate",tick,[[-144,j,[word]*64,1]]
def predicate(bank,t):
    # Independent rational reconstruction at the original ordering.
    h=max(bank,key=lambda row:row[0])
    k=max(range(1,65),key=lambda k:abs(h[k]))
    x=[row[k] for row in bank]
    c=(1+Fraction(abs(t),1<<150))**15
    return any(sum(max(v,0) for v in row)>c*(sum(max(-v,0) for v in row)+512*h[0]) for row in (x,[-v for v in x]))
def verify(bank,t,q):
    w,v,guard,lo,hi=q
    need(v=="YES" and 0<lo<=hi and len(w)==64,"delivery")
    d,*n=zip(*(bank if t>=0 else bank[::-1]))
    x=0
    for r in range(46,-1,-1):x=S//math.factorial(r)+x*abs(t)//(1<<149)
    L=[S]
    for _ in range(6):L.append(L[-1]*x//S)
    D=dot(d,L)
    A=[dot(u,L) for u in n]
    Q=[ref.nearest_index(u,D) for u in A]
    need(tuple(map(ref.raw,Q))==w,"proxy words")
    z=tuple(map(ref.units,w))
    ok=True
    for val,code,row,xi in zip(A,Q,n,z):
        for side in [-1,1]:
            mid=xi+ref.signed_index(code+side)
            if t and abs(mid*D-2*val)*(1<<39)<D:
                ok &= code%2==0 and all(2*a==mid*b for a,b in zip(row,d))
    need(ok==guard,"nearest guard pairing")
    r=[u-v*D for u,v in zip(A,z)]
    center=dot(A,A)-100*dot(r,r)
    E=sum(d)<<151 if t else 0
    radius=sum((2*abs(u)+E)*E+100*(2*abs(y)+2*E)*2*E for u,y in zip(A,r))
    need((lo,hi)==(center-radius,center+radius),"radius")
    oracle=ref.solve(bank,t,w)
    diff=sum(i!=j for i,j in zip(oracle["words"],w))
    need(oracle["delivered_pass"] and oracle["feasible"] and not (diff and guard),"true vector")
    f=ref.residual_margin(n,d,z)
    sign,bits,inside=judge.inspect_margin(f,t,lo,hi,32,{})
    need(sign=="POS" and inside,"margin containment")
    return diff,oracle["words"],bits
def run(src,p,legacy,dest):
    dest.mkdir(mode=0o700)
    groups=defaultdict(Counter)
    logs=hashlib.sha256()
    changed=[]
    neg=[]
    rom=quick.provision()
    need(rom==(H/"quick.bin").read_bytes(),"quick image")
    image=fast_center.s.provision()
    def assess(tag,k,t,rows,base=None):
        bank=ref.make_bank(rows)
        need(k==trial.key(t,rows) and bank==fast_center.build(rows),"key and bank")
        selected=predicate(bank,t)
        need(quick.select(bank,t)==selected,"eligibility")
        counts=groups[tag]
        counts["total"]+=1
        if selected:
            route,q=quick.decide(bank,t,image,rom)
            need(route=="quick","branch")
            diff,words,bits=verify(bank,t,q)
            counts["quick"]+=1
            counts["contained"]+=1
            counts["changed_vectors"]+=int(bool(diff))
            counts["changed_words"]+=diff
            counts["guard_true"]+=int(q[2])
            if base:counts[base+"_YES"]+=1
            if diff:
                changed.append(dict(tag=tag,key=k,tick=t,proposed=trial.words(q[0]),nearest=trial.words(words),guard=q[2],bits=bits))
            if not neg and t:
                for name,j in [("word",0),("vote",1),("guard",2),("low",3),("high",4)]:
                    x=list(q)
                    x[j]=((q[0][0]^1,)+q[0][1:]) if not j else "NO" if j==1 else not q[j] if j==2 else q[j]+1
                    try:verify(bank,t,x)
                    except ValueError:neg.append(name)
                    else:raise ValueError("missed "+name)
            logs.update(js([tag,k,q])+b"\n")
        else:
            counts["ordinary"]+=1
            if tag=="gate":
                r,v=quick.decide(bank,t,image,rom)
                need(r=="centered" and v==centered.decide(bank,t,image),"fallback identity")
            logs.update(js([tag,k,None])+b"\n")
    old=json.loads((R/"post/comparison.json").read_bytes())
    for name,key,t,stream,base,*_ in cc.sources(src,p,legacy):
        assess("recorded",key,t,stream,"NO" if name=="after_D" else base)
    need(groups["recorded"]["total"]==old["records"],"old coverage")
    for tag,key,t,rows,_ in density.dense(p):assess("density",key,t,rows)
    for group,t,rows in experiments():assess(group,trial.key(t,rows),t,rows)
    need(groups["even"]["changed_words"]==2 and groups["adjacent"]["changed_words"]==4,"expected nonnearest")
    dump(dest/"report.json",dict(groups=groups,changed=changed,rejected=neg,trace=logs.hexdigest(),source=sha((H/"quick.py").read_bytes())))
    print(json.dumps(groups,sort_keys=True))
if __name__=="__main__":
    os.umask(0o077)
    run(*(Path(x).resolve() for x in sys.argv[1:]))
