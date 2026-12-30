"""Conditional large corrections. Reuse the reconstructed old precision at vote time."""
def fit(d,T,V,F,C):
    H=126+F
    r=sum(x*x for x in d)
    z=sum(x*v for x,v in zip(d,V,strict=True))
    w=sum(map(abs,d))<<29
    A=(z<<H)//(r*T)
    C.update(Add=13,Mult=9,abs=4,LShift=2,FloorDiv=1,wide=1)
    limit=1<<(F-20)
    C.update(Sub=1,LShift=1)
    for D in (T-(1<<22),T+(1<<22)):
        C.update(Mult=4,Compare=2,Sub=3,Add=3,LShift=2,wide=6)
        if (A-2)*r*D>(z-w)<<H or (A+2)*r*D<(z+w)<<H:return None
        for x,y in zip(d,V,strict=True):
            P=A*x
            C.update(Mult=3,Compare=2,Sub=2,Add=2,LShift=2,wide=6)
            if (P-limit)*D>(y-(1<<29))<<H or (P+limit)*D<(y+(1<<29))<<H:return None
    return A
def predict(op,d,vals,mass,exponent):
    dot=r=0
    for a,x in zip(d,vals,strict=True):
        dot=op('Add',dot,op('Mult',a,x))
        r=op('Add',r,op('Mult',a,a))
    return op('FloorDiv',op('LShift',dot,exponent),op('Mult',mass,r)),r
def gate(op,d,s,A,words,long_field,vals,mass,exponent,r):
    F=136 if long_field else 106
    k=[]
    for w in words:
        c=op('BitAnd',w,32767)
        if op('GtE',c,128):return 'HOLD',('magnitude',)
        k.append(op('USub',c)if op('GtE',w,32768)else c)
    slack=op('Sub',op('LShift',1,op('Sub',F,1)),op('LShift',1,op('Sub',F,20)))
    for di,ki in zip(d,k,strict=True):
        if op('NotEq',op('Mult',di,k[s]),op('Mult',ki,d[s])):
            return 'HOLD',('alignment',)
        if op('Gt',op('abs',op('Sub',op('Mult',A,di),op('LShift',ki,F))),slack):
            return 'HOLD',('cell',)
    lo=hi=0
    for i,j in ((0,1),(0,2),(0,3),(1,2),(1,3),(2,3)):
        w=op('abs',op('Sub',op('Mult',d[i],vals[j]),op('Mult',d[j],vals[i])))
        e=op('LShift',op('Add',op('abs',d[i]),op('abs',d[j])),1)
        near=op('max',0,op('Sub',w,e));far=op('Add',w,e)
        lo=op('Add',lo,op('Mult',near,near))
        hi=op('Add',hi,op('Mult',far,far))
    v=op('LShift',k[s],F)
    center=op('abs',op('Sub',op('Mult',op('Mult',99,A),d[s]),op('Mult',100,v)))
    radius=op('Mult',198,d[s])
    norm=op('Mult',10,v)
    rr=op('Mult',r,r)
    target=op('Mult',op('Mult',norm,norm),rr)
    factor=op('LShift',op('Mult',9801,op('Mult',d[s],d[s])),op('LShift',exponent,1))
    bound=op('Add',center,radius)
    left=op('Sub',mass,2);dl2=op('Mult',left,left)
    high=op('Add',op('Mult',dl2,op('Mult',rr,op('Mult',bound,bound))),op('Mult',factor,hi))
    upper_limit=op('Mult',target,dl2)
    if op('LtE',high,upper_limit):
        return 'YES',('upper',center,radius,hi,high,upper_limit)
    floor=op('max',0,op('Sub',center,radius))
    right=op('Add',mass,2);dh2=op('Mult',right,right)
    lower=op('Add',op('Mult',dh2,op('Mult',rr,op('Mult',floor,floor))),op('Mult',factor,lo))
    lower_limit=op('Mult',target,dh2)
    return ('IMPOSSIBLE'if op('Gt',lower,lower_limit)else'HOLD'),('both',center,radius,hi,high,upper_limit,lo,lower,lower_limit)
