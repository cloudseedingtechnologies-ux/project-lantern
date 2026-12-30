"""Post-draw sensitivity. These CPU-derived tariffs are not actual device deadlines."""
from pathlib import Path
from fractions import Fraction as F
from statistics import median
import sys,struct,hashlib,math
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from common import *
def observations():
    samples=read('results/cpu.csv')
    need(len(samples)==208,'sample count')
    key=set();times={};signs={}
    for a in samples:
        k=(a['phase'],a['panel'],a['rep'])
        pair=(k,a['arm'])
        need(pair not in key and signs.setdefault(k,a['fingerprint'])==a['fingerprint'],'samples')
        key.add(pair)
        name=k[0]+'_'+a['arm']
        for kind in ('cpu_ns','wall_ns'):
            times.setdefault(name+'_'+kind,[]).append(F(int(a[kind]),int(a['n'])))
    res={}
    for k,x in times.items():
        need(len(x)==(8 if k.startswith('loop')else 48),'balance')
        res[k]=float(median(x))
    slow=1+math.ceil(median(times['loop_v35clean_cpu_ns'])/1000)
    fast=1+math.ceil(median(times['loop_rapid_cpu_ns'])/1000)
    # Dispatch one tick in both. Add one further guard tick.
    need(12<=fast<fast+1<=slow,'calibration')
    res.update(slow=slow,fast=fast,guard=fast+1)
    dump('prices.json',res)
    return slow,fast
def trial(b,p,ev,timing,slow,fast):
    # Unit is a virtual microsecond in this sensitivity only. 'b' is packet bytes.
    start=3+(b+127)//64;old=direct=guard=start
    counts=[0]*3;late=0;change=[0]*4;prior=0;mx=0
    h=hashlib.sha256()
    signed=source(p)[3];eligible=0
    # Only timing and previous ledgers are used for the arithmetic policy.
    # Truth annotation follows the reservation, separate from scheduling.
    for i,(t,x)in enumerate(ev):
        a=t+1;end=t+2048
        u=max(old,a)+slow;v=max(direct,a)+fast;j=max(guard,a)+fast+1
        take0=u<=end;take1=v<=end
        if take0:old=u
        if take1:direct=v
        take2=j<=min(old,end)
        if take2:guard=j;mx=max(mx,j-t)
        need(guard<=old and (not take0 or take2),'induction')
        yes=signed[x][0]=='YES';eligible+=int(yes)
        for l,f in enumerate((take0,take1,take2)):counts[l]+=int(f and yes)
        change[0]+=int(yes and take0 and not take1)
        change[1]+=int(yes and take2 and not take0)
        change[2]+=int(not yes and take0)
        change[3]+=int(not yes and take2)
        h.update(struct.pack('>IB',i,take0+2*take1+4*take2))
    need(counts[0]+change[1]==counts[2],'difference')
    cap=math.ceil(2048/fast)+1
    # One 32-bit per entry including 12-bit address and modular ready time.
    mem=b+1216+4*cap+8
    need(mem<=10624,'memory')
    return dict(panel=p,arrival=timing,n=len(ev),eligible=eligible,old_price=slow,
      direct_price=fast,protected_price=fast+1,old=counts[0],direct=counts[1],direct_lost=change[0],
      protected=counts[2],gained=change[1],lost=0,previous_excluded=change[2],now_excluded=change[3],
      not_delivered=eligible-counts[2],max_delay=mx,bytes=mem,decisions=h.hexdigest())
def main():
    slow,fast=observations();lines=[]
    for p in D['OLD']+D['NEW']:
        b=len(source(p)[0])
        if p in D['OLD']:
            for t in ('regular','fast','flood','hot'):
                lines.append(trial(b,p,D['trace'](p,t),t,slow,fast))
        else:
            order=D['order'](p)[:36864]
            for gap in (2,4,8,12,16,20,24,32,48,64):
                lines.append(trial(b,p,[(gap*i,x)for i,x in enumerate(order)],gap,slow,fast))
    print(slow,fast,fast+1,len(lines))
    tab('guarded.csv',lines)
if __name__=='__main__':main()
