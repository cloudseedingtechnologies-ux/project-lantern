"""Exploratory integer product selection. No challenge draw or reader outcomes are used."""
def mul(p,k):
    return [x-y for x,y in zip(p+[0]*k,[0]*k+p)]
def scores(p):
    return (sum(map(abs,p)),sum(x!=0 for x in p))
def greedy(penalty,limit):
    p=[1]
    d=1
    us=[]
    for i in range(1,85):
        _,k,p=min((sum(map(abs,t))*(1000+penalty*k),k,t) for k in range(1,limit+1) if (t:=mul(p,k)))
        d*=k
        us.append(k)
        l,n=scores(p)
        c=9*i-d.bit_length()
        if i>=72:yield c,l,n,us[:]
        if l>400000:break
def score(c,l,n,u):return c-0.0002*l-0.09*max(0,n-750)
def frontier():
    pts=[r for x in (1,2,3,5,7,9,11,13,15,18,21,24,30,35,42) for z in (22,25,28,31) for r in greedy(x,z)]
    pts=sorted(set((c,l,n,tuple(u))for c,l,n,u in pts if l<=240000 and n<=1000),key=lambda r:(score(*r),r),reverse=True)
    print(len(pts))
    for c,l,n,u in pts[:20]:print(c,l,n,len(u))
    for w in (45000,60000,90000,120000,150000,180000,220000):
        c,l,n,u=max((x for x in pts if x[1]<=w),key=lambda t:(t[0],-t[1]))
        print(c,l,n,len(u),','.join(map(str,u)))
if __name__=="__main__":frontier()
