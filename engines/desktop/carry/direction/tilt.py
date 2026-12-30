"""Perturb equal lanes by opposite signed finite differences, after pilot."""
from collections import Counter
from pathlib import Path
import sys,runpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sideways
P=( (10,6,2,1,1,0,1), (10,5,4,2,1), (9,5,6,3,2,1,1), (7,7,5,3,3,1,2,1) )
def profile(k):
    v=[1]
    for pitch,c in enumerate(k,1):
        for i in range(c):
            v=[x-y for x,y in zip([0]*pitch+v,v+[0]*pitch)]
    return {i-len(v)//2:y for i,y in enumerate(v)if y}
def generate():
    for name,side,rows in sideways.pair.generate():
        if name[-1]!='1':continue
        for case,k in enumerate(P):
            b=(3,5,9,15)[case]
            flat=sideways.redirect(rows,b,5)
            h=Counter(profile(k));target=[]
            for x,y,*v in flat:
                if not any(v)and y==0:
                    t=min(128,max(-128,h[x]))
                    h[x]-=t;v=[t,-t,0,0]
                target.append((x,y,*v))
            if any(h.values()):raise ValueError((case,[(x,h[x])for x in h if h[x]]))
            yield side+'_'+str(sum(k)), 'tilt',tuple(target),(1,b)
def minus():
    ctrl=runpy.run_path(str(Path(__file__).resolve().parents[1]/'direction_math/check.py'))
    for k in ('below','above'):
        yield 'delta_'+k,'extreme',tuple(ctrl['rows'](k)),(1,15)
