"""Select recipes for the panel from the offline public synthesis trials."""
from pathlib import Path
from runpy import run_path
from math import isqrt
from pprint import pformat
here=Path(__file__).parent
def fetch(name):return run_path(str(here/(name+'.py')))
r=fetch('relative_trials')
Q,fit,pad,prod,measure=[r[x] for x in ('Q','fit','pad','prod','measure')]
recipes={}
def atom(key,cap,target,exp):
    steps,p,_=fit(cap,target,exp)
    assert all(abs(x)<=t for x,t in zip(p,cap)),key
    recipes[key]=steps
    return p
def junction():
    W=762
    p=pad(W,prod((29,18,11,1)))
    q=pad(W,prod((29,19,12,1)))
    c=r['counts'](W,2,524)
    D=measure(c)
    B=((1000*D-isqrt(10597*D*D)//2)//99)>>126
    cap=tuple(128*m-max(abs(x),abs(y)) for x,y,m in zip(p,q,c))
    f=atom('tie',cap,D>>127,377)
    g=atom('root',tuple(128*m-abs(x) for m,x in zip(c,p)),B,367)
    print('peak',max(abs(y)+abs(x)-128*t for x,y,t in zip(f,q[::-1],c)))
def ballast():
    W=704
    a=pad(W,prod((23,12,2)))
    c=tuple(1+(abs(2*i-W+1)<370)+(abs(2*i-W+1)<240) for i in range(W))
    D=measure(c)+measure(tuple(map(abs,a)))//2
    for u in (105,175):
        atom('count'+str(u),tuple(128*m for m in c),(D*u//99)>>126,362)
def sieve():
    W=256
    layers=fetch('fan')['fan']((15,8,5),tuple(range(-12,13,4)),W)
    cap=tuple(128-max(map(abs,line)) for line in zip(*layers))
    cap=tuple(map(min,cap,reversed(cap)))
    D=measure((1,)*W)
    for k in (1,4):
        atom('sieve'+str(k),cap,(D*10*k//9)>>126,241)
def orbit():
    # Capture the validated pitch-three fit from the trial scope.
    x=fetch('hex_fit')
    src=(here/'hex_fit.py').read_text().split('def run():')[1].split('    for h in (')[0]
    exec('def configure():'+src+'    return scope,D\n',x)
    scope,D=x['configure']()
    x['adjust'].__globals__['proposals']=x['proposals']
    p=pad(255,prod((16,11,6,3,1)))
    cap=tuple(128*m-abs(a) for m,a in zip(x['capacity'](),p))
    steps,f,r=scope['fit'](cap,(D*10//9)>>126,200)
    assert all(abs(x)<=t for x,t in zip(f,cap))
    recipes['orbit']=steps
def zenith():
    z=fetch('zenith')
    h=(41,27,16,3)
    d,c,D=z['count_data'](h,205)
    w=490
    a,f,r=z['choose'](w,{k:128*m for k,m in c.items()},D,250,303)
    b,g,r=z['choose'](w,{k:128*m-max(abs(f.get(k,0)),abs(d[k])) for k,m in c.items()},D,175,303)
    recipes['zenith250']=a
    recipes['zenith175']=b
    extra=pad(1382,prod((33,19,3)))
    for shift in (0,150,-150,255,-255,300,-300):
        p=(0,)*shift+extra[:1382-shift] if shift>=0 else extra[-shift:]+(0,)*(-shift)
        q=z['lift'](p)
        for sign in (-1,1):
            margin=128
            for key,m in c.items():
                for k in (key,z['reflect'](key)):
                    y=sign*q[k]
                    u,v=f.get(key,0),g.get(key,0)
                    margin=min(margin,128*m-max(abs(v+y),abs(u+v+y)))
            print('margin',shift,sign,margin)
if __name__=='__main__':
    junction()
    ballast()
    sieve()
    orbit()
    zenith()
    out=here/'frozen_steps.py'
    with out.open('w') as f:
        print('_STEPS = {',file=f)
        for key,seq in recipes.items():
            print('   ',repr(key)+' : (',file=f)
            for i in range(0,len(seq),3):
                print('       ',', '.join(str((s*a,b,c,u,v,h)) for s,a,b,c,u,v,h in seq[i:i+3])+',',file=f)
            print('    ),',file=f)
        print('}',file=f)
