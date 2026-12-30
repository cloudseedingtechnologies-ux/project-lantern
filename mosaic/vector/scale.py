"""Large exact 2D boundary family with algebraically known answers. No Gram matrix."""
from pathlib import Path
import sys, json,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from circle import planar
def run():
    result=[]
    for m in (4,32,256,2048,32768):
        P=[(((s*2*m,s*(2*j-m-1)),0),1) for s in (-1,1) for j in range(1,m+1)]
        random.Random(37).shuffle(P)
        for step in (0,-1):
            tau=2*m*m+step
            ok,mask,n=planar(((0,0),tau),P)
            if ok!=(step==0) or n>2*len(P):raise ValueError("decision or work")
            if ok and (n!=2*m or mask is not None):raise ValueError("tie or event issue")
            if not ok:
                x,y=(sum(P[j][0][0][k] for j in mask) for k in (0,1))
                if x*x+y*y<=tau*tau:raise ValueError("bad failure mask")
            result.append(dict(pages=len(P),tau=tau,cone_checks=n,pass_box=ok,
                               margin=tau**2-(2*m*m)**2))
    return result
if __name__=='__main__':print(json.dumps(run(),indent=2))
