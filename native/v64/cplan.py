from bounded_cpp import *
from reference import ref,F
with open('cplan.csv','w') as f:
 wr=csv.writer(f);wr.writerow('sample tau dense reads saved_pct first final rescues heads'.split())
 for label,k,x,q in samples():
  stream=seal(k,x);dense=len(k)*256
  iv=[ref(k.astype(float),x.astype(float),a.astype(float)) for a in q]
  for t in [.05,.1,.15]:
   link=Link(stream)
   y,B,first,last,n=route(link,q,t)
   for a,row,b in zip(y,iv,B):
    err=sum(max(abs(F(float(u))-l),abs(F(float(u))-h))**2 for u,(l,h) in zip(a,row))
    den=sum(0 if l<=0<=h else min(l*l,h*h) for l,h in row)
    check(err<=F(str(t))**2*den and err<=(F(float(b))+F(1,10**10))**2)
   check(link.bytes<=dense+4*832)
   wr.writerow([label,t,dense,link.bytes,round(100*(1-link.bytes/dense),3),str(first),str(last),n,len(q)])
print('pass')
