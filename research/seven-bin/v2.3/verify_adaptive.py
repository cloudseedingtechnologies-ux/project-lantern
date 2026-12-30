"""Route verifier. CPython standard library only. Labels are read separately, in score.py."""
import sys,json,gzip,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,certify as cf
def levels(n):
    return sorted({k for k in (0,1,2,4,8,16,32,48,64,96,128,160,192,256,320,384,448,480,504,n-1,n) if k<=n})
def columns(st):
    cols=[[] for _ in st.Z]
    for i,(a,b) in enumerate(st.hist):
        for j,x in s.addr(a,b,st.slots).items():cols[j].append((i,x))
    return cols
def eval_one(ctx,mul,st,cols,Z,R,target,pivots,row):
    s.need(len(row)==len(pivots) and all(type(v)==int and abs(v)<2**62 for v in row),'coefficients')
    fx=[0]*len(R);enc=0
    for j,t in zip(pivots,row):
        enc+=t*st.Z[j]
        for i,v in cols[j]:fx[i]+=t*v
    mag=sum(abs(x)*m for x,m in zip(fx,mul))
    s.need(mag*16<1<<127,'unsafe decode')
    d,*h=s.moments(enc)
    s.need(d==s.le.dot(mul,fx),'mix mass')
    res=[x-(t<<35) for x,t in zip(R,fx)]
    a0=sum(x*m for x,m in zip(res,mul))
    a2=ctx[0]*sum(x*x*m for x,m in zip(res,mul))-a0*a0
    y,bar,base=target
    B=[b+(99*s.S*ctx[0]*v<<35) for b,v in zip(y,h)]
    ok,spec,trace,upper=cf.assess(ctx,(B,bar,base),Z,a0,a2)
    s.need(trace<=spec<=ok,'charge order')
    return [ok,spec,trace,base-upper,a2]
def run(v22,witness,dest,arms):
    dest.mkdir(mode=0o700,exist_ok=False);s.load(v22)
    fp=gzip.open(witness,'rt')
    out=(dest/'adaptive.jsonl').open('x')
    zhash=hashlib.sha256();nlines=0
    for st,entries in s.blocks():
        ctx,mul,cases=cf.context(st,entries)
        cols=columns(st);n=len(mul)
        report=[{} for c in cases]
        for arm in arms:
            end=len(cols) if arm=='mixed' else s.BASE
            for i,(key,Z,R,target) in enumerate(cases):
                case,a,piv,tries=json.loads(next(fp))
                s.need(list(key)==case and a==arm and len(set(piv))==len(piv)<=n and
                       all(type(x)==int and 0<=x<end for x in piv),'header')
                path=[];prev=0;last=False
                for ix,(k,L,weights) in enumerate(tries):
                    s.need(not last and k==levels(n)[ix] and prev<=L<=min(k,len(piv)),'step')
                    ok,spec,trace,slack,a2=eval_one(ctx,mul,st,cols,Z,R,target,piv[:L],weights)
                    path.append([L,sum(x>=s.BASE for x in piv[:L]),ok,spec,trace])
                    last=(ok or L<k or k==n);prev=L
                s.need(last and prev==len(piv),'termination')
                report[i][arm]=[path,str(slack),str(a2)]
        for i,(key,Z,R,target) in enumerate(cases):
            z=''.join(map(s.hexword,Z));zhash.update(bytes.fromhex(z));nlines+=1
            out.write(json.dumps([key,z,n,report[i]],separators=(',',':'))+'\n')
        print(cases[0][0][:3],flush=True)
    out.close();s.need(not fp.read(1) and nlines==1728,'coverage')
    fp.close()
    (dest/'adaptive.json').write_text(json.dumps(dict(bf16=zhash.hexdigest(),rows=nlines,
        witness_sha256=s.digest(witness),results_sha256=s.digest(dest/'adaptive.jsonl'),
        integer_scale=s.C,taylor30_error_units=s.E),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:4]),sys.argv[4:])
