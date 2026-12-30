"""Development profiling. Segregate setup and query time, since address reuse varies."""
from pathlib import Path
import sys,cProfile,pstats
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from clocks import x,load,warm
import fast
def profile(src,out):
    group=load(src,out);warm()
    for kind in ('Arc12','Horner','Query'):
        c=cProfile.Profile()
        for k,raw,route,qs,e,v in group:
            if kind=='Query':
                plan=x.make(raw,len(qs))
                c.enable()
                for q in qs:fast.ask(plan,*q)
                c.disable()
            elif kind==route:
                c.runcall(x.make,raw,len(qs))
        print(kind)
        pstats.Stats(c).strip_dirs().sort_stats('tottime').print_stats(12)
if __name__=='__main__':profile(*map(Path,sys.argv[1:]))
