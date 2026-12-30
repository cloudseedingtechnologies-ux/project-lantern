from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('fan.py'))).items() if not k.startswith('__')})
def test(h,spec):
    W=256
    roots=tuple(range(-3*h,3*h+1,h))
    layers=fan(spec,roots,W)
    cap=tuple(128-max(map(abs,line)) for line in zip(*layers))
    cap=tuple(map(min,cap,reversed(cap)))
    D=measure((1,)*W)
    print('spec',h,spec,'cap min',min(cap))
    for d in (9,11):
        f,p,r=fit(cap,(D*10//d)>>126,239)
        print('full cap',max(128-m+abs(x) for m,x in zip(cap,p)))
if __name__=='__main__':
    for spec in ((15,9,4),(15,8,5),(17,9,1)):
        test(4,spec)
    test(3,(14,9,3))
