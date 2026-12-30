"""Recheck the rejected order-40 example. Standard Python, no file access."""
from json import dumps

def multiply(a,b):
    out=[0]*(len(a)+len(b)-1)
    for j,u in enumerate(a):
        for k,v in enumerate(b):
            out[j+k]+=u*v
    return out

def require(x):
    if not x:
        raise ValueError("Order-40 negative changed")

factors={j:[1]*j for j in (2,3,5,7,11,13,17,19)}
factors.update({1:[-1,1],4:[1,0,1],6:[1,-1,1],8:[1,0,0,0,1],
                9:[1,0,0,1,0,0,1],10:[1,-1,1,-1,1],
                15:[1,-1,0,1,-1,1,0,-1,1]})

def expansion(powers):
    p=[1]
    for j,count in powers.items():
        for _ in range(count):
            p=multiply(p,factors[j])
    return p

R=expansion({1:40,2:12,3:9,4:5,5:5,6:2,7:4,8:2,9:2,10:1,11:2,13:1,17:1,19:1})
Q=expansion({5:2,11:1,13:1,15:1})
prefix=[1,3,6,11,18,26,36,48,61,76,93,110,128,146,162,176,188,196,201,203]
require(Q==prefix+prefix[-2::-1])
p=multiply(R,Q)
moments=[sum(x*(i-128)**j for i,x in enumerate(p))for j in range(41)]
pos=sum(max(0,x)for x in p)
neg=sum(max(0,-x)for x in p)
squares=sum(x*x for x in p)
require(len(p)==257 and not any(moments[:40]) and moments[40]!=0)
require(pos==neg==2200 and squares==130236)
print(dumps(dict(status='REJECTED_ROW_BUDGET',degree=len(p)-1,
                 first_distinct_moment=40,moment40=moments[40],
                 occupied_difference_keys=sum(x!=0 for x in p),l1=pos+neg,
                 coefficient_sum_of_squares=squares,
                 positive_mass=pos,negative_mass=neg,excess_rows_per_stream=pos-2048,
                 optimality_established=False),indent=2,sort_keys=True))

