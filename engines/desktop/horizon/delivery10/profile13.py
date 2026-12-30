"""Development profiling. Segregate setup and query time, since address reuse varies."""
from pathlib import Path
import sys,cProfile,pstats
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from clocks13 import x,load,warm,turbo
import fast
def profile(src,out,qsrc,rsrc):
    group=load(src,out,qsrc,rsrc);warm()
    for kind in ('Shore','Horner','Query'):
        c=cProfile.Profile()
        for k,raw,route,qs,e,v in group:
            if kind=='Query':
                plan=turbo.Shore.make(raw,len(qs))
                c.enable()
                for q in qs:turbo.Shore.ask(plan,*q)
                c.disable()
            elif kind==route:
                c.runcall(turbo.Shore.make,raw,len(qs))
        print(kind)
        pstats.Stats(c).strip_dirs().sort_stats('tottime').print_stats(15)
if __name__=='__main__':profile(*map(Path,sys.argv[1:]))
