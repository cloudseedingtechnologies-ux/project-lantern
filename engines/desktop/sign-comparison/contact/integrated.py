"""Retrospective sign refinement. A positive kernel controls a mixed sign sequence.
Use only the original licensed small-tick region, validated map and exact coefficients.
No second lift, geometry-specific witness, reconstructed root or division.
"""
from algebra import need,lift,unanimous,Guard
GCD=bytes([1,4,2,4,3,24,4,56,5,140,6,84,1])
def first_term(seq,T,h,limit=2559):
    """Returns sign or None, reason, leading index, lhs, floored charge."""
    need(len(seq)==13 and 0<T<=1<<85 and h in (3,4),'kernel domain')
    j=next((i for i,b in enumerate(seq) if b),None)
    if j is None:return None,'zero',None,None,None
    a=T>>((T&-T).bit_length()-1)
    r=150-(T-1).bit_length()
    def mul(x,y):
        if x and y and x.bit_length()+y.bit_length()>limit:raise Guard
        return x*y
    def coeff(i):
        z=mul(GCD[i],abs(seq[i]))
        return mul(z,a) if i&1 else z
    try:
        left=mul(13*h+1+j,coeff(j))
        right=0
        for i in range(12,j,-1):
            curr=mul((j+1)<<1,coeff(i))
            if curr and right and max(curr.bit_length(),right.bit_length())>=limit:raise Guard
            right=(right+curr)>>r
    except Guard:
        return None,'width',j,None,None
    if left>right:return (1 if seq[j]>0 else -1),'integrated',j,left,right
    return None,'open',j,left,right

def certificate(f,T,h,table):
    old=lift(f,T,h,table=table)
    vote,tag,peak,seq=old
    if tag=='mixed':return old,first_term(seq,T,h)
    return old,(vote,tag,None,None,None)
