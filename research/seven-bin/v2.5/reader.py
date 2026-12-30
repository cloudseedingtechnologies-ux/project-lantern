"""A compressed finite-horizon streaming reader. Unpackable signed int32 feature matrices.
No controller decisions or gates use future block records. Offline proofs are separate."""
import sys,json,hashlib,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
from warm import Head,solve,SWITCH,MAX,TH
def certify(m,U,T,lost):
    if m<=0:return None
    g=gram(m,U,T);B=square(square(g));H=sum(map(normsq,B))
    u=normsq(U)
    # Sufficient root-free mask with worst bound < 9.805 percent. Fail closed.
    # The tighter calculation below is a separate diagnostic.
    if 21**16*H>5**16*u**8 or u<(48*m)**2 or lost>1024*m:
        return None
    # K <= 100 is deliberate saturation of a lower bound.
    low=0;high=100000001
    while low+1<high:
        mid=(low+high)//2
        if mid**16*H<=(u*10**12)**8:low=mid
        else:high=mid
    c=dn(Q(u,(16*m)**2),10**6)
    loss=-(-(lost<<40)//(m*A))
    return lim(Q(low,10**6),Q(c,10**6),Q(loss,1<<40))
class Slice:
    def __init__(self):
        self.rows=[0]*65;self.scatter=[0]*64
        self.count=self.mass=self.lost=0
    def put(self,k,v):
        p=60-k[0]
        if p>14:
            self.lost+=1<<max(0,38-p)
            need(self.lost<1<<40,'tail')
            return
        w=1<<(14-p)
        # |V|<=16, |j-60|<=14. Guard before append and every packed operation.
        need((self.mass+w)*256<2**31,'int32 guard')
        self.mass+=w
        self.count+=1
        q=pack(v)*w
        z=(q<<64)+w
        self.rows[0]+=z
        self.rows[1]-=p*z
        for i in range(1,64):
            if k[i]:self.rows[i+1]+=k[i]*z
        for i,x in enumerate(v):self.scatter[i]+=x*q
    def export(self):
        rows=[unpack(t,65) for t in self.rows]
        T=[unpack(t,64) for t in self.scatter]
        need(rows[0][0]==self.mass and T==list(map(list,zip(*T))),'symmetry')
        data=[x for row in rows for x in row]+[x for i,row in enumerate(T) for x in row[:i+1]]
        need(len(data)==6305 and max(map(abs,data))<1<<31,'lanes')
        return struct.pack('<6305iQ',*data,self.lost)
class Stream:
    def __init__(self):
        self.bins=[Slice() for _ in range(5)]
        self.heads=[Head(l) for l in LS];self.high=[];self.n=0;self.ok=True
    def append(self,k,v):
        try:
            check(k,v)
            need(self.ok and self.n<N,'horizon')
            self.n+=1
            if self.n<SWITCH:
                if k[0]>=TH:self.high.append((tuple(k),tuple(v)))
                if len(self.high)>MAX:
                    self.heads=[];self.high=[]
                for h in self.heads:h.update(k,v)
            if self.n==SWITCH:self.heads=[];self.high=[]
            self.bins[sum(k[1:])//2+2].put(k,v)
        except (ArithmeticError,ValueError,TypeError):
            self.ok=False;raise
    def seal(self,L):
        need(self.ok and type(L)==int and L in LS,'unavailable')
        if self.n<SWITCH:
            ub=self.heads[L+2].screen() if self.heads else None
            return ub,None
        r=[0]*65;T=[0]*64;lost=0
        for h,a in enumerate(self.bins,-2):
            s=L*h+2*abs(L)
            for i,x in enumerate(a.rows):r[i]+=x<<s
            for i,x in enumerate(a.scatter):T[i]+=x<<s
            lost+=a.lost<<s
        r[1]+=60*r[0]
        m,*U=unpack(r[0],65)
        bound=certify(m,U,T,lost)
        return bound,r
    def batch(self,L,Rlist):
        bound,mat=self.seal(L)
        if bound==None or bound>10**8:return None,[]
        z=[solve(self.high,L,v) if self.n<SWITCH else query(mat,v) for v in Rlist]
        return bound,z
def once(seed,out):
    s=Stream();snaps=[]
    for n,(k,v) in enumerate(rows(seed,max(CASES[seed])),1):
        s.append(k,v)
        if n not in CASES[seed]:continue
        data=b''.join(bb.export() for bb in s.bins)
        need(len(data)==126140,'format')
        snap=dict(seed=seed,n=n,summary_sha256=hashlib.sha256(data).hexdigest(),
            masses=[a.mass for a in s.bins],retained=sum(a.count for a in s.bins),
            early_rows=len(s.high),seals=[])
        for L in LS:
            bound,z=s.batch(L,RS)
            need(len(z)==len(RS),'no certificate')
            snap['seals'].append(bound)
            for r,x in zip(RS,z):
                rec=dict(seed=seed,n=n,L=L,R=r,z=x,upper_ppb=bound)
                out.write(json.dumps(rec,separators=(',',':'))+'\n')
        snaps.append(snap)
        print(seed,n,max(snap['masses']),max(snap['seals']),flush=True)
    return snaps
def controls():
    # Include persistent poison on invalid input and saturating guards.
    cases=0
    for kind in range(4):
        s=Stream();k=[0,1,1,1,1]+[0]*59;v=[0]*64
        if kind==0:v[63]=17
        if kind==1:k[0]=61
        if kind==2:s.n=N
        if kind==3:s.bins[4].mass=(1<<23)-1;k[0]=60
        try:s.append(k,v)
        except ArithmeticError:need(not s.ok,'poison');cases+=1
        else:raise ArithmeticError('bad append accepted')
    s=Stream()
    for l in LS:need(s.batch(l,RS)==(None,[]),'no mass');cases+=1
    k=[48,1,1,1,1]+[0]*59
    for _ in range(513):s.append(k,[0]*64)
    need(s.batch(0,RS)==(None,[]),'buffer cap');cases+=1
    try:query([0]*65,(2,)+(0,)*63)
    except ArithmeticError:cases+=1
    else:raise ArithmeticError('outside')
    # At the horizon, exact opposing pairs have zero mean; general screen must decline.
    s=Stream()
    for i in range(4096):s.append(k,[1-2*(i%2)]*64)
    need(s.batch(0,RS)==(None,[]),'center');cases+=1
    return cases
def main(d):
    d.mkdir(exist_ok=False);ss=[]
    with (d/'delivered.jsonl').open('x') as out:
        for seed in CASES:ss.extend(once(seed,out))
    with (d/'states.json').open('x') as f:json.dump(dict(controls=controls(),snapshots=ss),f,sort_keys=True,indent=1);f.write('\n')
if __name__=='__main__':main(Path(sys.argv[1]))
