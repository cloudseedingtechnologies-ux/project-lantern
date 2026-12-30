"""Post-score extra root attempt before visiting any detail shards. Metered."""
def fold(rom,cols,q):
    W=1
    for j in range(1,27):
        W=W*8*j
    err=32*W
    lo,hi=wt(rom,q)
    dl=Q-hi
    dh=Q-lo
    box=[]
    for e,a,c,h,r in cols:
        if e==255:
            box.append((0,0))
        else:
            z=[]
            for j in range(19):
                z.append(c[j]<<j)
            for j in range(19,27):
                z.append(19*z[j-2]-152*z[j-4]+665*z[j-6]-1729*z[j-8]+2717*z[j-10]-2508*z[j-12]+1254*z[j-14]-285*z[j-16]+19*z[j-18])
            y=z[26]
            d=1
            for j in range(26,0,-1):
                d=d*8*j
                y=y*q+d*z[j-1]
            s=58+a
            v=((y-err)<<s,(y+err)<<s)
            for _ in range(e):
                v=pair(v,dl,dh)
            if h!=0:
                l,k=wt(rom,q*h)
                v=pair(v,l,k)
            box.append(v)
    return box
