"""Post-D stress, schedule bounds, and retrospective comparison. Excludes any blind claim.
A new fixture is chosen because of its algebra. Failed constructions stay separate.
"""
from pathlib import Path
from collections import Counter,defaultdict
from math import factorial,gcd
from functools import lru_cache
import os,sys,json,runpy,hashlib,lzma,csv,gzip
HERE=Path(__file__).resolve().parent
R=HERE.parent
sys.path[:0]=[str(HERE),str(R/"scripts")]
import expanded as new,series,trial,series_test as st,final_trial,judge
from truth import sha,js,ref,pin,need,dump
from judge2 import dot
g=runpy.run_path(str(R/"challenge4/blind.py"))
PIVOT=65536
# Full grid for the exploratory comparison. Some combinations do not produce legal witnesses.
sweep=(65535,65537,65541,87383,131071,262143,2097157)
def construct(k,a):
    t=a<<(149-k)
    mul=g["mul"]
    L=[1<<149]*5
    H=mul([1,0,1],L)
    D=[99*h for h in H]
    p=g["at"](t,7,3)
    p0=mul([1,0,-1],L)
    p1=mul([0,2,0],L)
    lanes=[[100*h+10*x for h,x in zip(H,p0)],[10*y for y in p1],p]+[[0]*7 for _ in range(61)]
    F=ref.residual_margin(lanes,D,[1]+[0]*63)
    need(tuple(-99*x for x in mul(p,p))==F and any(F),"exact contact square")
    return g["emit"](t,D,lanes,g["Draw"](bytes(32),0))

