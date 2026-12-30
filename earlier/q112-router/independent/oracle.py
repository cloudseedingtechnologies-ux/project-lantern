"""Exact rational brackets of mathematical y[0], no exponent library or router code."""
from fractions import Fraction as F
from pathlib import Path
import sys
gaps=[30,36,48]
n_good,n_wrong,n_hold=0,0,0
for line in Path(sys.argv[1]).read_text().splitlines():
    fields=dict(token.split('=',1) for token in line.split())
    if 'T' in fields:
        T=int(fields['T'])
        P=int(fields['P'])
        if fields['success']!='1': raise ValueError(line)
        continue
    h=int(fields['h'])
    if fields['z1..63']!='all_zero': raise ValueError(line)
    b=gaps[h]
    x=F(1,2**b)
    # 0<x<1 implies x-x²/2 <= 1-exp(-x) <= x. Monotone transform d/(T-d).
    dl=x-x*x/2
    lo,hi=dl/(T-dl),x/(T-x)
    z=F(float.fromhex(fields['z0hex']))
    tau=F(float(0.1))
    if (1-tau)*hi<=z<=(1+tau)*lo:
        status='within'
        n_good+=1
    elif z<(1-tau)*lo or z>(1+tau)*hi:
        status='wrong'
        n_wrong+=1
    else:
        status='unresolved'
        n_hold+=1
    print(T,P,h,b,fields['status'],fields['z0hex'],lo,hi,status)
if n_good+n_wrong+n_hold!=15: raise ValueError('unexpected number of rows')
print('within',n_good,'wrong',n_wrong,'unresolved',n_hold)
