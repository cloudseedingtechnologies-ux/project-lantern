"""Engineering checks after the four observed HOLDs. No inference about future data."""
from pathlib import Path
import runpy,json,sys,random
BASE=Path(__file__).resolve().parent
T=runpy.run_path(str(BASE.parent/'carry/trial.py'))
sys.path.insert(0,str(BASE))
import prepare522 as s,visit522 as v,limbs
def main():
    need=s.need
    mask=(1<<522)-1
    rng=random.Random(0x522)
    pairs=0
    total=(0,0)
    acc=0
    for i in range(10000):
        x=rng.randrange(1<<536)
        total=limbs.square_add(total,x)
        acc+=x*x
        need(total==divmod(acc,1<<522),'square partial')
        pairs+=1
    print('exact split sums',pairs)
    for _,name,_,rows,_,targets in T['inputs']('quest'):
        pkt,info=s.build(rows,s.make())
        need(info['bits']==522 and pkt[506]==65,'target')
        for q in targets:
            z=v.read(pkt,s.make(),q)
            r=T['p'].s.oracle.reference(rows,q)
            T['p'].C['clean']('Split',r,z)
            print(name,*q,r.feasibility,z['outcome'],z['credits'],z['units']['wide'],z['words'],flush=True)
if __name__=='__main__':main()
