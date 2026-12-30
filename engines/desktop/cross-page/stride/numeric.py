"""Additional AST-metered kernel for exact binomial sums and high-precision mass."""
def sum_terms(get,a,b,groups):
    accum=[(0,0) for _ in range(4)]
    for K,mag,items in groups:
        values=point_sum(get,a,b,items,mag)
        if K:
            lo,hi=factors_box(get,a,b,K)
            values=[product_out(l,h,lo,hi)for l,h in values]
        accum=[(x+l,y+h)for (x,y),(l,h)in zip(accum,values,strict=True)]
    return accum

def mass(get,powers,d,fields):
    X,Y,norm=powers
    E,unused0,unused1,*c=get('poly',norm,d)
    m=0
    for i,t in enumerate(c):
        for j in range(i+1):
            coef=get('binom',i,j)*X[j]*Y[i-j]*t
            x,p=next(fields)
            m=m+(x<<p)*coef
    e=2048*E+(1<<286)
    return (m-e,m+e)

def surely_tiny(box):
    lo,hi=box[0]
    for l,h in box[1:]:
        if (max(abs(l),abs(h))<<127)>lo:return False
    return True
