"""Constructive fit in power series around exp(1/512)."""
import sys,itertools,time
sys.path.insert(0,'higher')
from plan import *
from math import comb,log2
def diff(j=0,f=1,p=None):
 x=p if p is not None else ps[38][0]
 for _ in range(j):x=[b-a for a,b in zip(x+[0]*f,[0]*f+x)]
 return x
for j in range(8):
 p=diff(j)
 print(j,max(map(abs,p)),sum(map(abs,p)),comb(32,j),log2(abs(accum(p)))+126-log2(mass),log2(abs(accum(p)))+126-log2(mass)-137)
