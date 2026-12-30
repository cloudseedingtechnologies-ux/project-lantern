"""Static exact count-conversion witness for 439, assuming binary64 nearest-even casts."""
from fractions import Fraction as F
from pathlib import Path
import sys,hashlib,json,math
src=next(Path(sys.argv[1]).glob('439*'))
def check(ok):
    if not ok:raise ArithmeticError()
check(hashlib.sha256(src.read_bytes()).hexdigest()=='93b947bd5efdd281578813864468480d46089df730bd18fedb465c640deb2ba6')
# Begin with (+1,-1), double the summary 52 times and append a final 0.
C=2
for i in range(52):C+=C
n=C+1;J=n*C
flo=float(J)
check(int(flo)<=J<int(math.nextafter(flo,math.inf)) and flo==2**106)
root=math.isqrt(int(flo));den=int(float(n))
check(root**2==flo and den==2**53)
lower=F(root,den);actual2=F(J,n*n)
check(lower==1 and actual2<lower**2)
print(json.dumps(dict(model='439 lower sigma, nearest-even count conversion',native=False,
    n=n,A=0,C=C,J=J,J_lo=int(flo),denominator_hi=den,bad_lower=str(lower),true_squared=str(actual2)),
    sort_keys=True,indent=2))
