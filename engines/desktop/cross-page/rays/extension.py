"""Exceptional one-dimensional projections for grouped 2D softmax.

Only the unlabeled physical rows reach the sealer. Query access is virtualized over physical
512 B records. Special numerator lists share one higher precision mass prefix.
"""
from pathlib import Path
from math import gcd
import sys
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'weave')]
import run_all as w
from run_all import s,r,c,need,reader,clock,digest
from sealer import a
TABLE=c.bank.RAYS
SLOTS=(0,8,5,3,2,2,1,1)
POLICIES=('Project','Relift')
def roots(P):
    # Only directions where every channel of the first visible order can vanish.
    # One nonzero scalar homogeneous part suffices to restrict the search.
    from factors import first
    F=first(P)
    if not F or len(F)==1:return ()
    d=len(F)-1
    return tuple(i for i,(u,v)in enumerate(TABLE)if not sum(q*u**(d-j)*v**j for j,q in enumerate(F)))
def projected(P,p):
    u,v=p
    values={};anchor={}
    for (x,y),z in P.items():
        k=u*x+v*y
        a.add(values,k,z)
        anchor[k]=min(anchor.get(k,(x,y)),(x,y))
    return values,{anchor[k]:z for k,z in values.items()}
def dual(u,v,g,limit):
    return sorted(((x,y) for x in range(-limit,limit+1)for y in range(-limit,limit+1)if u*x+v*y==g),
                  key=lambda p:(abs(p[0])+abs(p[1]),p))
