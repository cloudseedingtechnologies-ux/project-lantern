from runpy import run_path
from pathlib import Path
from time import process_time
from math import log2
g=run_path(str(Path(__file__).resolve().parents[1]/'generator.py'))
for w,name,trials in [(204,'slant',[(14,9,6,5,3,2,1),(14,9,6,5,3,3),(13,9,7,5,3,2,1),(13,9,7,5,3,3),(14,9,7,5,3,2)]),(400,'tangent',[(21,13,9,5,2),(20,13,9,5,3),(20,13,9,6,3,1),(21,13,9,6,3),(21,13,9,5,3,1),(20,14,9,5,3,1),(20,13,9,6,3,2,1),(21,13,9,6,3,2)])]:
 f=g['_profile'](w,name)
 for order in trials:
    a=g['_runs'](*order)
    if sum(a)>w-1:continue
    p=g['_centered'](w,a,sum(a)%2==0)
    delta=sum(log2(i)-9 for i in a)+(sum(a)%2==0)
    peak=max(abs(u)*2+abs(v) for u,v in zip(f,p))
    signed=max(abs(u*2+v) for u,v in zip(f,p))
    print(order,len(a),sum(a),round(delta,3),max(map(abs,p)),peak,signed)
print(process_time())
