"""Optional floating-point interpolation proposal, with no input reads. Each proposal is bounded by integer verification."""
from scipy.optimize import linprog
import numpy as np,json
w={}
for d in (1,2,3,4):
 for g in (0,1,2,4,8,16):
    x=np.arange(-16,17,dtype='float64')/16
    y=np.exp(g*x/16)
    F=np.vander(x,N=d+1,increasing=True)
    for k in (0,2,8,32,128,512):
        h=1+k*x*x
        a=linprog([0.]*(d+1)+[1.],A_ub=np.c_[np.r_[F,-F],-np.r_[h,h]],b_ub=np.r_[y,-y],bounds=(None,None),options=dict(primal_feasibility_tolerance=1e-9))
        if not a.success:
            coeff=np.polynomial.polynomial.polyfit(x,y,d,w=1/h)
        else:coeff=a.x[:-1]
        w[f'{d},{g},{k}']=[int(round(t*2**40/16**j)) for j,t in enumerate(coeff)]
print(json.dumps(w,sort_keys=True,indent=1))
