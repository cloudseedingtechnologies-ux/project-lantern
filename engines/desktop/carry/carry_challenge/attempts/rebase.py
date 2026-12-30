exec(open('fit.py').read().split("if __name__=='__main__'")[0])
import itertools
def run3(order,method,coefs,filename="slope.txt"):
 h=get(filename,order)
 p,counts=budget(h,method=method);D=measure(counts)
 r=[0]*len(p)
 rec=[];acc=[]
 for j,n in enumerate(coefs):
    if j==0:cap=[128*c-abs(v) for c,v in zip(counts,p)]
    if j==1:cap=[128*c for c in counts]
    if j==2:cap=[128*c-abs(v) for c,v in zip(counts,r)]
    start=time.monotonic()
    steps,pr,res=fit(cap,D*abs(n)//99>>126,round((depth(h)+115)/2)+7,False)
    for i,v in enumerate(pr):r[i]+=v*(1 if n>0 else -1)
    a=-log2(abs(res)/Q)
    print('summary',order,method,n,len(steps),min(cap),round(a,3),round(time.monotonic()-start,2),flush=True)
    rec.append(steps);acc.append(a)
    if a<round((depth(h)+115)/2)+3:break
 return rec,acc
if __name__=='__main__':
 for method in (3,4):
    for coefs in ((25,25,325),(75,-225,-225),(325,25,25),(375,-325,-25),(-225,-225,75)):
        rec,acc=run3(102,method,coefs)
        if len(acc)==3 and min(acc)>346:
            print('OK',method,coefs,rec,flush=True)
