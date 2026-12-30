from itertools import combinations_with_replacement
from math import factorial
from bisect import bisect_left
W=1<<320
DEG=35
L=210
A=factorial(L)
co=[(A//factorial(i)) <<(9*(L-i))for i in range(L+1)]
def exp(s):
 if not s:return W
 t=0
 for c in reversed(co):
  t=-s*t+c
 return (t*W)//(A << (9*L))-1
def digest(q):
 w=[exp(i*q)for i in range(DEG+1)]
 a=sorted((w[i]+w[j]+w[k]+w[l],(i,j,k,l))for i,j,k,l in combinations_with_replacement(range(DEG+1),4))
 near=min((a[i][0]-a[i-1][0],i)for i in range(1,len(a)))
 print(q,320-near[0].bit_length(),a[near[1]][1],a[near[1]-1][1])
for i in range(1,17):digest(i)
