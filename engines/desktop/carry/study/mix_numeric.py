"""Query kernels for composite layout and separately reported finite-grid comparator."""
def join(fetch,q,cost,D,entries,r):
    coeff,step=fetch('poly',q,13)
    center=0
    for x,y in zip(D,coeff,strict=True):
        center=center+x*y
    eps=cost*step
    acc=[0,0,0,0]
    for k,col in entries:
        t=k*q
        u=fetch('high',t>>6,0)
        v=fetch('low',t&63,0)
        h=((u*v)>>344)+29
        for i,x in enumerate(col):acc[i]=acc[i]+h*x
    return [(center-eps,center+eps),*((x-a,x+a)for x,a in zip(acc,r,strict=True))]

def sealed_box(values,charges):
    return [(v-h,v+h)for v,h in zip(values,charges,strict=True)]
