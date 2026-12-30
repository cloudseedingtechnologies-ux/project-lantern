from runpy import run_path
from math import log2
from pathlib import Path
from time import process_time
g=run_path(str(Path(__file__).resolve().parents[1]/'generator.py'))
def test(w,names,orders):
 for order in orders:
    a=g['_runs'](*order)
    if sum(a)>w-1: continue
    p=g['_centered'](w,a,sum(a)%2==0)
    delta=sum(log2(i)-9 for i in a)+(sum(a)%2==0)
    peaks=[]
    for name in names:
        f=g['_profile'](w,name)
        peaks.append(max(abs(u)*(2 if name in ['tangent','slant'] else 1)+abs(v)*(2 if name=='tangent' else 1) for u,v in zip(f,p)))
    print(order,len(a),sum(a),round(delta,3),max(map(abs,p)),peaks)
test(256,[9],[(16,10,7),(17,11,7),(17,10,8),(16,10,8,1),(17,10,7,1),(16,11,7,1),(16,10,6,3),(16,10,7,2),(15,11,7,2)])
test(256,[24,16,4],[(17,11,6),(17,10,7),(16,10,6,2),(16,10,7,1),(17,10,6,1),(16,11,6,1)])
test(204,['slant'],[(15,9,6,2),(15,9,5,3),(14,9,6,3),(15,8,6,3),(14,9,7,2),(14,10,6,2),(14,10,6,4),(15,9,6,4),(14,9,7,4),(14,9,6,5),(14,9,6,3,2)])
test(512,['twin'],[(24,15,9),(24,14,10),(24,15,8,1),(23,14,9,2),(24,15,10,1),(24,15,9,2)])
test(400,['tangent'],[(22,14,8),(21,14,8,1),(21,13,9,3),(22,13,8,3),(21,14,8,3),(21,13,10,2),(20,14,10,2),(20,14,9,5),(21,13,9,5),(21,13,9,3,2)])
print(process_time())
