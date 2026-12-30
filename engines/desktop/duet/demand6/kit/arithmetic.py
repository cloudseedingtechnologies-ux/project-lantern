"""Only integer operations, fully instrumented with the original pinned meter."""
def compact(lanes):
    # Sign-magnitude unpacking, step reconstruction and common inflation.
    H=0
    X=[]
    for u in lanes:
        v=u & 524287
        s=max(0,(v>>11)-1)
        a=(v-(s<<11))<<s
        if u>=524288:a=-a
        X.append(a)
        H=max(H,s)
    return X,2<<H

def positive(X,frac,radius,mask):
    # Round |x| to the nearest-even BF16 grid. Inherent subnormal step one.
    words=[]
    terms=[]
    gap=0
    target=0
    pad=99*radius
    for j,h in enumerate(X):
        if mask & (1<<j):
            words.append(0)
            continue
        x=abs(h)
        level=max(0,x.bit_length()-frac-8)
        shift=level+frac
        m=x>>shift
        rest=(x-(m<<shift))<<1
        step=1<<shift
        if rest>step or (rest==step and (m&1)):
            m=m+1
        word=(level<<7)+m
        if h<0 and word!=0:word=word+32768
        words.append(word)
        z=m<<shift
        terms.append((x,z))
        right=10*z
        delta=abs(99*x-10*right)+pad
        gap=gap+delta*delta
        target=target+right*right
    return tuple(words),gap<=target,terms

def negative(terms,frac,radius):
    # Called only after a failed test on a proven nonzero address.
    edge=1<<(frac-1)
    left=0
    right=0
    tiny=True
    for x,z in terms:
        a=10*max(0,abs(x-z)-radius)
        d=x+radius
        left=left+a*a
        right=right+d*d
        if d>edge:tiny=False
    return tiny or left>right
