from packet import *
from inputs import *
def main():
 n=0;size=[]
 for l,k,v,q in samples():
  k=k[4:516];v=v[4:516]
  blob=seal(k,v)
  def reader(i,n):return blob[i*PAGE:(i+n)*PAGE]
  store=Store(reader)
  check(raw(k).tobytes()==raw(store.k).tobytes())
  for p in range(4):
   for i in range(4):
    a=store.get(p,i);x=v[p*128:p*128+128]
    if i==3:check(np.array_equal(a,raw(x)))
    else:check((caps((scaled(x)<<15)-a)<=store.meta[p][-1][i]).all())
   size.append(store.meta[p][4]);n+=1
 print('pages',n,'correction range',min(size),max(size))
if __name__=='__main__':main()
