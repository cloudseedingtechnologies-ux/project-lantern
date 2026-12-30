"""Lantern v2.9. Standalone fixed-size arithmetic on the original seven bins.
All returned diagnostics are outside the online state. No reference or challenge imports.
"""
A=1<<149
P=1936
S=1<<P
R=25
G=160
M=65
U=1<<133
E=1<<34
def check(ok):
    if not ok: raise ArithmeticError('arithmetic contract')
def lane(v):
    check(abs(v)<(1<<2559))
    return v
def compile_rom():
    # Provision once, including proof of the Taylor tail bound.
    from math import factorial
    a=[S//(factorial(i)<<(i*R)) for i in range(M,0,-1)]
    check(a[0]>0 and 2*S < (factorial(M+1)<<((M+1)*R)))
    fields=[k.to_bytes((k.bit_length()+7)//8,'big') for k in a]
    head=b'L29'+bytes((R,M,G))+P.to_bytes(2,'big')
    table=head+bytes(map(len,fields))+b''.join(fields)
    check(len(table)==8066)
    return table

def scaled(a,b,k):
    """floor(a*b/2**(2*k)) for signed a, b>=0. Four bounded products."""
    m=(1<<k)-1
    u,v=a>>k,a&m
    w,z=b>>k,b&m
    cross=lane(lane(u*z)+lane(v*w))
    cross=lane(cross+(lane(v*z)>>k))
    return lane(lane(u*w)+(cross>>k))

def weights(T,rom):
    # 65 Horner multiplications including the implicit constant S.
    check(type(T)==int and -A<=T<=A and len(rom)==8066)
    y=0;pos=8+M
    for i in range(8,8+M):
        end=pos+rom[i];c=int.from_bytes(rom[pos:end],'big');pos=end
        y=lane(c+(lane(y*abs(T))>>149)) if i!=8 else c
    y=lane(S+(lane(y*abs(T))>>149))
    for _ in range(R):y=scaled(y,y,P//2)
    L=[S,y]
    for j in range(5):L.append(scaled(L[-1],y,P//2))
    check(S<=y<3*S and L[-1]<729*S and pos==len(rom))
    return L

def unit(w):
    b=abs(w)
    k=b>>7
    a=b if k==0 else ((128+(b&127))<<(k-1))
    return -a if w<0 else a
def round_index(n,d):
    # Signed index among finite words in [-1,1], zero canonical.
    a=abs(n);s=max(0,a.bit_length()-d.bit_length()-7)
    s-=int(s>0 and a<d<<(7+s))
    h=d<<s
    u,r=divmod(a,h)
    raw=(s<<7)+u+int((r<<1)+(u&1)>h)
    check(raw<=0x3f80)
    return -raw if n<0 else raw

def proposal(bank,T,L):
    # Contract once. Accumulate 28 triangular Gram terms while checking midpoints.
    b=bank if T>=0 else bank[::-1]
    d=[row[0] for row in b]
    den=lane(sum(lane(x*y) for x,y in zip(d,L)))
    check(den>=S)
    gram=[[0]*(j+1) for j in range(7)]
    nzz=0; nz=[0]*7; words=[];nearest=True
    for h in range(1,65):
        n=[row[h] for row in b]
        num=lane(sum(lane(x*y) for x,y in zip(n,L)))
        i=round_index(num,den);z=unit(i)
        words.append(i if i>=0 else 32768-i)
        l=z+unit(i-1);r=z+unit(i+1)
        left=lane((num<<1)-lane(den*l));right=lane(lane(den*r)-(num<<1))
        check(min(left,right)>=0 and max(left,right)>=S)
        m=l if left<=right else r
        diff=0
        for j,a in enumerate(n):
            diff|=(a<<1)-m*d[j]
            nz[j]+=a*z
            for k in range(j+1):gram[j][k]+=a*n[k]
        nearest &= T==0 or min(left,right)>(1<<342) or diff==0
        nzz+=z*z
    v=[100*a-50*y*nzz for a,y in zip(nz,d)]
    f=[0]*13
    for j in range(7):
        for k in range(j+1):
            c=-99*gram[j][k]+d[j]*v[k]+d[k]*v[j]
            f[j+k]+=c<<(j!=k)
    check(sum(map(abs,f))<1<<601)
    return tuple(words),tuple(f),nearest

def local(f,x,T,b=G,p=P,e=E):
    # b=160 primary. b=0 has its own ablation below (no translation).
    if b==G:
        a=x>>(p-G)
        v=[c<<(G*(12-j)) for j,c in enumerate(f)]
        for i in range(11,-1,-1):
            for j in range(i,12):
                v[j]=lane(v[j]+lane(a*v[j+1]))
        l=x-(a<<(p-G))
    else:
        check(b==0)
        v=f;l=x
    h=l+(e if T else 0)
    extra=(p-b)&1
    k=(p-b+extra)//2
    l <<= extra; h <<= extra
    lo=hi=v[12]
    for j in range(11,-1,-1):
        lo=lane(v[j]+scaled(lo,l if lo>=0 else h,k))
        hi=lane(v[j]-scaled(-hi,h if hi>=0 else l,k))
    check(lo<=hi)
    return lo,hi

def decide(bank,T,rom,translate=True):
    return assess(bank,T,weights(T,rom),translate,P,E)
def assess(bank,T,L,translate,p,e):
    words,f,nearest=proposal(bank,T,L)
    lo,hi=local(f,L[1],T,G if translate else 0,p,e)
    sign='ZERO' if lo==hi==0 else 'POS' if lo>0 else 'NEG' if hi<0 else 'OPEN'
    verdict='YES' if lo>=0 else 'NO' if hi<0 and nearest else 'HOLD'
    return words,verdict,sign,nearest,lo,hi,f
