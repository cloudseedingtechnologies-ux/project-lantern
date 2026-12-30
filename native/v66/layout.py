"""Offline I/O model from actual prefix requests. Rounds valued in 4 KiB block times."""
import csv
from itertools import product
from collections import namedtuple
from functools import lru_cache
from inputs import samples
from gate import *
from pathlib import Path
def histories():
 with open('demand.csv','w') as f:
  wr=csv.writer(f);wr.writerow(['label','t','demands'])
  for l,k,v,q in samples():
   b=seal(k[4:516],v[4:516])
   for t in [5,10,15]:
    requests=[]
    class Record(Store):
     def get(self,i,j):
      check(i==len(requests)%4);requests.append(int(j))
      return super().get(i,j)
    st=Record(lambda i,n:b[4096*i:4096*(i+n)])
    hot=lambda x:np.vstack((x[:4],x[516:]))
    z,s,r,a=route(st,hot(k),hot(v),q,t/100)
    u=[requests[j:j+4] for j in range(0,len(requests),4)]
    check(len(u)==r+1 and all(a<=b for x,y in zip(u,u[1:]) for a,b in zip(x,y)))
    wr.writerow([l,t,' '.join(''.join(map(str,x)) for x in u)])
def read_history():
 return [(r['label'],int(r['t']),tuple(tuple(map(int,x)) for x in r['demands'].split())) for r in csv.DictReader(open('demand.csv'))]
def cover(s,v):return all(x>=y for x,y in zip(s,v))
def bill(order,pf,rows):
 # Stable, progressive layout. Each page's j-th appearance means its j-th value block.
 check(len(order)==12 and all(order.count(i)==3 for i in range(4)))
 pos=[[0] for i in range(4)]
 for k,i in enumerate(order):pos[i].append(k+1)
 blocks=calls=0
 for _,_,stages in rows:
  done=pf;calls+=1
  for s in stages:
   x=max(pos[i][v] for i,v in enumerate(s))
   if x>done:calls+=1;done=x
  blocks+=11+done
 return blocks,calls
def policy(rows,lat):
 # For each state, reaching the final target ends all reads. Starting the next
 # extension from a state incurs one request for each first uncovered next target.
 # Charge an extension at the *last* step before its target is met.
 @lru_cache(None)
 def dp(s):
  if sum(s)==12:return 0,()
  openrows=[r for r in rows if not cover(s,r[-1][-1])]
  moves=[]
  for i in (3,2,1,0):
   if s[i]==3:continue
   nxt=s[:i]+(s[i]+1,)+s[i+1:]
   # Each distinct required prefix length above the prefetched length starts a transfer.
   k=sum(any(cover(nxt,d) and not cover(s,d) for d in r[-1]) for r in openrows)
   cost,tail=dp(nxt)
   moves.append((cost+len(openrows)+lat*k,(i,)+tail))
  return min(moves,key=lambda x:x[0])
 # Before the first read, all states cost exactly their number of prefetched blocks.
 out=[]
 for s in product(range(4),repeat=4):
  l=sum(s);cost,tail=dp(s)
  plan=tuple(i for i in (3,2,1,0) for j in range(s[i]))+tail
  out.append((cost+(11+l+lat)*len(rows),l,plan))
 score,pf,order=min(out,key=lambda x:x[:2])
 a,b=bill(order,pf,rows);check(a+lat*b==score)
 return order,pf
def run():
 rows=read_history();base=(3,2,1,0)*3
 lookup={(x[0],x[1]):x for x in rows}
 seen=0
 for rr in csv.DictReader(open('transport.csv')):
  r=lookup[rr['label'],int(rr['t'])]
  b,c=bill(base,int(rr['prefetch']),[r])
  check(b+int(rr['mode'])-1==int(rr['charged']) and c==int(rr['requests']));seen+=1
 print('charge matches',seen)
 with open('layout.csv','w') as f:
  wr=csv.writer(f);wr.writerow('latency_blocks policy test_source prefetch order blocks calls total'.split())
  for lag in (0,1,2,4,8,16,32):
   sums={}
   for source in ('379','384'):
    a=[r for r in rows if not r[0].startswith(source)]
    b=[r for r in rows if r[0].startswith(source)]
    for tag,(order,pf) in [('prefix0',(base,0)),('prefix5',(base,5)),('prefix8',(base,8)),('source_split',policy(a,lag)),('in_sample',policy(b,lag))]:
     u,v=bill(order,pf,b);total=u+lag*v
     wr.writerow([lag,tag,source,pf,''.join(map(str,order)),u,v,total])
     d=sums.setdefault(tag,[0,0,0]);d[0]+=u;d[1]+=v;d[2]+=total
   print('request price',lag,sums)
if __name__=='__main__':
 histories()
 run()
