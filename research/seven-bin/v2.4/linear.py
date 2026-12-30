"""Continuum bound for affine attention and a constant-state streaming implementation."""
import sys,json,math,hashlib
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wide import W,pack,unpack,Quadratic,need,dot,rows,qs,encode,cast,rank
def proof():
    # exact: e^x vs the linearly interpolated degree-30 values, rounding outwards at the mesh ends
    slabs=json.loads(Path(__file__).with_name('slabs3.json').read_text())
    J=512;U=2**26;T=2**15;H=50000*J*T*2**48
    need(H*32<math.factorial(31)*31,'tail')
    lens=[]
    for i in range(-J,J+1):
        b=y=p=1
        for n in range(1,31):y*=i;b*=J*n;p=p*J*n+y
        lo=H*p//b-1-(-(-3*H//(8*J*J)));hi=H*p//b+2
        g=(50000*J+38309*i)*2**48
        need(28672*g<=lo<=hi<=53248*g,'ratio')
        lens.append((g,lo,hi))
    prev=28672;gap=None;checks=0
    for L,R,z,p in slabs:
        need(L==prev and L<R and z>0 and all(type(n)==int for n in (L,R,z,p)),'interval')
        prev=R
        # z/U*w^2 + U/(4z) <= 609/2000 * t*g + p/U*w where w=f-t*g
        a=4*z*z*2000;b=4*z*p*H*2000;c=4*z*U*H*609;d=H*H*U*U*2000
        for t in (L,R):
            for g,lo,hi in lens:
                v=t*g;h=c*v-d
                w=lo-v;r=hi-v
                margin=h+min(w*(b-a*w),r*(b-a*r))
                need(margin>=0,'upper')
                gap=margin if gap==None else min(gap,margin)
                checks+=2
    need(prev==53248,'coverage')
    def expI(x):
        p=sum(x**k/math.factorial(k) for k in range(31))
        return p-F(1,H),p+F(1,H)
    values=[]
    s=F(95773,125000)
    for x,y,q in [(F(-1),F(-7,64),F(109,125)),(F(1),F(-15,32),F(14,125))]:
        l,h=expI(x);ll,hh=expI(y)
        g=1+s*x;j=1+s*y
        need(l*j>hh*g,'lower sign')
        r=q*(1-q)*(l*j-hh*g)**2/((q*h+(1-q)*hh)*(q*g+(1-q)*j))**2
        need(r>F(30443,100000)**2,'affine lower')
        values.append(math.isqrt((r*10**18)//1))
    need(expI(F(1))[1]<F(11,4) and F(11,8)-F(2,11)<F(6,5),'mean')
    e=F(609,2000)/(F(22,5)-F(6,5))
    eta=e+(1+e)/256+F(1,2**30)
    need(eta<F(1,10),'tolerance')
    return dict(vertices=checks,slabs=len(slabs),gap_scaled=gap,mesh_intervals=J*2,lower_floor_1e9=values,lower='30443/100000',upper='609/2000',relative_cap=str(eta),slope='38309/50000')
class Affine(Quadratic):
    def __init__(self):self.B=[0]*65;self.T=[0]*64;self.n=0
    def append(self,k,v):
        need(self.n<65536 and len(k)==len(v)==64 and all(type(t)==int for t in k+v) and abs(k[0])<=60 and sum(map(abs,k[1:]))<=4 and max(map(abs,v))<=16,'domain')
        self.n+=1
        z=pack(v)<<(k[0]+60)
        w=(z<<W)+(1<<(k[0]+60))
        self.B[0]+=w
        for i,t in enumerate(k):
            if t:self.B[1+i]+=t*w
        for i,t in enumerate(v):self.T[i]+=z*t
    def seal(self):
        d=super().seal()
        d['margin']=25*d['center_sq_units']-484*min(d['caps'])
        d['uniform']=d['margin']>=0 and d['uniform']
        return d
    def ask(self,q):
        need(len(q)==64 and all(type(x)==int for x in q) and 60*abs(q[0])+4*max(map(abs,q[1:]))<=64,'query region')
        D,*N=unpack(50000*64*self.B[0]+38309*dot(q,self.B[1:]),65)
        need(D>0,'mass')
        return tuple(cast(x,16*D) for x in N)
def run(path):
    receipt=proof()
    a=Affine();pre=[];sha=hashlib.sha256()
    for i,(k,v) in enumerate(rows(),1):
        sha.update(bytes(x+64 for x in k+v))
        a.append(k,v)
        if i in (1024,4096,16384,32768,65536):
            obj=a.seal()
            need(obj['uniform'],'screen')
            obj['words']=[encode(a.ask(q)) for q in qs()];pre.append(obj)
            print(i,obj['ratio_floor_1e6'],flush=True)
    ans=dict(prefixes=pre,affine_proof=receipt,queries=list(qs()),count_moments=65,signed_lane_bits=W,stream_sha256=sha.hexdigest(),summary_bytes=65*65*24,scatter_scratch_bytes=64*64*24,dense_bf16_bytes=65536*128*2)
    with path.open('x') as f:json.dump(ans,f,sort_keys=True,indent=1);f.write('\n')
if __name__=='__main__':run(Path(sys.argv[1]))
