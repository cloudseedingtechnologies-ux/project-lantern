"""Follow-up 2B. Fixed three-pivot certificate for a positive monomial vector.
Only the 7x7 matrix of signed residual inner products enters this certificate.
"""
import limbs as a
from desktop import check,lane,units

def polar(packed,d):
    m=a.unpack(packed)
    zz=m[7][7]
    u=[100*m[7][j]-50*d[j]*zz for j in range(7)]
    bands=[0]*13
    C=[[0]*7 for _ in range(7)]
    for j in range(7):
        for k in range(j+1):
            w=99*m[j][k]-u[j]*d[k]-u[k]*d[j]
            C[j][k]=C[k][j]=w
            bands[j+k]-=w<<(k!=j)
    return tuple(bands),zz,C

def simple(C):
    # Nonnegative for a nonnegative vector, or diagonally dominant with nonnegative diagonal.
    return (all(x>=0 for r in C for x in r) or
            all(r[i]>=sum(abs(y) for j,y in enumerate(r) if i!=j) for i,r in enumerate(C)))

def pivot(C):
    return next((i for i,r in enumerate(C) if r[i]>0),None)

def remove(C,p):
    q=[i for i in range(len(C)) if i!=p]
    m=[[0]*len(q) for _ in q]
    for h,i in enumerate(q):
        for l in range(h+1):
            j=q[l]
            m[l][h]=m[h][l]=lane(lane(C[p][p]*C[i][j])-lane(C[i][p]*C[p][j]))
    return q,m

def triple(C,p):
    # Last 4x4 Schur complement from original entries via a 3x3 adjugate.
    # Avoid multiplying any two second-stage remainders.
    inds=[i for i in range(7) if i not in p]
    sub=[[C[i][j] for j in p] for i in p]
    adj=[]
    for i in range(3):
        row=[]
        for j in range(3):
            u,v=(j+1)%3,(j+2)%3
            r,s=(i+1)%3,(i+2)%3
            row.append(lane(lane(sub[u][r]*sub[v][s])-lane(sub[u][s]*sub[v][r])))
        adj.append(row)
    det=lane(sum(lane(sub[0][i]*adj[i][0]) for i in range(3)))
    check(det>0)
    left=[[lane(sum(lane(C[i][k]*adj[j][a]) for j,k in enumerate(p))) for a in range(3)] for i in inds]
    tail=[[0]*4 for _ in inds]
    for u,i in enumerate(inds):
        for v in range(u+1):
            j=inds[v]
            comp=lane(sum(lane(x*C[k][j]) for x,k in zip(left[u],p)))
            tail[u][v]=tail[v][u]=lane(lane(det*C[i][j])-comp)
    return tail

def cone(C):
    if simple(C):
        return 0
    p=pivot(C)
    if p is None:
        return None
    I,R=remove(C,p)
    if simple(R):
        return 1
    s=pivot(R)
    if s is None:
        return None
    J,Q=remove(R,s)
    if simple(Q):
        return 2
    y=pivot(Q)
    if y is None:
        return None
    tail=triple(C,[p,I[s],I[J[y]]])
    return 3 if simple(tail) else None

def decide(bank,T,image):
    L=a.powers(T,image)
    b=bank if T>=0 else bank[::-1]
    d=[x[0] for x in b]
    r=(sum(d)-1).bit_length()
    den=a.contract(d,L)
    check(0<=r<=160 and den[0]>=1<<(2*a.K))
    packed=[[0]*(i+1) for i in range(4)]
    words=[]
    near=True
    for i in range(1,65):
        v=[x[i] for x in b]
        n=a.contract(v,L)
        code,guard=a.rounding(n,den,T,r)
        z=units(code)
        step=1 if n[0]>=lane(z*den[0]) else -1
        m=z+units(code+step)
        diff=0
        for j in range(7):
            diff|=(v[j]<<1)-m*d[j]
        near &= guard or (not diff and not (code&1))
        words.append(code if code>=0 else 32768-code)
        a.gram_update(packed,v+[z])
    f,zz,C=polar(packed,d)
    lo,hi=a.interval(f,L,T)
    z=(0,0)
    check(lo<=hi)
    sig="ZERO" if lo==hi==z else "POS" if lo>z else "NEG" if hi<z else "OPEN"
    pen=0
    if zz:
        zlog=((zz-1).bit_length()+1)>>1
        dlog=den[0].bit_length()-2*a.K
        pen=1<<(a.E+146+zlog+2*dlog)
        check(pen<1<<668)
    pos,neg=a.shifted_signs(f)
    if lo>=z:
        status,rule="YES","margin"
    elif not zz:
        status,rule="NO","tiny"
    elif near and hi<z:
        status,rule="NO","nearest"
    elif hi<(-1,(1<<(a.P>>1))-pen):
        status,rule="NO","distance"
    elif T and pos:
        status,rule="YES","positive-cone"
    elif T and near and any(f) and neg:
        status,rule="NO","negative-cone"
    elif T and near and any(f) and all(sum(row)==0 for row in C):
        status,rule="NO","tangent"
    elif T and near and any(f) and (j:=cone(C)) is not None:
        status,rule="NO","polar-"+str(j)
    else:
        status,rule="HOLD","open"
    return tuple(words),status,sig,near,lo,hi,f,a.P//12,rule,pen
