"""A separate query-grid straddle sweep, selected by exact threshold location.
Uses no candidate answers. All rational pairs use signed last-coordinate values.
"""
from decimal import Decimal,localcontext
from math import gcd
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from population import A,panel
def cases():
    v=[0]*62+[0x3f80,0]
    S=11<<133
    with localcontext() as ctx:
        ctx.prec=78
        for q in range(25,401):
            for p in range(q+1,2*q):
                if gcd(p,q)!=1:continue
                z=(Decimal(p*(S+10))/(q*(S-10))).ln()*A
                t=round(z)
                if abs(t-z)>Decimal(1)/1800:continue
                for k in (-1,0,1):
                    yield 'grid_edge',f'{p}/{q}/{k}',t+k,[(0,0,panel.sign(v),p),(0,1,v,q)]
if __name__=='__main__':print(len(list(cases())))
