"""Reconstruct the template system and signed mass relations by exact elimination."""
from fractions import Fraction as Fr
from math import comb,factorial,gcd,lcm

def contact(h,order,d=2,parity=0):
    variables=[(k,j) for k in range(d+1) for j in range((k+parity)%2,h+1)]
    A=[]
    for n in range(parity,order,2):
        A.append([Fr(comb(n,k)*factorial(k)*(j**max(n-k,0))*(2 if j else 1)) for k,j in variables])
    used=set()
    for row in A:
        pivot=next((k for k,c in enumerate(row) if c),None)
        if pivot is None: continue
        used.add(pivot)
        den=row[pivot]
        row[:]=[c/den for c in row]
        for other in A:
            if other is row: continue
            x=other[pivot]
            other[:]=[c-x*d for c,d in zip(other,row)]
    free=[i for i in range(len(variables)) if i not in used]
    sols=[]
    for col in free:
        sol=[0]*len(variables)
        sol[col]=1
        for row in A:
            pivot=next((k for k,c in enumerate(row) if c),None)
            if pivot is None: continue
            sol[pivot]=-row[col]
        den=lcm(*(x.denominator for x in sol))
        coeff=[int(den*x) for x in sol]
        sols.append((col,coeff))
    return variables,sols
def moments(P,U,high=4):
    parity=U[0][1]
    V=[]
    for i in range(high+1):
        if i%2!=parity:
            V.append(Fr(0))
            continue
        V.append(Fr(sum(c*comb(i,k)*factorial(k)*(2 if j else 1)*j**(max(i-k,0))
                 for c,(k,j) in zip(P,U)),factorial(i)))
    return V

def series(k,odd,d,r):
    v,ss=contact(3,r,d,odd)
    return [moments(a,v,r+2*k)[r::2] for _,a in ss]

def metric(n=12):
    y=series(n,0,2,20)[0]
    grid=[]
    for odd in [0,1]:
        a,b=series(n,odd,1,10+odd)
        for u,v,d in [(a,a,1),(a,b,2),(b,b,1)]:
            mass=[]
            for i in range(n+1):
                mass.append((sum(u[j]*v[i-j-odd]*d for j in range(i+1-odd))-sum(y[j]*mass[i-j] for j in range(1,i+1)))/y[0])
            m=[mass[j]*factorial(2*j) for j in range(n+1)]
            d3=(m[3]-5*m[2]+4*m[1])/720
            d2=(m[2]-m[1]-144*d3)/24
            d1=m[1]/2-4*d2-9*d3
            d0=m[0]-2*(d1+d2+d3)
            dd=[d0,d1,d2,d3]
            for i in range(4,n+1):
                dd.append(2*(d1+4**i*d2+9**i*d3)-m[i])
            grid.append(dd)
    return list(map(list,zip(*grid)))
def rref(A):
    A=[row[:] for row in A]
    used=set()
    for row in A:
        pivot=next((k for k,c in enumerate(row) if c),None)
        if pivot is None: continue
        used.add(pivot)
        den=row[pivot]
        row[:]=[c/den for c in row]
        for other in A:
            if other is row: continue
            x=other[pivot]
            other[:]=[c-x*d for c,d in zip(other,row)]
    free=[i for i in range(len(A[0])) if i not in used]
    sols=[]
    for col in free:
        sol=[0]*len(A[0])
        sol[col]=1
        for row in A:
            pivot=next((k for k,c in enumerate(row) if c),None)
            if pivot is None: continue
            sol[pivot]=-row[col]
        den=lcm(*(x.denominator for x in sol))
        coeff=[int(den*x) for x in sol]
        sols.append((col,coeff))
    return sols
