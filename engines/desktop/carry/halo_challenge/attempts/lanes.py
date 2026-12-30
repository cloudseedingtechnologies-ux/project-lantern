from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('fan_trials.py'))).items() if not k.startswith('__')})
W=256
layers=fan((15,8,5),tuple(range(-12,13,4)),W)
cap=tuple(128-max(map(abs,line)) for line in zip(*layers))
cap=tuple(map(min,cap,reversed(cap)))
D=measure((1,)*W)
for k in range(1,7):
    print('k',k)
    f,p,r=fit(cap,(D*10*k//9)>>126,241)
    print('full cap',max(128-m+abs(x) for m,x in zip(cap,p)))
