"""Development-only instrumentation of V66 reader. Calls native binary as parity oracle."""
from native_test import *
from pathlib import Path
import subprocess,statistics,random
def compile_meter():
 s=Path('native.cpp').read_text()
 def replace(a,b):
  nonlocal s
  check(s.count(a)==1)
  s=s.replace(a,b)
 replace('namespace lantern{','''namespace lantern{
 using clk=std::chrono::steady_clock;
 static thread_local uint64_t counters[8];
 static thread_local clk::time_point last;
 inline void tick(unsigned phase){
 auto t=clk::now();
 counters[phase]+=std::chrono::duration_cast<std::chrono::nanoseconds>(t-last).count();last=t;
 }
 extern "C" void phases66(uint64_t*t){std::copy(counters,counters+8,t);}
 ''')
 replace('guard(mode==1||mode==2);','std::fill(counters,counters+8,0);last=clk::now();guard(mode==1||mode==2);')
 for i,a in enumerate(['T k[32768];','Page p[4];','I mx=*std::max_element','guard(low>0&&hi>=low);','U cost(const unsigned*','for(int round=0;','bool accepted=true;','if(accepted){']):
  if i==4:
   replace('v[j]+=I(sums[i])*p[i].mean[j];\n  }','v[j]+=I(sums[i])*p[i].mean[j];\n  }tick(4);')
  else:replace(a,'tick('+str(i)+');'+a)
 Path('instrumented.cpp').write_text(s)
 subprocess.run('g++ -Wall -Wextra -Werror -O3 -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared instrumented.cpp rans.cpp palette3.cpp -lgmpxx -lgmp -lz -o phase.so'.split(),check=True)
def main():
 compile_meter()
 lib=c.CDLL('./phase.so')
 fn=lib.gate66;fn.argtypes=test.argtypes;times=np.empty(8,'u8');lib.phases66.argtypes=[ptr]
 cases=[]
 for l,k,v,q in samples():
  arr=args(k,v,q);hk,hv,x,y,tr=arr
  for m in [1,2]:
   b=seal(k[4:516],v[4:516],m);check(call(b,m,arr,10)==0 and tr[4]==0)
   a=(b,len(b),m,hk.ctypes.data,hv.ctypes.data,len(hk),x.ctypes.data,len(q),10,y.ctypes.data,tr.ctypes.data)
   cases.append((l,m,len(q),a,(hk,hv,x,y,tr),y.copy(),tr.copy()))
 with open('phase.csv','w') as f:
  w=csv.writer(f);w.writerow('group mode heads rep header decode scores exp_hot bounds plan value accept'.split())
  rng=random.Random(6611)
  for rep in range(13):
   rng.shuffle(cases)
   for l,m,h,a,owner,expected,report in cases:
    check(fn(*a)==0);lib.phases66(times.ctypes.data)
    check(np.array_equal(owner[-2],expected) and np.array_equal(owner[-1],report))
    if rep:w.writerow([l,m,h,rep,*times])
 for h in ['1','3']:
  for m in ['1','2']:
   t=[list(map(int,v[4:])) for v in list(csv.reader(open('phase.csv')))[1:] if v[2]==h and v[1]==m]
   print(h,m,len(t),np.round(np.median(t,axis=0)/1000,2).tolist())
if __name__=='__main__':main()
