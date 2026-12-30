from test3 import *
from replay66 import *
size_t=c.c_uint
l3.timing66.argtypes=[size_t,ptr,size_t,ptr,c.c_int]
l3.timing66.restype=c.c_double
rows=[]
for label,k,v,q in samples():
 x=old.raw(k[4:516]);side=seal(k,v)[0];p=pack3(x)
 blocks=(len(p)+20+len(side)+4095)//4096
 check(blocks==12)
 b=(x.tobytes(),p,encode_keys(x));z=np.empty_like(x)
 for j in range(6):
  for mode in ((0,1,2) if j%2==0 else (2,1,0)):
   args=b[mode];reps=(128,64,1)[mode]
   t=l3.timing66(mode,args,len(args),z.ctypes.data,reps)
   check(t>0 and np.array_equal(z,x))
   rows.append((label,j,mode,len(args),blocks,t))
with open("bench66.csv","w") as f:
 w=csv.writer(f);w.writerow("label round mode key_bytes palette_blocks us".split());w.writerows(rows)
for m in range(3):
 t=[r[-1] for r in rows if r[2]==m]
 print(("raw","palette","arithmetic")[m],len(t),np.percentile(t,[50,95]))
