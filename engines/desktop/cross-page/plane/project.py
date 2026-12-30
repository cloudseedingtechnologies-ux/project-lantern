"""All arithmetic in these functions is compiled through the frozen meter."""
def col_transform(rows,G):
    out=[]
    for row in rows:
        col=[]
        for i in range(len(row)):
            val=0
            for a,b in zip(row[i:],G[i]):
                val=val+a*b
            col.append(val)
        out.append(col)
    return out
def transpose(rows):
    return [[row[j] for row in rows if len(row)>j] for j in range(len(rows))]
def coeff(grab,d,central,x,y):
    X=[1];Y=[1]
    for j in range(d):
        X.append(X[j]*x)
        Y.append(Y[j]*y)
    b=grab('coef',0)
    u=[[v*X[i]*Y[j] for j,v in enumerate(row)] for i,row in enumerate(b)]
    if central:
        G=grab('transform',0)
        u=col_transform(u,G)
    u=transpose(u)
    if central:
        u=col_transform(u,G)
    return [x for row in u for x in row]
def prices(grab,x,y,rad,tally,paired,zeros,quant):
    if zeros or quant:
        i=grab('dir',(x,y))
        if zeros:
            if rad[i>>3]&(1<<(i&7)):return None
        else:
            cap=[grab('cap',j) for j in rad[i]]
            if cap[0]==0 and cap[1]==0 and cap[2]==0 and cap[3]==0:return None
    e=grab('price',0)
    costs=[e*2048]
    if paired:
        u=[abs(x),abs(y),abs(x+y),abs(x-y)]
        delta=[grab('price',h+1)for h in u]
    for j,units in enumerate(tally):
        v=e*units[0]
        if paired:
            for h,a in zip(delta,units[1:],strict=True):
                v=v+h*a
        if quant:v=min(v,e*cap[j])
        costs.append(v)
    if costs[1]==0 and costs[2]==0 and costs[3]==0 and costs[4]==0:return None
    return costs
def integrate(c,stats,price):
    box=[]
    for u,e in zip(stats,price,strict=True):
        val=0
        if e!=0:
            for x,y in zip(u,c,strict=True):val=val+x*y
        box.append((val-e,val+e))
    return box
