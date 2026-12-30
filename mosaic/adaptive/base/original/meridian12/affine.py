"""Condition the mixed-moment search using a narrow integer coordinate.
The original integer projection still signs every accepted certificate.
"""
import tensor,moment

def normal(op,x,y):
    # Primitive perpendicular to (x,y). Its support may exceed the legal query ball.
    a=op('abs',x);b=op('abs',y)
    while op('NotEq',b,0):
        t=op('FloorDiv',a,b)
        a,b=b,op('Sub',a,op('Mult',b,t))
    u=op('FloorDiv',y,a);v=op('USub',op('FloorDiv',x,a))
    if op('Lt',u,0)or(op('Eq',u,0)and op('Lt',v,0)):
        u=op('USub',u);v=op('USub',v)
    return [(u,v)]if op('LtE',op('Add',u,op('abs',v)),16)else []

def project(op,x,y,a,b):
    # Coefficients come from a small, fixed set. Charge both products.
    return op('Add',op('Mult',a,x),op('Mult',b,y))
def coordinates(op,ss):
    # Count possible offsets on a trial line. No ordering dependence in the choice.
    best=258;winner=None
    for a,b in ((0,1),(1,0),(1,1),(-1,1),(2,1),(-2,1),(1,2),(-1,2)):
        if op('LtE',best,6):break
        n=0;lo=385;hi=-385
        touched=[op('Add',0,0) for i in range(769)]
        for x,y,r in ss:
            t=project(op,x,y,a,b)
            if op('Eq',touched[t+384],0):
                if op('Lt',t,lo):lo=t
                hi=op('max',hi,t)
                if op('Gt',op('Sub',hi,lo),256):break
                touched[t+384]=op('Add',0,1)
                n=op('Add',n,1)
                if op('GtE',n,best):break
        else:
            best=n;winner=(a,b,op('Add',lo,128))
    return winner
def candidates(m,ss):
    op=m.op
    X=Y=0
    for x,y,v in ss:
        X=op('Add',X,op('Mult',x,v));Y=op('Add',Y,op('Mult',y,v))
    if op('NotEq',X,0)or op('NotEq',Y,0):return normal(op,X,Y),'linear'
    x0,y0,_=ss[0]
    dx=op('Sub',ss[1][0],x0);dy=op('Sub',ss[1][1],y0)
    if all(op('Eq',op('Mult',dx,op('Sub',y,y0)),op('Mult',dy,op('Sub',x,x0))) for x,y,_ in ss):
        return normal(op,dx,dy),'line'
    a,b,c=coordinates(op,ss)
    if not a or not b:
        co=tensor.form(m,ss if not a else [(y,x,r)for x,y,r in ss])
        if not b:co.reverse()
        return tensor.roots(m,co),'axes'
    # If t=ax+by-c then (bu-av)x+vt=b(ux+vy)-cv. b is positive.
    # Stop on a *complete* homogeneous form. Never infer uniqueness from a single line.
    data=[(x,op('Sub',project(op,x,y,a,b),c),r) for x,y,r in ss]
    co=tensor.form(m,data)
    if len(co)<2:return [],'shear'
    for _ in range(4):m.debit('rom')
    ans=[]
    for u,v in moment.RAYS:
        t=op('Sub',op('Mult',b,u),op('Mult',a,v))
        h=co[0];p=1
        for z in co[1:]:
            p=op('Mult',p,v)
            h=op('Add',op('Mult',h,t),op('Mult',z,p))
        if op('Eq',h,0):
            ans.append((u,v))
            if len(ans)==len(co)-1:break
    return ans,'shear'
