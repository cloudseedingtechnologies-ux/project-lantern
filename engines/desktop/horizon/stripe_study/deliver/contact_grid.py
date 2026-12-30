"""Every signed normal midpoint in the integer anchor format. Kernel coverage only."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stripe
from stripe_inputs import need,dump
c=stripe.c

def run():
    counts=Counter();peak=0;h=hashlib.sha256()
    for e in range(10):
        for n in range(257,512,2):
            lower=(117+e)*128+(n-257)//2
            for sign in (-1,1):
                anchor=sign*n<<e
                m=c.shore.Meter(200)
                need(c.anchor(m.op,anchor)==(anchor,sign*n,e),'anchor')
                counts['anchors']+=1
                for f in (105,348,816):
                    for state in (-1,0,1):
                        lower_to_upper=(lower&1)if state==0 else int(state*sign>0)
                        expected=lower+lower_to_upper+(32768 if sign<0 else 0)
                        profile=(False,{0:(sign*n,e,{1:(state,())})})
                        for d in ((0,)if f==816 else (-1,0,1)):
                            center=(anchor<<(115+f))+d
                            m=c.shore.Meter(stripe.HEADROOM)
                            t,risk,fix=stripe.correction(m.op,profile,0,1,f,(center,0,0,0),(0,0,0,0),1)
                            need(risk==0 and len(fix)==1 and t==(expected,0,0,0),'word')
                            peak=max(peak,m.credits)
                            counts['F'+str(f)]+=1
                            h.update(dump([anchor,f,d,state,expected,m.credits])+b'\n')
    return dict(counts=counts,per_lane_peak=peak,trace=h.hexdigest())
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
