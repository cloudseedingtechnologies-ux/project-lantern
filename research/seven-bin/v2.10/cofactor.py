"""Supplement only. Bounded cofactor arithmetic on an already certified
strict midpoint polynomial c. The anchor sign and gap are from the reader.
Returns sign or 0 (no proof). No integer divisions in this function.
"""
def cofactor(f,c,d,v,sign,gap,DH):
    # v = c*c from the existing square check. Require c != 0 and signed proof.
    if not sign or ((gap+(1<<296))<<32)>=DH:return 0
    u=[sum(c[j]*d[i-j]for j in range(max(0,i-6),min(7,i+1)))for i in range(13)]
    i=next(k for k in range(13)if v[k])
    for j in range(13):
        h=u[i]*v[j]-u[j]*v[i]
        if h:break
    if not h:return 0
    a=f[i]*v[j]-f[j]*v[i]
    b=f[j]*u[i]-f[i]*u[j]
    if abs(b)>=abs(a)<<32:return 0
    if any(h*f[k]!=a*u[k]+b*v[k]for k in range(13)):return 0
    return sign if (a>0)==(h>0) else -sign
