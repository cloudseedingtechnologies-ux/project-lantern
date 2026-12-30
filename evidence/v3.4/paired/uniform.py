import types,cache32 as C
from cache32 import need
L=types.SimpleNamespace(Q=C.Q)
B=C.SIZES
def lengths(d):
    # summary = n, first, last, bit widths, number of tiny rows, any HOLD
    out={w:76+96//w for w in B}
    edges=0
    def fold(start,w):
        nonlocal edges
        if w==1:
            if L.Q[start] not in d:return None
            t,v=d[L.Q[start]]
            held=t=='HOLD'
            codes=tuple(C.code(a) for a in v) if not held else (0,)*4
            r=(1,codes,codes,(0,)*4,int(not held and C.small(v)),held)
        else:
            left=fold(start,w//2);right=fold(start+w//2,w//2)
            if left is None and right is None:return None
            if not left or not right:r=left or right
            else:
                a,x,y,k,u,h=left
                b,p,q,l,v,f=right
                widths=[]
                for i in range(4):
                    z=p[i]-y[i]
                    vbits=(2*z if z>=0 else -2*z-1).bit_length()
                    widths.append(min(15,max(k[i],l[i],vbits)))
                edges+=1
                r=(a+b,x,q,widths,u+v,h or f)
        n,_,_,k,t,hold=r
        raw=(1+60*n+7)//8
        delta=(77+(n-1)*sum(k)+t+7)//8
        out[w]+=raw if n==1 or hold else min(raw,delta)
        return r
    top=fold(0,32)
    need(top[0]==len(d) and edges==len(d)-1,'edges')
    return out
