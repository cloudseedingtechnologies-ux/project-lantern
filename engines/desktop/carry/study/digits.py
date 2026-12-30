"""AST-metered prefix and signed digit decoding. load returns a fixed 128-bit big-endian window."""
MASK=(1<<128)-1
def unpack3(load,fetch):
    p=0
    for k in range(-128,129):
        u=(load(p>>3)<<(p&7))&MASK
        entry=fetch('prefix',u>>116,0)
        n=entry&63
        if n==0:
            p=p+12
            continue
        if n==63:
            n=((u>>109)&2047)+41
            z=n<<7
            w=z.bit_length()+1
            t=109
            mask=(1<<w)-1
            v=[]
            for j in range(4):
                t=t-w
                v.append(((u>>t)&mask)-z)
            p=p+(128-t)
            yield k,(n,*v)
        else:
            lng=(entry>>6)&127
            rank=(u>>(128-lng))-((entry>>13)<<(lng-12))
            p=p+lng
            z=n<<7
            b=(z<<1)+1
            inv=fetch('inverse',n,0)
            x=(rank*inv)>>72
            y=(x*inv)>>72
            a=(y*inv)>>72
            yield k,(n,a-z,y-a*b-z,x-y*b-z,rank-x*b-z)
def charges3(mask):
    r=[59392]
    for j in range(4):
        r.append(7602176 if (1<<j)&mask else 0)
    return r
