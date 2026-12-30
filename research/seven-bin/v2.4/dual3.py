"""Find positive AM-GM weights and a linear minorant of zero. All checks elsewhere."""
import numpy as np
from scipy.optimize import linprog
import json
grid=np.linspace(-1.,1.,513)
h=1+38309/50000*grid
f=np.exp(grid)
def solve(L,H):
    g=np.tile(h,2)
    t=np.repeat([L,H],len(h))
    w=np.tile(f,2)-g*t
    z=np.geomspace(.1,50,3500)
    A=np.vstack([np.c_[w*w,np.ones(len(g)),-w,-g*t],np.c_[-1/(4*z*z),-np.ones(len(z)),np.zeros((len(z),2))]])
    opt=linprog([0,0,0,1],A_ub=A,b_ub=np.r_[np.zeros(len(g)),-1/(2*z)],bounds=[(.1,50),(0,None),(None,None),(0,None)])
    return opt.fun, [round(2**26*opt.x[j]) for j in (0,2)]
def fit(l,h,p):
    a,b=solve(l/32768,h/32768)
    if a<.304472 or l+1==h:
        p.append([l,h,*b,a])
    else:
        fit(l,(l+h)//2,p);fit((l+h)//2,h,p)
p=[];fit(28672,53248,p)
print(len(p),max(q[-1] for q in p),[q for q in p if q[-1]>=.31][:2])
json.dump([q[:-1]for q in p],open('slabs3.json','x'),separators=(',',':'))
for m in [.76617,.76618,.766184,.766185]:
 for end in [-1,1]:
    v=np.exp(end)
    W=np.linspace(.0001,.9999,1001).reshape(-1,1)
    c=1+m*grid;d=1+m*end
    ans=np.sqrt(W*(1-W))*abs(v*c-d*f)/((W*v+(1-W)*f)*(W*d+(1-W)*c))
    i,j=np.unravel_index(np.argmax(ans),ans.shape)
    print(m,end,float(ans[i,j]),float(W[i,0]),float(grid[j]))
