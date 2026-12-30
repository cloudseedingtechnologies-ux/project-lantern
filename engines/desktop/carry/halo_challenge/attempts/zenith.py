from runpy import run_path
from pathlib import Path
from collections import defaultdict
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('relative.py'))).items() if not k.startswith('__')})
def lift(p):
    assert len(p)%2==0
    d=defaultdict(int)
    c=0
    for i,w in enumerate(p,-len(p)//2):
        c-=w
        if c or i!=len(p)//2-1:
            a,b=divmod(i+8,15)
            d[a,b-7]+=c
            d[a,b-8]-=c
    assert c==0
    return dict(d)
def reflect(k):
    x,y=k
    return -x,-1-y
def label(k):
    x,y=k
    return 2*(15*x+y)+1
def count_data(h,mid):
    p=prod(h)
    d=lift(p)
    assert all(d.get(reflect(k))==-w for k,w in d.items())
    keys=sorted((k for k in d if label(k)>0),key=lambda k:(label(k),k))
    c={k:max(1,(abs(d[k])+127)//128) for k in keys}
    print('initial',sum(c.values())*2,'sites',len(d),'peak',max(map(abs,d.values())))
    for k in keys[:mid]:c[k]=max(c[k],2)
    left=1024-sum(c.values())
    assert left>0 and left<=mid
    for k in keys[:left]:c[k]+=1
    D=sum(m*C[label(k)] for k,m in c.items())
    print('allocation',mid,left,'D',D/Q,'bits',820-log2(value(runs(*h))))
    return d,c,D
def create():
    src=Path(__file__).with_name('relative.py').read_text().split("if __name__")[0]
    src=src.replace('    return tuple(h for j in lengths for h in range(1,j+1))','    seq=tuple(h for j in lengths for h in range(1,j+1))\n    if lengths[0]<15:seq=seq[:lengths[0]-1]+(15,)+seq[lengths[0]:]\n    return seq')
    scope={}
    exec(src,scope)
    return scope
scope=create()
def choose(W,cap,D,k,exp,debug=False):
    target=(D*k//99)>>126
    keys=tuple(k for k in cap if 0<label(k)<W)
    limit=tuple(cap[k] for k in keys)
    p=(0,)*len(keys)
    steps=[]
    residual=target
    while abs(residual)>Q>>exp and len(steps)<60:
        sign=1 if residual>0 else -1
        options=[]
        for kind in (0,2,3,5,6,7,9):
            for j,(err,v,recipe) in enumerate(scope['nearest'](W,abs(residual),kind)):
                if j>36 or (options and j>9):break
                if options and err*80>abs(residual) and err*3>options[0][1]*5:break
                if err*10>abs(residual)*9:break
                coef=scope['centered'](W,recipe)
                liftc=lift(coef)
                trial=tuple(t+sign*liftc[key] for t,key in zip(p,keys))
                if any(abs(u)>m for u,m in zip(trial,limit)):continue
                load=max(1024*abs(u)//m for u,m in zip(trial,limit))
                options.append((load+j*8,err,v,trial,recipe))
            if options:break
        if not options:break
        score,err,mass,p,recipe=min(options)
        steps.append((sign,)+recipe)
        residual-=sign*mass
        if debug:print(len(steps),score,820-log2(abs(residual)),recipe)
    print('fit',k,'target',exp,'got',round(820-log2(abs(residual)),2),'peak',max(map(abs,p)),'CPU',process_time())
    return steps,dict(zip(keys,p)),residual
def test(h,mid,W):
    d,c,D=count_data(h,mid)
    cap={k:128*m for k,m in c.items()}
    exp=round((820-log2(value(runs(*h)))+115)/2)+6
    a,f,r=choose(W,cap,D,250,exp)
    if abs(r)>Q>>(exp-4):return False
    cap={k:128*m-max(abs(f.get(k,0)),abs(d[k])) for k,m in c.items()}
    b,g,r=choose(W,cap,D,175,exp)
    return abs(r)<=Q>>(exp-4)
if __name__=='__main__':
    for mid in (205,180,228,152):
        if test((41,27,16,3),mid,490):
            print("SUCCESS")
            break
