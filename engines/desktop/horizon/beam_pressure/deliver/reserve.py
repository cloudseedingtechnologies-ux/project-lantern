"""Exhaustive shape dispatch and coarse group arithmetic reserve audit."""
from pathlib import Path
import sys,json,operator,hashlib
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirror import r,beam,plan,check,CAP,spec,digest
def shapes():
    actions={'LtE':operator.le,'Add':operator.add,'Sub':operator.sub,'Mult':operator.mul}
    def op(k,x,y):return actions[k](x,y)
    stats=Counter();upper=Counter();budgets=Counter()
    probe=Counter();h=hashlib.sha256()
    for count in range(2,6):
        for j in range(1,1025):
            for p in range(1,j+1):
                f,c,s=r.choose(op,j,p,count)
                check((f,c,s)==plan(j,p,count),'dispatch')
                prefix=7*j-5*p+204
                limit=prefix
                if 105 in f:limit+=(4+3*count)*p+264+331
                if 348 in f:limit+=(9+3*count)*p+520+331
                if 816 in f:limit+=(2+6*count)*p+578*count+1368+4+800
                if c:limit+=20*p
                check(limit<=s<=CAP,('reserve',f,c,s,j,p,count,limit))
                key=('/'.join(map(str,f)))+('+' if c else '')
                stats[key]+=1
                upper[key]=max(upper[key],s);budgets[key]=max(budgets[key],limit)
                if f==(105,):
                    q=prefix+20*p+516+129+4+331+320
                    check(q<=CAP,'pressure')
                    probe[count]=max(probe[count],q)
                h.update(bytes((count,len(f),f[-1]//10,int(c)))+s.to_bytes(2,'little'))
    return dict(counts=stats,reserve=upper,computed=budgets,narrow=probe,trace=h.hexdigest())
def folded():
    # Check all fine/coarse combinations against an unsplit Q816 calculation.
    # Include negative signed low limbs, first-hit suppression and mixed blocks.
    table,report=beam.build()
    q=[int.from_bytes(table[i*83:(i+1)*83]+table[273*83+i*20:273*83+(i+1)*20],'little')for i in range(273)]
    peak=Counter();h=hashlib.sha256();samples=0
    def column(bins):
        nonlocal samples
        samples+=1
        m=r.Meter(1000000);lookup=beam.Factors(table,m)
        t,hits,b=beam.grouped(m.op,bins,lookup,list(range(5)))
        H={}
        for s,z in bins:
            a,i=divmod(s,256)
            row=H.setdefault(a,[0]*5)
            for k,v in enumerate(z):row[k]+=q[i]*v
        v=tuple(sum((arr[k]*q[a+264])//(1<<816) for a,arr in H.items())for k in range(5))
        flags=tuple(any(z[j]!=0 for _,z in bins)for j in range(1,5))
        check(t==v and hits==flags and b==len(H),'folded')
        check(m.credits<=32*len(bins)+34*5*b+4*lookup.count+4,'price')
        for k,y in (('width',m.width),('mult',m.mul_width),('blocks',b),('reads',lookup.count)):
            peak[k]=max(peak[k],y)
        h.update(str(v).encode()+b'\n')
    for s in range(-2048,2049):
        column([(s,(2048,-262144,262144,0,(-1)**s if s>=0 else -1))])
    for offset in range(8):
        bins=[]
        for j in range(1024):
            s=(j*357+offset*257)%4097-2048
            bins.append((s,(2,256 if j%3 else -256,-256,0 if j<1023 else 1,0)))
        column(bins)
    return dict(samples=samples,peak=peak,trace=h.hexdigest(),rom=report['digest'])
if __name__=='__main__':print(json.dumps(dict(shape=shapes(),folded=folded()),indent=2,sort_keys=True))
