"""Fraction-free integer basis search, used offline only.

All row operations are integer additions or swaps. The mathematical check
in check.py verifies the final basis separately and needs no LLL theorem.
"""
from math import factorial
def powers(m,L):
    A=1<<149
    Q=factorial(20)*A**20
    return [((sum((factorial(20)//factorial(i))*(j*m)**i*A**(20-i) for i in range(21)))<<L)//Q for j in range(7)]

def data(b):
    n=len(b)
    d=[1]
    l=[[0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            v=sum(x*y for x,y in zip(b[i],b[j]))
            for k in range(j):
                v=(v*d[k+1]-l[i][k]*l[j][k])//d[k]
            if j==i:d.append(v)
            else:l[i][j]=v
    return d,l

def reduce_lattice(b):
    d,l=data(b)
    k=1
    n=len(b)
    count=0
    def size(k,j):
        x=l[k][j]
        if abs(x)*2>d[j+1]:
            q=(x+(d[j+1]>>1))//d[j+1]
            b[k]=[u-q*v for u,v in zip(b[k],b[j])]
            l[k][j]-=q*d[j+1]
            for i in range(j):
                l[k][i]-=q*l[j][i]
    while k<n:
        count+=1
        size(k,k-1)
        L=l[k][k-1]
        a=d[k-1]*d[k+1]+L*L
        if 4*a>=3*d[k]*d[k]:
            for j in reversed(range(k-1)):size(k,j)
            k+=1
        else:
            b[k-1],b[k]=b[k],b[k-1]
            for i in range(k-1):l[k][i],l[k-1][i]=l[k-1][i],l[k][i]
            for i in range(k+1,n):
                A,B=l[i][k-1:k+1]
                l[i][k-1]=(d[k-1]*B+L*A)//d[k]
                l[i][k]=(d[k+1]*A-L*B)//d[k]
            d[k]=a//d[k]
            k=max(1,k-1)
    if data(b)!=(d,l): raise ArithmeticError("Gram update mismatch")
    return count
def basis(m,L):
    b=[[int(i==j) for j in range(7)]+[0] for i in range(7)]
    for k in range(160,L+160,160):
        w=powers(m,min(k,L))
        for v in b:v[-1]=sum(x*y for x,y in zip(v,w))
        reduce_lattice(b)
    return b

