"""Choose a palindromic leading quadratic form using odd centered derivatives."""
from pencil import *
def solve(A,b):
    x=[list(map(Q,(*row,i))) for row,i in zip(A,b)]
    for i in range(len(x)):
        h=next(j for j in range(i,len(x))if x[j][i])
        x[i],x[h]=x[h],x[i]
        x[i]=[v/x[i][i] for v in x[i]]
        for j,row in enumerate(x):
            if i!=j:x[j]=[u-row[i]*v for u,v in zip(row,x[i])]
    return [r[-1]for r in x]
def basis():
    q=pole4()
    ans=[]
    for h in range(1,12):
        q=op(q)
        if h%2:ans.append(q)
    return ans
def shaping(B,A):
    M=[]
    for q in B:
        a,b,r=shape([row[0]for row in q])
        assert a==b==0 and r==r[::-1]
        M.append(r[:6])
    v=solve(list(zip(*M)),A)
    w=canon([[sum(r[j][h]*f for r,f in zip(B,v))for h in range(4)]for j in range(13)])
    return w
if __name__=='__main__':
    B=basis()
    for Qq in ((1,0,0,0,0,0),(0,0,1,0,0,0),(0,0,0,0,1,0),(1,0,1,0,1,0),(2,0,1,0,1,0),(1,0,2,0,1,0),(1,0,1,0,2,0)):
        w=shaping(B,Qq)
        print(Qq,scores(w,k=127),max(abs(x).bit_length()for row in w for x in row))
