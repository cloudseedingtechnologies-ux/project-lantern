from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import *
from population import generate,panel
from challenge import cases
def both():
    for g,f,name,t,r,k in generate():yield t,r,k
    for f,l,t,r in cases():yield t,r,hashlib.sha256(panel.canonical(t,r)).hexdigest()
def run(filename):
    front=Front()
    with open(filename,'x') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow('key guard sign peak steps products over'.split())
        for t,r,k in both():
            _,d,n=data(r,t)
            z,safe,s,b,over=check(d,n,t,front.trip(t))
            wr.writerow([k,int(safe),'?' if s is None else s,b.bits,b.steps,b.products,int(over)])
if __name__=='__main__':run(sys.argv[1])
