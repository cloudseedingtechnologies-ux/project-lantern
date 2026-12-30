"""Optional last check on a held proposal. Uses exact multiplication, shifts,
and 10 fixed Newton updates for one positive denominator. No extra divmods.
Assumes authenticated polynomial from a validated one-proposal reader.
"""
P=1220
B=1<<P

def inverse(d):
    if type(d) is not int or not 2<=d<1<<602:raise ValueError('denominator')
    r=B>>d.bit_length()
    for _ in range(10):
        r=(r*((B<<1)-d*r))>>P
    return r

def quotient(x,d,r):
    u=abs(x)
    if u>=d<<601:return None
    q=(u*r)>>P
    z=q*d
    if z!=u:
        if z+d!=u:return None
        q+=1
    return -q if x<0 else q

def certificate(f):
    if len(f)!=13 or any(type(x) is not int for x in f) or sum(map(abs,f))>=1<<601:
        raise ValueError('coefficients')
    first=next((j for j,v in enumerate(f) if v),None)
    if first is None:return None
    last=max(j for j,v in enumerate(f) if v)
    if (last-first)&1:return None
    s=1 if f[first]>0 else -1
    c=[x if s>0 else -x for x in f[first:last+1]]
    z=[c[0]]
    d=2*c[0];r=inverse(d)
    for i in range(1,len(c)//2+1):
        a=c[0]*c[i]
        for j in range(1,i):
            a-=z[j]*z[i-j]
        q=quotient(a,d,r)
        if q is None:return None
        z.append(q)
    # Check *all* coefficients, including the high half not used in reconstruction.
    out=[0]*len(c)
    for i,x in enumerate(z):
        for j,y in enumerate(z):
            out[i+j]+=x*y
    if any(x!=c[0]*y for x,y in zip(out,c)):return None
    return first,s,tuple(z)

def complete(record,T):
    """A proof for the proposal can turn a HOLD into a decision.
    A negative sign still needs the caller's separate nearestness guarantee.
    """
    if record[1]!='HOLD' or not T:return record[1],None
    proof=certificate(record[6])
    if proof is None:return 'HOLD',None
    sign=proof[1]
    if sign>0:return 'YES',proof
    if record[3] is True:return 'NO',proof
    return 'HOLD',proof
