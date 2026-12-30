"""Explicit small-integer inequalities for online bound calculations."""
from math import factorial
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader210 import require
A=1<<149;U=1<<133;D=1<<160
for k,g,b,c in [(27,2366,224,60),(22,2448,280,34)]:
    f=factorial(k);J=f<<g;t=6<<c
    # The Taylor error is below 1/4096 in J units, floors below 4097/4096.
    require((2*t**(k+1)<<g)*4096<(k+1)*A**(k+1) and t*4097<A,'series')
    require((1<<b)>9 and 9*(4*U+(1<<126))*D<8<<296,'gates')
    cap=(J*A)//(A-t)+1
    H=cap>>b
    bounds=dict(weight=cap,product=cap*t,numerator=H*D*U,
     slack=(4*U+(1<<126))*D*H,low_correction=(1<<(296+b))+((4*U+(1<<126))*D<<b))
    require(all(x<1<<2559 for x in bounds.values()),'width')
    require(H>1<<2200 and (J>>b)>1<<2200 and g%2==0,'weight convention')
    require(2*(27-k)>=0 and f.bit_length()<=94,'factorial')
    require(7*b<=2560 and k*f.bit_length()<=5120,'packing')
    print(k,'upper bounds in magnitude bits', {s:x.bit_length()for s,x in bounds.items()})
require(2*(1<<2240) < factorial(57)<<(35*57),'wide series')
require(3*114*(1<<35)<1<<44 and 6*3**5*(1<<44)+5*3**4<1<<55,'weights')
require((4*U+(1<<126))*D*(1<<55)<1<<351,'guard')
require(401*(1<<592)<1<<601 and (1<<601)*(3<<160)**12 <1<<2541,'translation')
print('PASS')
