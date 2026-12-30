from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('zenith.py'))).items() if not k.startswith('__')})
def run(h,W,level):
    d=lift(prod(h))
    keys=sorted((k for k in d if label(k)>0),key=lambda k:(label(k),k))
    c={k:max(1,(abs(d[k])+127)//128) for k in keys}
    init=sum(c.values())
    if init>=1024:return
    for _ in range(1024-init):
        best=min(keys[:300],key=lambda k:128*c[k]-abs(d[k]) + level*(label(k)/480)**1.4)
        c[best]+=1
    D=sum(m*C[label(k)] for k,m in c.items())
    cap={k:128*m-abs(d[k]) for k,m in c.items()}
    exp=round((820-log2(value(runs(*h)))+115)/2)+5
    print(h,W,level,'budget',1024-init)
    a,f,r=choose(W,cap,D,175,exp)
    if abs(r)>Q>>(exp-4):return False
    cap={k:128*m-abs(f.get(k,0)) for k,m in c.items()}
    b,g,r=choose(W,cap,D,250,exp)
    return abs(r)<=Q>>(exp-4)
if __name__=='__main__':
    for h in ((38,23,17,7,2),(33,24,17,9,1,1),(41,26,17,3),(41,27,16,3)):
        if run(h,490,150):
            print("SUCCESS",h)
            break
