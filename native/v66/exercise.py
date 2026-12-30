import tempfile,os,csv
from inputs import samples
from gate import *
from reference import ref
def exact_err(out,refs,t):
 worst=0.
 for x,row in zip(out,refs):
  err=sum(max(abs(Fraction(float(u))-l),abs(Fraction(float(u))-h))**2 for u,(l,h) in zip(x,row))
  den=sum(0 if l<=0<=h else min(l*l,h*h) for l,h in row)
  check(den>0 and err<=Fraction(str(t))**2*den)
  worst=max(worst,float(err/den)**.5)
 return worst
class Trace:
 def __init__(self,file):self.file=file;self.seen=set()
 def __call__(self,i,n):
  buf=[]
  for j in range(i,i+n):
   check(j not in self.seen and 0<=j<23);self.seen.add(j)
   b=os.pread(self.file.fileno(),PAGE,j*PAGE);check(len(b)==PAGE);buf.append(b)
  return b''.join(buf)
def trial(l,k,v,q):
 blob=seal(k[4:516],v[4:516])
 hot=lambda x:np.vstack((x[:4],x[516:]))
 refs=[ref(k.astype(float),v.astype(float),x.astype(float)) for x in q]
 with tempfile.TemporaryFile() as f:
  f.write(blob);f.flush()
  for t in [.05,.10,.15]:
   for pol,cap in [('plain','spectral'),('plain','clip'),('adjust','clip'),('adjust','spectral')]:
    reader=Trace(f);st=Store(reader)
    out,s,stage,shrink=route(st,hot(k),hot(v),q,t,pol,cap)
    err=exact_err(out,refs,t)
    check(len(reader.seen)==11+s.sum())
    yield [l,len(q),t,pol,cap,*s,stage,shrink,len(reader.seen),round(err,10)]
if __name__=='__main__':
 with open('decisions.csv','w') as f:
  w=csv.writer(f);w.writerow('label heads t policy cap a b c d refinements adjustments blocks max_error'.split())
  for row in samples():w.writerows(trial(*row))
