"""Approximate feasibility diagnostics for two-row divisibility method."""
from math import log,log2,lgamma
def approx(a,k,d,p):
    n=(d+1)*p-1; m=p-1
    y=log2(a); b=(6*a).bit_length(); M=min(168,2*(820//b))
    am=(n+1)*y/2
    B=296 if d==6 else 598.7
    lam=-4450 if d==6 else B+1+(M+1)*(b-k)-lgamma(M+1)/log(2)-(M.bit_length()-1)
    area=B+2+(n+1)*y-k*(m+1)+p*lgamma(d+1)/log(2)
    u=lgamma(n+1)/log(2)+(n-m)*k+lam
    return round(max(area,u)-am,2),p,round(area,2),round(u,2),round(am,2)
for a in [1,3,5,7,11,13,21,31,63,85,113,127,149,157,169,171,191,255,341,343,415,511,617,681,683,771,1025,2047,4095,8191]:
    print(a,[(k,*min(approx(a,k,d,p) for p in range(1,18))) for d in (6,12) for k in (149,130,110)])