def line(values,p):
    if len(values)<5 or len(values)>257:return
    u,v=p;start=min(values);stop=max(values)
    g=gcd(*(k-start for k in values))
    n=(stop-start)//g
    if n>256:return
    for dx,dy in dual(u,v,g,256//n):
        xl,xh=-128-min(dx*n,0),128-max(dx*n,0)
        yl,yh=-128-min(dy*n,0),128-max(dy*n,0)
        for x in range(xl,xh+1):
            y=(start-u*x)//v if v else yl
            if u*x+v*y==start and yl<=y<=yh:
                return {(x+dx*((k-start)//g),y+dy*((k-start)//g)):z for k,z in values.items()}
def plan(raw,base,mode):
    need(mode in POLICIES,'extension')
    if base[0]!=3:return {},0
    P=c.nz(reader.table(raw)[0])
    zero=int.from_bytes(base[4:24],'little')
    dirs=tuple(h for h in roots(P)if not (zero>>h)&1)
    if not dirs:return {},0
    candidates=[]
    for h in dirs:
        pairs,body=projected(P,TABLE[h])
        need(len(body)>0,'zero index')
        packs=[((),body)]
        if mode=='Relift':
            B=line(pairs,TABLE[h])
            if B:
                opt,_=w.w.compact([B])
                if opt and r.allowed(opt)and (r.cost_bound(opt)<r.cost_bound(packs)or not r.allowed(packs)):
                    packs=opt
        if not r.allowed(packs):continue
        width=(r.total_size(packs)-r.size(22)+511)//512
        if width<=8:
            candidates.append((width,r.cost_bound(packs),h,packs))
    candidates.sort()
    keep=max((n for n in range(1,min(7,len(candidates))+1)if candidates[n-1][0]<=SLOTS[n]),default=0)
    return {h:packs for width,cost,h,packs in candidates[:keep]},len(dirs)
def build(raw,t):
    base,k=w.build(raw,'Subspace')
    selected,scanned=plan(raw,base,t)
    k.update(candidates=scanned,stored=len(selected),rays=' '.join(map(str,selected)),extra_bytes=0,terms_alt=0,factors_alt=0)
    if not selected:return base,k
    need(base[0]==3 and not any(base[72:80])and not any(base[7680:]),'layout')
    u=bytearray(base);n=len(selected);span=SLOTS[n]
    u[72]=n;u[73:73+n]=bytes(selected)
    for j,(q,packs)in enumerate(selected.items()):
        data=r.compound(packs)
        head=bytes([4,len(packs)])+r.enc(32+len(data),2,False)+base[4:24]+bytes(8)
        pos=7680+j*span*512
        need(len(data)+32<=span*512 and pos+span*512<=25*512,'record')
        u[pos:pos+32+len(data)]=head+data
        k['extra_bytes']+=32+len(data)
        k['terms_alt']+=sum(len(x)for _,x in packs)
        k['factors_alt']+=sum(len(g)for g,_ in packs)
    D=r.mass_fields(reader.table(raw)[0])
    u[25*512:25*512+len(D)]=D;k['extra_bytes']+=len(D)
    return bytes(u),k
class Window:
    """The only way a running query accesses sealed storage. Record numbers are one-based."""
    def __init__(self,tree):
        self.tree=tree
        self.seen={}
        self.address=None
        self.cut=None
    def slot(self,k):
        if k not in self.seen:
            need(1<=k<=31 and len(self.seen)<15,'visits')
            self.seen[k]=self.tree[(k-1)*512:k*512]
        return self.seen[k]
    def __len__(self):return 15872
    def __getitem__(self,request):
        if request==0:return self.slot(1 if self.address is None else self.address)[0]
        n=request.start
        need(request.stop==n+512 and n%512==0 and n<7680,'slot')
        if self.address is None:return self.slot(n//512+1)
        def at(off,size):
            z=b''
            while size:
                if off<self.cut:
                    start=self.address
                    step=off;count=min(size,self.cut-off,512-step%512)
                elif off<self.cut+2610:
                    start=26;step=off-self.cut;count=min(size,512-step%512,2610-step)
                else:return z+bytes(size)
                value=self.slot(start+step//512)
                z+=value[step%512:step%512+count]
                off+=count;size-=count
            return z
        return at(n,512)
def read(tree,buf,q,cap=24576,stats=True):
    need(len(tree)==15872 and len(buf)==69649 and type(cap)is int and 0<=cap<=24576,'record')
    need(type(q)is tuple and q in c.bank.ALL and all(type(z)is int for z in q),'arguments')
    view=Window(tree);head=view.slot(1)
    meter=c.Ticket(cap,buf)
    try:
        if meter.op('Eq',head[0],3)and meter.op('Gt',head[72],0):
            ray=meter.lookup('ray',*q)
            for ix,label in enumerate(head[73:73+head[72]]):
                if meter.op('Eq',ray,label):
                    view.address=16+ix*SLOTS[head[72]]
                    view.cut=int.from_bytes(view.slot(view.address)[2:4],'little')
                    break
    except c.meter.Halt:
        return dict(status='HOLD',outcome='HOLD',words=(),negative=None,reason='budget',visits=[1],
              virtual=[],redirect=None,opens=[],attempts=0,credits=meter.cost,units=meter.t,denied=meter.denied,
              trace=[],rom_bytes=meter.traffic,mult=meter.mult,peak=meter.peak)
    z=r.read('Early',view,buf,q,cap-meter.cost,stats)
    for a,n in meter.t.items():z['units'][a]+=n
    z['credits']+=meter.cost;z['rom_bytes']+=meter.traffic
    z['peak']=max(z['peak'],meter.peak)
    for g in z['trace']:g['cost']+=meter.cost
    if z['negative']is not None:z['negative']['cost']+=meter.cost
    z['virtual']=z['visits'];z['visits']=list(view.seen);z['redirect']=view.address
    need(z['credits']==sum(c.meter.PRICE[a]*x for a,x in z['units'].items())<=cap,'dispatch arithmetic')
    return z
def judge(z,ref):
    v=z['visits']
    need(1<=len(v)==len(set(v))<=15 and min(v)==1 and max(v)<=31,'physical reads')
    return s.judge(dict(z,visits=list(range(1,1+len(v)))),ref)
def sample():
    buf=c.make();gen,key=w.matrix('transfer')
    for n,fam,rows,qs in gen.generate(key):
        raw=reader.pack(rows)
        for tag in POLICIES:
            imp,m=build(raw,tag)
            print(n,tag,m['route'],m['candidates'],m['stored'],m['terms_alt'],m['factors_alt'],end=' ')
            for q in qs:
                z=read(imp,buf,q)
                res=judge(z,s.oracle.reference(rows,q))
                print(res['verdict'][0],z['credits'],len(z['visits']),end=' ')
            print(flush=True)
        if fam=='subnormal':break
if __name__=='__main__':sample()
