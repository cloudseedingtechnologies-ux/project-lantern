"""Store a scalar projection and a certified squared distance from its line."""
def fit(d,T,V,F,C):
    L=126+F
    r=sum(x*x for x in d)
    z=sum(x*v for x,v in zip(d,V,strict=True))
    w=sum(map(abs,d))<<29
    A=(z<<L)//(r*T)
    C.update(Add=13,Mult=9,abs=4,LShift=2,FloorDiv=1,wide=1)
    for D in (T-(1<<22),T+(1<<22)):
        C.update(Mult=4,Compare=2,Sub=3,Add=3,LShift=2,wide=6)
        if (A-2)*r*D>(z-w)<<L or (A+2)*r*D<(z+w)<<L:return None
    radius=energy=0
    for x,v in zip(d,V,strict=True):
        X=(v<<L)//T
        C.update(FloorDiv=1,LShift=1,wide=1)
        for D in (T-(1<<22),T+(1<<22)):
            C.update(Mult=2,Sub=3,Add=3,LShift=2,Compare=2,wide=6)
            if (X-2)*D>(v-(1<<29))<<L or (X+2)*D<(v+(1<<29))<<L:return None
        g=X-A*x
        C.update(Sub=2,Mult=2,Add=4,abs=2,LShift=2,Compare=1)
        if abs(g)+2>1<<(F-44):return None
        radius+=(abs(g)<<9)+65536
        energy+=g*g
    C.update(Compare=2,LShift=1,RShift=1)
    j=energy>>F
    if radius>1<<F or j>=1<<40:return None
    return A,j
def gate(op,d,s,A,words,long_field,j):
    F=164 if long_field else 132
    k=[]
    for w in words:
        c=op('BitAnd',w,32767)
        if op('GtE',c,128):return 'HOLD',('magnitude',)
        k.append(op('USub',c) if op('GtE',w,32768)else c)
    slack=op('Sub',op('LShift',1,op('Sub',F,1)),op('LShift',1,op('Sub',F,44)))
    r=0
    for di,ki in zip(d,k,strict=True):
        if op('NotEq',op('Mult',di,k[s]),op('Mult',ki,d[s])):
            return 'HOLD',('alignment',)
        if op('Gt',op('abs',op('Sub',op('Mult',A,di),op('LShift',ki,F))),slack):
            return 'HOLD',('cell',)
        r=op('Add',r,op('Mult',di,di))
    v=op('LShift',k[s],F)
    center=op('abs',op('Sub',op('Mult',op('Mult',99,A),d[s]),op('Mult',100,v)))
    radius=op('Mult',198,d[s])
    norm=op('Mult',10,v)
    target=op('Mult',op('Mult',norm,norm),r)
    factor=op('LShift',op('Mult',9801,op('Mult',d[s],d[s])),F)
    bound=op('Add',center,radius)
    high=op('Add',op('Mult',r,op('Mult',bound,bound)),op('Mult',factor,op('Add',j,2)))
    if op('LtE',high,target):
        return 'YES',('upper',center,radius,high,target)
    floor=op('max',0,op('Sub',center,radius))
    lower=op('Add',op('Mult',r,op('Mult',floor,floor)),op('Mult',factor,op('max',0,op('Sub',j,1))))
    return ('IMPOSSIBLE'if op('Gt',lower,target)else'HOLD'),('both',center,radius,high,target,lower)
