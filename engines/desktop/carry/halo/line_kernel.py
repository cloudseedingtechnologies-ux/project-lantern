"""Instrumented integer proof given a nonzero primitive physical direction."""
def tangent(X,F,words,d):
    t=g=u=0
    half=1<<(F-1)
    cell=True
    for a,w,v in zip(X,words,d,strict=True):
        k=32768-w if w>=32768 else w
        if abs(a-(k<<F))+2>half:cell=False
        t=t+k*v
        g=g+v*v
        u=u+k*k
    left=100*(t*t)
    right=99*(g*u)
    return cell,u!=0,left,right,left<=right
