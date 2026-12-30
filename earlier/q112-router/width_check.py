"""Differential arithmetic checks for the small wide.inc candidate using arbitrary-precision integers."""
import sys,random,hashlib,subprocess,tempfile,json
from pathlib import Path
R=Path(__file__).resolve().parent
S=1<<112
lim=1<<143
def samples():
    for d in (0,1,S-1,S,S+1,32767*S,(1<<127)-1,1<<127,(1<<127)+1,32804*S, (1<<128)-1,1<<128,
              (1<<128)+1,65538*S,131072*S,524288*S,lim-S,lim-1,lim,lim+1):
        for n in (0,1,S//2,S-1,S,S+1):
            for a in (0,1,S-1,S,S+1):yield d,n,a
    r=random.Random(20261227)
    for i in range(12000):
        k=r.choice([113,126,127,128,129,130,132,140,143])
        d=r.randrange(S,1<<k)
        n=r.choice([1,S-1,S,r.randrange(S+1)])
        yield d,n,r.randrange(S+1)
def run():
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'width'
        subprocess.run(['g++','-std=c++23','-O3','-Wall','-Wextra','-Werror',str(R/'changes/exercise.cpp'),'-o',str(exe)],check=True)
        items=list(samples())
        text=''.join(' '.join(str((a>>shift)%2**64) for a,shift in [(d,128),(d,64),(d,0),(n,64),(n,0),(e,64),(e,0)])+'\n' for d,n,e in items)
        out=subprocess.check_output([str(exe)],input=text.encode()).decode()
        cnt=cnt2=0
        for i,((d,n,e),row) in enumerate(zip(items,out.splitlines(),strict=True)):
            ok,h,l,ex,add,h2,m2,l2=map(int,row.split())
            if bool(ok)!=(S<=d<lim and n<=S) or bool(add)!=(d+e<lim and e<=S):raise ValueError(i)
            if ok:
                q,r=divmod(n*S,d)
                if (q,r==0)!=((h<<64)+l,bool(ex)):raise ValueError(i)
                cnt+=1
            if add:
                if d+e!=(h2<<128)+(m2<<64)+l2:raise ValueError(i)
                cnt2+=1
        return dict(seed=20261227,rows=len(items),div_valid=cnt,div_declined=len(items)-cnt,add_valid=cnt2,add_declined=len(items)-cnt2,mismatches=0,stdin_sha256=hashlib.sha256(text.encode()).hexdigest(),stdout_sha256=hashlib.sha256(out.encode()).hexdigest())
if __name__=='__main__':print(json.dumps(run(),indent=2))
