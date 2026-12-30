"""Arithmetic for 522 fractional bits. Every operation is run through the same meter."""
def square_add(total,x):
    # Unsigned addition of a square in radix 2^522. Never form full square.
    hi,lo=total
    a=x>>261
    b=x & ((1<<261)-1)
    core=b*b+((a*b)<<262)+lo
    return (hi+a*a+(core>>522),core & ((1<<522)-1))
def le(x,y):
    a,b=x
    c,d=y
    return a<c or (a==c and b<=d)
def longer(X):
    # Scaled centers have magnitude at most 33 and are subnormal in BF16.
    s=1<<522
    words=[]
    pairs=[]
    left=(0,0)
    bound=0
    for h in X:
        x=abs(h)
        k=x>>522
        twice=(x-(k<<522))<<1
        if twice>s or (twice==s and (k&1)):k=k+1
        z=k<<522
        word=k
        if h<0 and k!=0:word=k+32768
        words.append(word)
        pairs.append((x,z))
        y=(x<<6)+(x<<5)+(x<<1)+x
        delta=abs(y-((k*100)<<522))+198
        left=square_add(left,delta)
        bound=bound+100*(k*k)
    return tuple(words),le(left,(bound<<522,0)),pairs,left,bound
def strict(pairs):
    a=(0,0)
    b=(0,0)
    tiny=True
    for x,z in pairs:
        m=max(0,abs(x-z)-2)
        u=(m<<3)+(m<<1)
        v=x+2
        if v>1<<521:tiny=False
        a=square_add(a,u)
        b=square_add(b,v)
    ah,al=a
    bh,bl=b
    return tiny or ah>bh or (ah==bh and al>bl),a,b
