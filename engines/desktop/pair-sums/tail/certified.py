"""Scale-one BF16 dense attention. Input arrays hold raw BF16 words as np.uint16.
No transcendental or floating arithmetic participates in the checked path.
"""
import os
for _name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[_name]='1'
import hashlib
import numpy as np

D=64
NMAX=32772
S=1<<31                # weight scale
GRID=24                 # spacing 2^-24 on [0,32)
CAP=32<<GRID
DIGIT=15                # signed 15-bit magnitude per value limb
UNIT=1<<133             # one lattice unit = 2^-133


def require(ok,why):
    if not ok:raise ValueError(why)


def ceildiv(x,d):return (x+d-1)//d


def word_value(word):
    """Exact integer lattice value, with signed zeros identified."""
    x=int(word);a=x&32767
    require(0<=x<=65535 and a<32640,'finite word')
    v=a if a<128 else (128+(a&127))<<((a>>7)-1)
    return -v if x>>15 else v


def rounded(x,d):
    """Direct RN-even of x/d lattice units. Canonical exact zero is +0."""
    m=abs(x);s=max(0,(m//d).bit_length()-8)
    q,r=divmod(m,d<<s)
    q+=int(2*r>(d<<s) or (2*r==(d<<s) and q%2))
    z=q+(s<<7)
    require(z<0x7f80,'outside finite output range')
    return z|(0x8000 if x<0 else 0)


def packet(words,shape):
    require(type(words) is np.ndarray and words.dtype==np.uint16 and words.shape==shape,'BF16 packet shape')
    data=words.copy(order='C')
    mag=data & 32767
    top=int(mag.max())
    require(top<0x7f80,'nonfinite BF16')
    lower=int(mag.min())
    if lower==0 and top:lower=int(mag.min(where=mag!=0,initial=0x7fff))
    low=max(0,(lower>>7)-1)
    width=8+max(0,(top>>7)-1)-low
    data.flags.writeable=False
    return data,low,width,hashlib.sha256(data.astype('<u2',copy=False).tobytes()).hexdigest()


_words=np.arange(65536,dtype=np.int64)
_abs=_words&32767
_offsets=np.maximum((_abs>>7)-1,0)
_mant=(_abs&127)+128*(_abs>=128)
_sgn=1-2*(_words>>15)


def integer_lut(offset,bits):
    """One chunk of each signed BF16 magnitude in lattice units."""
    shift=_offsets-offset
    part=((_mant>>np.clip(-shift,0,8))<<np.clip(shift,0,bits))&((1<<bits)-1)
    return _sgn*part


class Tables:
    """Outward exp lookup using exact rational alternating bounds plus squaring."""
    def __init__(self,mode='chunks'):
        require(mode in ('chunks','bits'),'weight mode')
        self.mode=mode
        h=1<<GRID
        a=1<<96
        low=a-a//h+a//(2*h*h)-ceildiv(a,6*h*h*h)
        high=a-a//h+a//(2*h*h)
        powers=[]
        for _ in range(30):
            powers.append((low,high))
            low=low*low//a
            high=ceildiv(high*high,a)
        pieces=[(0,10),(10,10),(20,9)] if mode=='chunks' else [(i,1) for i in range(30)]
        self.parts=[]
        for shift,bits in pieces:
            l,h=powers[shift]
            x=y=a
            down=[];up=[]
            for _ in range((1<<bits)+1):
                down.append(x*S//a)
                up.append(ceildiv(y*S,a))
                x=x*l//a
                y=ceildiv(y*h,a)
            self.parts.append((shift,(1<<bits)-1,np.array(down,np.int64),np.array(up,np.int64)))

    def endpoints(self,g,zero):
        """g = min(floor(true_gap * 2^24), 2^29); zero marks exact maxima."""
        tail=g>=CAP
        low=high=None
        for shift,mask,down,up in self.parts:
            idx=(g>>shift)&mask
            if self.mode=='bits':base=((g+1)>>shift)&mask
            else:base=idx+1 if shift==0 else idx
            if low is None:
                low=down[base];high=up[idx]
            else:
                low=(low*down[base])>>31
                high=(high*up[idx]+S-1)>>31
        low[tail]=0;high[tail]=1
        low[zero]=S;high[zero]=S
        require(np.all((low>=0)&(low<=high)&(high<=S)),'invalid weights')
        return low,high


def margin(N,R,dl,du,candidate):
    """Exact worst quadratic endpoint for the numerator/denominator box."""
    require(len(N)==len(R)==len(candidate)==64 and 0<dl<=du and all(x>=0 for x in R),'certificate shape')
    Z=[word_value(w) for w in candidate]
    z2=sum(z*z for z in Z)
    return min(100*d*d*z2-sum((abs(99*n-100*d*z)+99*r)**2 for n,r,z in zip(N,R,Z))
               for d in (dl,du))


class Sealed:
    """Own a private copy of one complete immutable K/V packet for repeated calls."""
    def __init__(self,k,v,full=False):
        require(type(k) is np.ndarray and k.ndim==2 and 0<len(k)<=NMAX,'row count')
        self.n=len(k)
        self.k,self.ko,self.kw,self.kh=packet(k,(self.n,64))
        self.v,vo,vw,self.vh=packet(v,(self.n,64))
        self.K=integer_lut(self.ko,self.kw)[self.k] if self.kw<=48 else None
        self.peak=[word_value(x) for x in (self.v&32767).max(axis=0)]
        self.vo,self.vw=vo,vw
        vlim=max(self.peak)>>vo
        capacity=((1<<63)-1)//(self.n*max(vlim,1))
        # A single int64 projection is safe after rounding the interval outward.
        shrink=max(0,33-capacity.bit_length())
        one=not full and shrink<=12 and vw<=30
        self.drop=shrink if one else 0
        self.limbs=self.unpack(vw if one else DIGIT)
        if self.K is not None:self.K.flags.writeable=False

    def unpack(self,bits):
        arrays=[]
        for shift in range(self.vo,self.vo+self.vw,bits):
            lut=integer_lut(shift,bits).astype(np.int16 if bits<=15 else np.int32)
            d=lut[self.v]
            if d.any():
                d.flags.writeable=False
                arrays.append((shift,d))
        return arrays

    def scores(self,q,qo,qw):
        if self.K is not None and self.kw+qw<=56:
            # ncoord=64. Strictly <2^62 per signed score, <2^63 per gap.
            v=np.array([word_value(x)>>qo for x in q],np.int64)
            score=self.K@v
            gap=score.max()-score
            shift=self.ko+qo-266+GRID
            if shift>=29:g=np.where(gap>0,CAP,0)
            elif shift>=0:g=np.minimum(gap,CAP>>shift)<<shift
            elif shift<=-63:g=np.zeros(self.n,np.int64)
            else:g=np.minimum(gap>>(-shift),CAP)
            return g,gap==0,score,'i64'
        # Wide cancellation and the complete dynamic range, including subnormals.
        # Integer scalars and bounded row chunks avoid allocating a huge object matrix.
        table=np.array([word_value(x) if (x&32767)<32640 else None for x in range(65536)],dtype=object)
        v=table[q]
        score=[]
        for j in range(0,self.n,512):
            score.extend((table[self.k[j:j+512]]@v).tolist())
        mx=max(score)
        g=np.array([min(CAP,(mx-x)>>(266-GRID)) for x in score],np.int64)
        return g,np.array([x==mx for x in score]),score,'wide'

    def projection(self,limbs,weight,absolute=False):
        out=[0]*64
        for shift,limb in limbs:
            value=np.abs(limb) if absolute else limb
            x=np.einsum('ij,i->j',value,weight,dtype=np.int64,optimize=False)
            out=[y+(int(z)<<shift) for y,z in zip(out,x)]
        return out

    def evaluate(self,q,tables):
        q,qo,qw,qh=packet(q,(64,))
        g,z,score,path=self.scores(q,qo,qw)
        lo,hi=tables.endpoints(g,z)
        if self.drop:
            s=self.drop
            initial=self.prove(qh,path,g,score,lo>>s,(hi+(1<<s)-1)>>s,self.limbs,tables.mode,s)
            if initial['result']=='PASS':return initial
            limbs=self.unpack(DIGIT)
            result=self.prove(qh,path,g,score,lo,hi,limbs,tables.mode,0)
            result['prior_attempt']=initial
        else:
            limbs=self.limbs
            result=self.prove(qh,path,g,score,lo,hi,limbs,tables.mode,0)
        if result['result']=='HOLD' and result['tail']>0:
            # Omit saturated terms from the trial but charge all their mass.
            # e^-g <= 2^-floor(g), including arbitrarily large positive gaps.
            exponent=self.ko+qo if path=='i64' else 0
            top=int(max(score))
            cut=np.nonzero(g==CAP)[0]
            extra=0
            for i in cut:
                delta=top-int(score[i])
                power=delta>>(266-exponent) if exponent<266 else delta<<(exponent-266)
                require(power>=32,'tail classification')
                extra+=1<<(384-min(384,power))
            hi[cut]=0
            refined=self.prove(qh,path,g,score,lo,hi,limbs,tables.mode,0,extra)
            refined['prior_attempt']=result
            result=refined
        return result

    def prove(self,qh,path,g,score,lo,hi,limbs,mode,drop,extra=0):
        w=lo+hi;diff=hi-lo
        dl,du=2*int(lo.sum()),2*int(hi.sum())
        den=int(w.sum())
        n=self.projection(limbs,w)
        cand=[rounded(x,den) for x in n]
        p=31-drop
        if extra:
            scale=1<<(384-p-1)
            n=[x*scale for x in n]
            dl=dl*scale
            du=du*scale+extra
        def emit(r,stage):
            if extra:
                r=[x*scale+extra*v for x,v in zip(r,self.peak)]
                stage='analytic_tail_'+stage
            slack=margin(n,r,dl,du,cand)
            return dict(identity=[qh,self.kh,self.vh],count=self.n,arithmetic=path,stage=stage,
                limbs=len(limbs),tail=int((g==CAP).sum()),weight_mode=mode,denominator_bits=384 if extra else p+1,tail_charge=extra,
                N=n,R=r,denom=[dl,du],trial=''.join(f'{x:04x}' for x in cand),
                delivered=''.join(f'{x:04x}' for x in cand) if slack>=0 else None,
                result='PASS' if slack>=0 else 'HOLD',slack=slack)
        def enough(record):return record['result']=='PASS'
        total=int(diff.sum())
        result=emit([v*total for v in self.peak],'peak')
        if not enough(result):
            # Add tightly charged per-coordinate error, including all tails.
            result=emit(self.projection(limbs,diff,True),'weighted')
        if not enough(result) and self.n<=128:
            # Identical logits induce a single weight variable. Grouping recovers cancellation.
            groups={}
            for i,s in enumerate(score):
                groups.setdefault(int(s),[]).append(i)
            r=[0]*64
            for ids in groups.values():
                delta=int(diff[ids[0]])
                for j in range(64):
                    r[j]+=delta*abs(sum(word_value(self.v[i,j]) for i in ids))
            result=emit(r,'equal_scores')
        return result
