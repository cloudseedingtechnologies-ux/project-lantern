"""Optional orthogonal envelope. Only try at seal after direct common-scale fit fails.
All eligibility tests concern the true projected value, never the BF16 decision.
"""
def fit(d,T,V,F,C):
    L=126+F
    r=sum(z*z for z in d)
    h=sum(z*y for z,y in zip(d,V,strict=True))
    w=sum(abs(z) for z in d)<<29
    A=(h<<L)//(r*T)
    C.update(Add=13,Mult=9,abs=4,LShift=2,FloorDiv=1,wide=1)
    # Compare the projected endpoints with the common scalar interval.
    for D in (T-(1<<22),T+(1<<22)):
        C.update(Mult=3,LShift=2,Compare=2,Sub=3,Add=3,wide=6)
        if (A-2)*r*D>(h-w)<<L or (A+2)*r*D<(h+w)<<L:
            return None
    # The tightest eligible whole-bit envelope. No divided rounding.
    maxgap=0
    for z,y in zip(d,V,strict=True):
        P=A*z
        C.update(Mult=1)
        for D in (T-(1<<22),T+(1<<22)):
            left=P*D-((y-(1<<29))<<L)
            right=((y+(1<<29))<<L)-P*D
            maxgap=max(maxgap,max(left,right))
            C.update(Mult=2,LShift=2,Sub=4,Add=2,max=2,wide=10)
    # Test against the smaller mass for both endpoint tests.
    for b in range(14,0,-1):
        C.update(Sub=3,Add=1,Mult=1,LShift=1,Compare=1,wide=1)
        e=48+8*b
        if maxgap<=(T-(1<<22))<<(F-e-1):return A,b
    return None
def gate(op,d,s,A,words,long_field,bucket):
    # Return a dot-product decision on the same old four-word proposal.
    F=192 if long_field else 172
    e=op('Add',48,op('LShift',bucket,3))
    k=[]
    for w in words:
        c=op('BitAnd',w,32767)
        if op('GtE',c,128):return 'HOLD',('magnitude',)
        k.append(op('USub',c) if op('GtE',w,32768)else c)
    slack=op('Sub',op('LShift',1,op('Sub',F,1)),
        op('LShift',1,op('Sub',op('Sub',F,e),1)))
    for di,ki in zip(d,k,strict=True):
        if op('NotEq',op('Mult',di,k[s]),op('Mult',ki,d[s])):
            return 'HOLD',('alignment',)
        if op('Gt',op('abs',op('Sub',op('Mult',A,di),op('LShift',ki,F))),slack):
            return 'HOLD',('cell',)
    v=op('LShift',k[s],F)
    center=op('abs',op('Sub',op('Mult',op('Mult',99,A),d[s]),op('Mult',100,v)))
    radius=op('Mult',198,d[s])
    norm=op('Mult',10,v)
    target=op('Mult',norm,norm)
    bound=op('Add',center,radius)
    high=op('Add',op('Mult',bound,bound),
             op('LShift',9801,op('LShift',op('Sub',F,e),1)))
    if op('LtE',high,target):
        return 'YES',('upper',center,radius,high,target)
    floor=op('max',0,op('Sub',center,radius))
    lower=op('Mult',floor,floor)
    return ('IMPOSSIBLE' if op('Gt',lower,target)else 'HOLD'),('both',center,radius,high,target,lower)
