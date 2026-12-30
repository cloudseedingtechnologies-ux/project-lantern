import numpy as np
from scipy.optimize import linprog
import json
grid=np.linspace(-1.,1.,257)
g=np.tile(1+38309/50000*grid,2)
f=np.tile(np.exp(grid),2)
eta=.0955
def solve(L,H,lamb):
    t=np.repeat([L,H],len(grid))
    w=f-g*t
    z=np.geomspace(.1,20,700)
    A=np.vstack([np.c_[w*w+lamb*f*f,np.ones(len(g)),-w,-g*t],np.c_[-1/(4*z*z),-np.ones(len(z)),np.zeros((len(z),2))]])
    opt=linprog([0,0,0,1],A_ub=A,b_ub=np.r_[np.zeros(len(g)),-1/(2*z)],bounds=[(.1,20),(0,None),(None,None),(0,None)])
    return np.sqrt(max(0,opt.fun**2-lamb)*(1/eta**2+1/lamb)),[round(2**26*opt.x[j]) for j in (0,2)]
if __name__=='__main__':
 for lamb in [.02,.03,.04,.05]:
  v=max((solve(i/512,i/512,lamb)[0],i/512) for i in range(460,812,8) if i/512>0.959 and i/512<1.57)
  print(lamb,v,flush=True)