def domain(t):
    den=1<<149
    a=abs(t)
    h=gcd(den,a)
    k=(den//h).bit_length()-1
    u=a//h
    if not a or a>1<<85 or 12*u>=1<<41:return None
    e=(12*u).bit_length()
    n=max(l for l in (40,48,64,80) if l*e<=1640)
    return u,k,e,n
@lru_cache(maxsize=128)
def basis(a,k,m):
    M=factorial(m)
    return [sum((M//factorial(i)*(j*a)**i)<<((m-i)*k) for i in range(m+1)) for j in range(13)]
def boundary(f,a,k,e,m):
    x=dot(f,basis(a,k,m))
    v=sum(map(abs,f))
    q=1<<(m.bit_length()-1)
    limit=v*(1<<(e*(m+1)))//q
    sign=(x<<k>limit)-(x<<k< -limit)
    need(not sign or abs(x<<k)*(m+1)*(((m+2)<<k)-12*a)>v*(12*a)**(m+1)*((m+2)<<k),"strict Taylor sign")
    return (a,k,max(-(1<<2250),min(1<<2250,x)),limit,sign)
def check(bank,t,rom):
    old=series.decide(bank,t,rom)
    val=new.decide(bank,t,rom)
    refval=ref.solve(bank,t)
    feasible=refval['feasible']
    opt=tuple(refval["words"])
    spec=domain(t)
    need((val[-1] is not None)==bool(spec),"branch")
    if spec:
        a,k,e,m=spec
        d,*n=zip(*(bank if t>=0 else bank[::-1]))
        L=st.shadows(t)
        need([final_trial.flat(q) for q in new.smallpowers(t,rom[651:])]==L,"rate")
        need(val[6]==ref.residual_margin(n,d,tuple(map(ref.units,val[0]))),"margin")
        need(val[-1]==boundary(val[6],*spec),"shadow")
        lo,hi=map(final_trial.flat,val[4:6])
        p=dot(val[6],L)
        h=sum(map(abs,val[6]))<<64
        need((lo,hi)==(p-h,p+h),"interval")
        actual,bits,inside=judge.inspect_margin(val[6],t,lo,hi,400,{})
        vote=val[-1][-1]
        need(inside and actual and (vote==0 or actual==("POS" if vote==1 else "NEG")),"certificate")
    else:
        m=0
        need(val==old,"untouched")
    for r in (old,val):
        need(not r[3] or r[0]==opt,"nearest claim")
        need(r[1]!="NO" or not feasible,"false exclusion")
        if r[1]=="YES":
            need(feasible and (r[0]==opt or ref.solve(bank,t,r[0])["delivered_pass"]),"false delivery")
    return dict(feasible=feasible,old=old[1],new=val[1],rule=val[8],near=val[3],n=m,bits=refval["bits"],
                old_hash=sha(js(old)),new_hash=sha(js(val)),nearest_sha256=sha(bytes.fromhex(trial.words(opt))))
def example(rom):
    records=[]
    failed=[]
    counts=Counter()
    for a in sweep:
        for k in range(132,137):
            try:t,rows=construct(k,a)
            except ValueError as e:
                need(str(e)=="insufficient physical mass","unexpected construction rejection")
                failed.append([a,k,str(e)])
                continue
            b=ref.make_bank(rows)
            need(b==trial.stream.build(rows),"bank")
            out=check(b,t,rom)
            need(not out["feasible"] and out["near"],"true NO")
            counts[out["old"]+"_"+out["new"]]+=1
            records.append(dict(a=a,k=k,T=t,key=trial.key(t,rows),tokens=sum(x[3] for x in rows),**out))
    return dict(selected=records,bad_constructions=failed,counts=counts)
def polynomial_checks():
    counter=Counter()
    for e in range(4,42):
        start=((1<<(e-1))+11)//12
        for a in set([start|1,((1<<e)-1)//12 - (1-(((1<<e)-1)//12%2))]):
            if (12*a).bit_length()!=e:continue
            for k in {149,64+(a-1).bit_length()}:
                u,b,j,m=domain(a<<(149-k))
                need((u,b,j)==(a,k,e) and m*e<=1640 and (m+1)*e+601<2250+k,"bounds")
                for s in (-1,0,1):
                    f=[0]*13
                    f[12]=s*((1<<600)-1)
                    need(new.certificate(f,a,k)==boundary(f,u,b,j,m),"control")
                    counter[m]+=1
    return counter

def retro(src,p,rom):
    # Input-only eligibility. The original outcome outside the changed domain is identical by dispatch.
    counts=defaultdict(Counter)
    out=[]
    def eligible(t):return bool(domain(t)) and series.route(t) is None
    def checkrow(tag,k,t,b):
        counts[tag]["total"]+=1
        if eligible(t):
            data=check(b,t,rom)
            out.append(dict(panel=tag,key=k,**data))
            counts[tag][data["old"]+"_"+data["new"]]+=1
        else:
            counts[tag]["identical_dispatch"]+=1
    trial.bind(src)
    import confirm
    for _,_,_,t,rows in confirm.cases():
        checkrow("legacy",trial.key(t,rows) if eligible(t) else None,t,trial.stream.build(rows) if eligible(t) else None)
    for name in ("archive","post","fresh","second","third","fourth"):
        f=p/name
        pin(f/"RAW")
        with (f/"inputs.jsonl").open("rb") as inp:
            for k,_,_,t,rows,o in map(json.loads,inp):
                checkrow(name,k,t,trial.stream.build(rows) if eligible(t) else None)
    for name in ("requests","pairs"):
        for r in map(json.loads,gzip.open(R/("stress/"+name+".jsonl.gz"))):
            checkrow(name,r["key"],r["T"],trial.stream.build(r["rows"]))
    return dict(panels=counts,affected=out)
def main():
    rom=(R/"scripts/series.bin").read_bytes()
    need(rom==new.provision()==series.provision(),"validated image")
    # Check that there is no shadow change to the proposal or decision order.
    a=(HERE/"expanded.py").read_text().split("def decide(",1)[1]
    b=(R/"scripts/series.py").read_text().split("def decide(",1)[1]
    need(a==b,"same reader body")
    body=dict(controls=polynomial_checks(),stress=example(rom),source=sha((HERE/"expanded.py").read_bytes()))
    if len(sys.argv)==1:
        print(json.dumps(body,sort_keys=True,indent=2))
    else:
        base=json.loads((HERE/"controls.json").read_bytes())
        need(js(body)==js(base),"exploratory controls")
        src,p,dst=map(lambda x:Path(x).resolve(),sys.argv[1:])
        test=retro(src,p,rom)
        dump(dst,test)
        print({k:dict(v) for k,v in test["panels"].items()},len(test["affected"]))
if __name__=="__main__":
    os.umask(0o077)
    main()
