from opt import solve
from math import sqrt
import json
def fit(L,H):
    score,(z,p)=solve(L/32768,H/32768,1/32)
    C=sqrt(1/32+score**2/(1/.0955**2+32))
    if C<.379697 or H==L+1:
        return [[L,H,z,p,C]]
    m=(L+H)//2
    return fit(L,m)+fit(m,H)
rows=fit(28672,53248)
print(len(rows),max(rows,key=lambda q:q[-1]),flush=True)
json.dump([q[:-1] for q in rows],open('joint55_slabs.json','x'),separators=(',',':'))
