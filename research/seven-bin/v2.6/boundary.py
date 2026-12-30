"""Post-score directed search for a rational pair straddling the BF16 floor.
This diagnostic never contributes to the benchmark totals."""
from pathlib import Path
from math import gcd
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import panel,experiment
from anchors import Q,A,rn
from extension import Composed
from ref.judge import classify
from checks.reread import verify
def witness():
    arm=Composed(12)
    for d in range(25,140):
        for n in range(d+1,2*d):
            if gcd(d,n)!=1:continue
            approx=panel.base(n,d)+rn(20<<16,11)
            for t in range(approx-1,approx+2):
                triple,route,slots=arm.bracket(t)
                # The exact variable X cutoff solves (d X-n)/(d X+n)=10/(11*2^133).
                s=11<<133
                low,center,high=triple
                def compare(x):return (s-10)*d*x-(s+10)*n*Q
                if not compare(low)<0<=compare(high):continue
                vec=[0]*63+[0x3f80]
                rows=[(0,0,panel.sign(vec),n),(0,1,vec,d)]
                judge=classify(rows,t)
                if not judge.feasible:continue
                bank=experiment.Groups()
                for row in rows:bank.append(row)
                w,mm=experiment.gate(bank.get(),t,triple)
                ok=min(mm)>=0
                verify(rows,t,triple,w,ok)
                if ok or judge.nearest!=w:raise ArithmeticError('unexpected candidate')
                # Certify strict location by a fresh integer Taylor lower sum at 320 bits.
                a=b=1
                for j in range(96,0,-1):b*=A*j;a=b+a*t
                margin=(s-10)*d*a-(s+10)*n*b
                if margin<0:raise ArithmeticError('truth')
                return dict(n=n,d=d,T=t,triplet=list(triple),nearest=experiment.pack(w),
                  error_ppq=judge.evaluate(w)[1],low_slack=compare(low),mid_slack=compare(center),high_slack=compare(high),
                  true_lower_margin_times_Q_floor=Q*margin//b,verdict='accurate_decline',route=route,slots=slots)
    raise ArithmeticError('no instance')
if __name__=='__main__':print(json.dumps(witness(),indent=2,sort_keys=True))
