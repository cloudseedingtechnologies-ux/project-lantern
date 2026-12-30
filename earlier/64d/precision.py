"""Exploratory precision substitution. Same prefixes and enclosures as hybrid.
All returned values are coded in integer multiples of 2^-133. For binary32 the
minimum exponent needs 16 additional bits, so first upscale by 2^16.
"""
from pathlib import Path
import sys,csv
import hybrid
from geometry import nearest,S
from fixtures import load

def convert(num,den,bits):
    # RN-even binary16 or binary32 of (num/den)*2^-149, in units 2^-149.
    p,emin,emax={16:(11,-14,15),32:(24,-126,127)}[bits]
    n=abs(num)
    if not n:return 0
    k=n.bit_length()-den.bit_length()
    if (n<<max(0,-k)) < (den<<max(0,k)):k-=1
    step=1<<(max(emin+149,k)-p+1)
    m=den*step
    q,r=divmod(n,m)
    q+=int(2*r>m or (2*r==m and q%2))
    val=q*step
    if val>=(1<<(emax+150)):return None
    return -val if num<0 else val

def trial(c,r,R,pct):
    x=[v<<16 for v in c];R=R<<16
    D=10000-pct*pct
    def passes(z):
        # Square ||10000*z - D*c|| + D*R <= 100*pct*||z||.
        a=sum((10000*v-D*w)**2 for v,w in zip(z,x))
        b=(D*R)**2
        h=10000*pct*pct*sum(v*v for v in z)-a-b
        return int(h>=0 and h*h>=4*a*b)
    out={}
    for bits in (16,32):
        name='fp'+str(bits)
        z=[convert(D*w,10000,bits) for w in x]
        out[name+'_overflow']=int(None in z)
        out[name]=passes(z) if None not in z else 0
        out[name+'_back_bf16']=passes([nearest(v,65536)<<16 for v in z]) if None not in z else 0
    return out

def collect(src):
    # Passively record the input to each original decision. It still runs.
    f=hybrid.proposals
    states=[]
    def watch(*args):
        states.append(trial(*args))
        return f(*args)
    hybrid.proposals=watch
    try:
        for split,ds in zip(['archive','secondary'],load(src)):
            for i,group in enumerate(ds):
                states.clear()
                g,d,_=hybrid.evaluate(split,i,*group)
                if len(states)!=len(d):raise ArithmeticError("state alignment")
                for rec,row in zip(d,states):
                    if (row['fp16'] or row['fp32']) and not rec['ball_real']:raise ArithmeticError('ball dominance')
                    yield {k:rec[k] for k in ('split','group','label','head','heads','tau_pct','blocks','levels','global','joint','ball_real')}|row
    finally:
        hybrid.proposals=f

def write(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)

def main(src,out):
    out.mkdir(exist_ok=False,parents=True)
    cols=['global','joint','ball_real','fp16','fp16_back_bf16','fp32','fp32_back_bf16']
    rows=list(collect(src))
    write(out/'decisions.csv',rows)
    grouped={}
    for row in rows:
        job=(row['split'],row['group'],row['tau_pct'])
        grouped.setdefault(job,{}).setdefault(row['blocks'],[]).append(row)
    result=[]
    for job,prefixes in grouped.items():
        r=prefixes[0][0]
        line={k:r[k] for k in ['split','group','label','heads','tau_pct']}
        for key in cols:
            line[key]=next((i for i in sorted(prefixes) if len(prefixes[i])==r['heads'] and all(x[key] for x in prefixes[i])),'FAIL')
        if line['joint']!=line['ball_real']:print(line)
        result.append(line)
    write(out/'groups.csv',result)
    for t in [5,10,15,None]:
        print(t,{k:sum(x[k] for x in result if x[k]!='FAIL' and t in (None,x['tau_pct'])) for k in cols})
    print('failed groups per column', {k:sum(x[k]=='FAIL' for x in result) for k in cols})
    print('overflow counts', [sum(x['fp'+str(b)+'_overflow'] for x in rows) for b in (16,32)])

if __name__=='__main__':
    for bits,emin,emax,p in [(16,-14,15,11),(32,-126,127,24)]:
        u=1<<(emin+150-p)
        if [convert(i*u,2,bits) for i in [-3,-1,0,1,3,5]]!=[-2*u,0,0,0,2*u,2*u]:raise ArithmeticError('subnormal')
        if convert(1<<(150+emax),1,bits)!=None:raise ArithmeticError('overflow')
    main(Path(sys.argv[1]),Path(sys.argv[2]))
