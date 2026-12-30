"""Separate optional correction. Prove the original BF16 wires from H oldest-tie top-j rows plus existing moment state."""
from pathlib import Path
import sys,json
from math import isqrt
from struct import unpack
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense25 import need,stream,source,expected,sha,code,decode,expt,S,norm2
Q=1<<20
ZS=1<<16
def chord(t):
    return 324*(Q//256)+301*t*(Q//16384)
def expcode(t):
    a,b=expt(t)
    need(a*Q//S==b*Q//S,'exp grid')
    return a*Q//S
E={i:expcode(i) for i in range(-64,65)}
RAD=max(max(abs(E[t]-chord(t)),abs(E[t]+1-chord(t))) for t in E)
need(min(map(chord,E))>0 and RAD<3*Q//10,'affine band')
def ceilroot(x):return isqrt(x-1)+1 if x else 0
def dist(k,L):
    return 60-k[0]+2*abs(L)-L*(sum(k[1:])//2)

# Plain implementations of the same input summary and the fixed list.
# No need for held-out score labels, per-query exponential sweeps or scatter.
def state(seed,n,length):
    hot=[]
    bank={L:([[0]*65 for _ in range(65)],[0]) for L in range(-2,3)}
    for k,v,ix,signs in stream(seed,n):
        if len(hot)<length or length and hot[-1][0][0]<k[0]:
            # Stable by insertion order on ties. Pop before appending at capacity.
            if len(hot)==length:hot.pop()
            hot.append((k,v))
            hot.sort(key=lambda t:-t[0][0])
        for L,(B,lost) in bank.items():
            p=dist(k,L)
            if p>24:
                lost[0]+=1<<max(0,48-p)
                continue
            for j in (0,1,*(x+1 for x in ix)):
                m=(1 if j==0 else k[j-1])<<(24-p)
                row=B[j];row[0]+=m
                for c,x in enumerate(v,1):row[c]+=m*x
    return bank,hot

def certify(B,lost,hot,L,R,wire):
    # Compute retained chord moments, then substitute the hot rows' grid exponentials.
    need(60*abs(R[0])+4*max(map(abs,R[1:]))<=64,'region')
    kept=B[0][0]
    V=[chord(0)*x for x in B[0]]
    for a,row in zip(R,B[1:]):
        h=301*a*(Q//16384)
        for j,x in enumerate(row):V[j]+=h*x
    count=0
    for k,v in hot:
        p=dist(k,L)
        if p>24:continue
        w=1<<(24-p)
        t=sum(x*y for x,y in zip(R,k))
        price=w*(E[t]-chord(t));count+=w
        V[0]+=price
        for j,x in enumerate(v,1):V[j]+=x*price
    need(0<=count<=kept,'hot accounting')
    # Unknown contributions to the mass in units of Q, include all omitted anchor mass.
    err=(kept-count)*RAD+count+(3*lost[0]+15)//16
    D,*N=V
    Z=[decode(w) for w in unpack('>64H',wire)]
    need(all(x%(1<<117)==0 for x in Z),'Q16 conversion')
    Z=[x>>117 for x in Z]
    A=norm2(99*x*(ZS//16)-100*D*z for x,z in zip(N,Z))
    need(0<D<1<<62 and max(map(abs,N))<=16*D and A<1<<192 and err<1<<60,'width')
    lhs=ceilroot(A)+99*8*ZS*err
    rhs=(10*D-110*err)*isqrt(norm2(Z))
    return dict(D=D,retained_mass=kept,hot_mass=count,error=err,
                lhs=lhs,rhs=rhs,pass_10pct=bool(D>11*err and lhs<=rhs))

def run(src,out):
    need(not out.exists(),'fresh output')
    rows,raw=source(src)
    need({r[0] for r in rows}==expected(),'scope')
    cases=[(i,*row) for i,row in enumerate(rows,1) if row[2]=='HOLD']
    need(len(cases)==140 and set(r[1][1] for r in cases)=={1024},'unexpected hold set')
    results=[]
    sizes=(0,8,16,24,32,40,48)
    for seed in sorted({r[1][0] for r in cases}):
        b,hot=state(seed,1024,48)
        for i,k,wire,status,h in cases:
            if k[0]!=seed:continue
            _,n,L,F,R=k
            tabs={size:certify(*b[L],hot[:size],L,R,wire) for size in sizes}
            results.append(dict(line=i,line_sha256=h,word_sha256=sha(wire),
                   passed_by_size=[K for K in sizes if tabs[K]['pass_10pct']],**tabs[48]))
    results.sort(key=lambda r:r['line'])
    data=''.join(code(r)+'\n' for r in results).encode()
    summary=dict(source_sha256=raw,records_sha256=sha(data),
         attempts=len(results),counts={K:sum(K in r['passed_by_size'] for r in results) for K in sizes},
         passed=sum(r['pass_10pct'] for r in results),fraction_bits=20,cold_radius=RAD,
         additional_row_bytes=48*69,table_bytes_at_u32=129*4,
         minimum_slack=min(r['rhs']-r['lhs'] for r in results),
         worst_certificate_load_ppm=max(-(-10**6*r['lhs']//r['rhs']) for r in results),
         grade='post_hoc_original_proposal',threshold='1/10')
    print(code(summary))
    out.mkdir(mode=0o700)
    (out/'retain_verdicts.jsonl').write_bytes(data)
    (out/'retain_summary.json').write_text(json.dumps(summary,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
