"""Offline tariff for EagerReuse. All imports use only the fixed kit and standard library.

Based on the independent Factor setup5 and relay_cost audits. Numerical prices are
for the measured algorithm, not the execution cost of this independent model.
"""
import struct
from collections import Counter
import eager
import compact

def _need(test,msg):
    if not test:raise ArithmeticError(msg)

def _wide(x):
    return int(x.bit_length()>511)

def _survey(rows,w):
    # The paired implementation has doubled counts and sums.
    totals=[0]*5
    for k,row in rows:
        a=w[k]<<1
        for i,v in enumerate(row):
            totals[i]+=a*v
    return totals[0],totals[1:]

def _high(rows,step,sign):
    # 9,473 covers initial split and all 256 transitions for each legal step.
    cost=9473+257+30*len(rows)+10
    a=[0]*5
    b=[0]*5
    limb=1<<328
    u,v=divmod(step,limb)
    h,l=limb,0
    k=0
    for pos,row in (rows if sign==1 else reversed(rows)):
        j=pos if sign==1 else 256-pos
        while k<j:
            y=h*u+(h*v+l*u+l*v//limb)//limb
            h,l=divmod(y,limb)
            k+=1
        for i,x in enumerate(row):
            a[i]+=h*x
            b[i]+=l*x
    _widths=sum(_wide(x<<328)for x in a)
    return tuple((x<<328)+y for x,y in zip(a,b)),cost+2*_widths

def _ratio(n,d):
    # N and D are recombined Q656 totals. Charge all contributions of relay._ratio.
    h,l=divmod(d,1<<328)
    num=n<<312
    k,r=divmod(num,d)
    _need(k.bit_length()<=191 and h.bit_length()<=351,'width')
    # All thirteen width checks, including zero numerators.
    w=_wide(n)+int(_wide(num)or _wide(d))+_wide(d)+_wide(d)
    w+=int(k.bit_length()+h.bit_length()>511)+int(k.bit_length()+l.bit_length()>511)
    w+=_wide(k*h)+int(_wide((k*h)<<328)or _wide(k*l))+int(_wide(num)or _wide(((k*h)<<328)+k*l))
    w+=_wide(k)+_wide(r)+int(_wide(r<<312)or _wide(d))+int(_wide(k<<312)or _wide((r<<312)//d))
    return 29+2*w

def _contact(x):
    t=(abs(x)+(1<<100))>>101
    if t<=0:return 0,6
    if t>=1<<134:return 0,8
    if abs(abs(x)-(t<<101))>1:return 0,12
    u=1<<max(0,t.bit_length()-9)
    return t if t%(2*u)==u else 0,20

def _same(rows,lane,t,sg):
    for pos,row in rows:
        # Count the occupancy probes over the original 257 signed positions.
        if sg*row[lane+1]*(1<<127)!=t*row[0]:
            return False,pos+1+6*sum(j<=pos for j,x in rows)
    return True,257+6*len(rows)

def _ordinary(rows,step,sign,mask,d,num,flags,totals):
    x=[(n<<228)//d for n in num]
    totals['scans']+=1
    totals['ordinary']+=36
    high=None
    fee=0
    for i,n in enumerate(num):
        t,b=_contact(x[i])
        fee+=b
        if not t:continue
        delta=(abs(n)<<127)-t*d
        sg=1 if n>=0 else -1
        fee+=9
        if abs(delta)>d>>109:
            adjust=1 if delta>0 else -1
            fee+=3
        else:
            fee+=1
            same=False
            if delta==0:
                fee+=2
                totals['flag_reads']+=1
                same,check=_same(rows,i,t,sg)
                if flags[i]is None:
                    fee+=check
                    totals['first_checks']+=1
                    flags[i]=same
                else:
                    _need(same==flags[i],'constant-ratio invariant')
                    totals['same_saved']+=check
            if same:adjust=0
            else:
                if high is None:
                    high,walk=_high(rows,step,sign)
                    totals['walks']+=1
                    fee+=walk
                h=abs(high[i+1])
                mass=high[0]
                gap=(h<<127)-(((t*(mass>>328))<<328)+t*(mass% (1<<328)))
                widths=4+2*_wide(h)+1+_wide(gap)+int(_wide(gap)or _wide(mass>>512))
                fee+=14+2*widths
                if abs(gap)<=mass>>512:continue
                adjust=1 if gap>0 else -1
                fee+=1+2*_wide(gap)
        fee+=4
        x[i]=sg*((t<<101)+adjust)
    totals['midpoint']+=fee
    fee=9
    has_sign_walk=False
    if max(map(abs,x))>=15<<102:
        for i,n in enumerate(num):
            fee+=3
            if mask>>i&1:continue
            fee+=2
            if abs(x[i])>1:continue
            fee+=4
            if (abs(n)<<126)<=d>>110:
                if high is None:
                    high,walk=_high(rows,step,sign)
                    fee+=walk
                    totals['walks']+=1
                elif not has_sign_walk:
                    totals['walk_saved']+=walk
                    totals['walk_hits']+=1
                has_sign_walk=True
                n=high[i+1]
                r=2*_wide(n)+1+int(_wide(n<<126)or _wide(high[0]>>513))
                fee+=4+2*r
                if (abs(n)<<126)<=high[0]>>513:continue
            fee+=1+2*_wide(n)
            x[i]=1 if n>0 else -1
    totals['signed']+=fee
    return tuple(x)

def measure(raw):
    """Return setup details, including independent arithmetic and reuse counters."""
    if type(raw)is not bytes or len(raw)!=20480:raise ValueError('expected 20,480 raw bytes')
    groups=[[0]*5 for _ in range(257)]
    for k,x,y,z,w in struct.iter_unpack('<5h',raw):
        if min(k,x,y,z,w)<-128 or max(k,x,y,z,w)>128:raise ValueError('tick range')
        t=groups[k+128]
        for i,v in enumerate((1,x,y,z,w)):t[i]+=v
    rows=[(i,t)for i,t in enumerate(groups)if t[0]]
    P=sum(j>128 for j,t in rows)
    K=len({abs(j-128)for j,t in rows}-{0})
    mask=0
    probes=0
    for i in range(4):
        for t in groups:
            probes+=1
            if t[i+1]:break
        else:mask|=1<<i
    prefix=20480+10240+probes+5+2*mask.bit_count()
    active=int(mask!=15)
    extra=Counter()
    if active:
        prefix+=64+96+32768+256-P+10*K+5+16*(32*K+10)+32*9
        flags=[None]*4
        for m,step in enumerate(eager._STEPS,1):
            weights=compact.row(m,step)
            for sign in (-1,1):
                d,num=_survey(rows,weights if sign==1 else weights[::-1])
                maxval=max(map(abs,num))
                if maxval<<128>=d:
                    prefix+=3
                    if maxval<<126<d<<4:
                        totals,fee=_high(rows,step,sign)
                        extra['marks']+=1
                        extra['marked']+=fee+sum(_ratio(n,totals[0])for n in totals[1:])
                        continue
                _ordinary(rows,step,sign,mask,d,num,flags,extra)
    charge=prefix+sum(extra[k]for k in ('ordinary','marked','midpoint','signed'))
    _need(extra['first_checks']<=4 and extra['walks']<=extra['scans'],'state')
    _need(extra['marks']+extra['scans']==32*active,'addresses')
    return dict(credits=charge,keys=len(rows),mask=mask,pairs=K,prefix=prefix,process=eager.INIT_CREDITS,
                public_reads=16*active,constant_saved=1245*active,
                **{k:extra[k] for k in ('marks','scans','marked','ordinary','midpoint','signed','flag_reads',
                                        'first_checks','same_saved','walks','walk_hits','walk_saved')})
