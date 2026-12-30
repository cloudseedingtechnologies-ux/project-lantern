"""Exploratory V71-inspired residual envelopes. Reference only.
Exact prefix moments, outward norm caps. Same prefix path for all policies.
"""
import csv, json, sys
from pathlib import Path
from math import isqrt
from fractions import Fraction as F
import numpy as np
from geometry import S,nearest,decode,magnitude
from intervals import bfcodes,getw,seal,visible,contrib,divide,exactpage,ceildiv,ONE
from fixtures import load
from study import check,metrics
from intersection import violation,accepts
from joint import solve_joint
from ball import solve_ball

UNIT=128*S
def root(n):
    v=isqrt(n)
    return v+(v*v!=n)
def outward(x):
    # Integer in units of 2^-40, fits uint64 on the fixtures, back to 2^-140.
    y=ceildiv(x,1<<100)
    check(0<=y<(1<<64),'metadata overflow')
    return y<<100

def decode128(meta,level,prefix,lut):
    top,exc,sums,_=meta
    if not level:return [list(sums)]*128
    base=[]
    for i,row in enumerate(prefix):
        out=[]
        for j,val in enumerate(row):
            if level==4:
                out.append(lut[val])
                continue
            code=val<<(16-level)
            off=(code>>12&7)|(code>>8&8)
            if exc is not None:
                off+=16*exc.get(64*i+j,0)
            elif level==16:
                off+=16*(code&15)
            frac=(code>>4&127)+(8 if level==8 else 0)
            out.append(decode((code&32768)|((top-off)*128)|frac))
        base.append(out)
    delta=[s-sum(v) for s,v in zip(sums,zip(*base))]
    return [[128*x+b for x,b in zip(row,delta)] for row in base]

def offline(raw):
    meta,store=seal(raw,False)
    cap=3 if meta[1] is not None else 4
    sums=[0]*16;cnt=[0]*16
    big=[]
    for row,codes in zip(raw,store):
        vals=[]
        for u,code in zip(row,codes):
            v=decode(u);vals.append(v*128)
            sums[code>>12]+=v;cnt[code>>12]+=1
        big.append(vals)
    # A signed 64-bit scaled lookup per 4-bit symbol.
    tab=[a//(max(n,1)*(1<<93)) for a,n in zip(sums,cnt)]
    check(max(map(abs,tab))<1<<63,'lut overflow')
    lut=[v<<93 for v in tab]
    bounds=[]
    for step in range(cap+1):
        lev=4*step
        pre=[[x>>(16-lev) for x in row] for row in store] if lev else None
        v=decode128(meta,lev,pre,lut)
        E=np.array(big,dtype=object)-np.array(v,dtype=object)
        check(all(x==0 for x in E.sum(axis=0)),'mean changed')
        if step==cap:check(not E.any(),'last level')
        # Remove a common power of two solely to accelerate exact integer products.
        m=min(((abs(x)&-abs(x)).bit_length()-1 for row in E for x in row if x),default=0)
        E=E>>m
        G=E.T@E
        G2=G@G; G4=G2@G2
        power=max(abs(G4).sum(axis=1))
        spec=root(root(root(power<<(8*m))))
        maxrow=root(max((E*E).sum(axis=1))<<(2*m))
        bounds.append((outward(spec),outward(maxrow)))
    return (meta,cap,lut,bounds),store

def consume(header,lev,prefix,weights):
    meta,_,lut,bounds=header
    sig,row=bounds[lev//4]
    vis=visible(meta,lev,prefix)
    columns=list(zip(*decode128(meta,lev,prefix,lut)))
    answers=[]
    for w,hi in weights:
        total=sum(w)
        center=[sum(x*a for x,a in zip(col,w)) for col in columns]
        med=sorted(w)[63]
        l1=sum(abs(a-med) for a in w)
        l2=root(sum((128*a-total)**2 for a in w))
        radius=min(l1*row,ceildiv(sig*l2,128))
        answers.append((center,radius,contrib(vis,meta[2],w,hi)))
    return answers

def proposals(c,r,R,pct):
    # Units 2^-133, all components use a common denominator.
    t=F(pct,100)
    A=t.numerator**2;B=t.denominator**2
    d=B-A
    ss=sum(x*x for x in c)
    ballreal=(B*R**2<=A*ss)
    R2=min(R**2,sum(x*x for x in r))
    jointreal=(d*(B*R2-A*ss)<=sum(max(0,A*abs(x)-B*h)**2 for x,h in zip(c,r)))
    uniform=[nearest(d*x,B) for x in c]
    nominal=[nearest(x,1) for x in c]
    def on_ball(z):
        # B||z-c||² − A||c||² + d R² + 2R||Bz−dc||
        val=B*sum((x-y)**2 for x,y in zip(c,z))-A*ss+d*R**2
        return val<=0 and val**2>=4*R**2*sum((B*y-d*x)**2 for x,y in zip(c,z))
    out={'fixed':nominal if on_ball(nominal) else None,
         'global':uniform if on_ball(uniform) else None}
    if out['global'] is None and R<=16 and out['fixed'] is not None:
        out['global']=nominal
    best=out['global'] or out['fixed']
    cc=tuple(F(x,S) for x in c)
    rr=tuple(F(x,S) for x in r)
    rad=F(R,S)
    if best is None and ballreal:
        b=solve_ball(cc,rad,t)
        if b.feasible:
            best=[int(x*S) for x in b.z]
            check(on_ball(best),'ball sweep')
    out['sphere']=best
    anyz=best
    if best is None and jointreal:
        j=solve_joint(cc,rr,rad,t)
        if j.feasible:
            anyz=[int(x*S) for x in j.z]
            check(accepts(violation(cc,rr,rad,t,j.z)),'intersection sweep')
    out['joint']=anyz
    flags={k:v is not None for k,v in out.items()}
    flags.update(ball_real=ballreal,joint_real=jointreal)
    check(not (flags['joint'] and not jointreal or flags['sphere'] and not ballreal),'real dominance')
    return flags,out

def evaluate(split,idx,label,k,v,q):
    K=[list(map(decode,r)) for r in bfcodes(k)]
    W=bfcodes(v)
    ww=[getw(K,x) for x in q]
    bounds=[(sum(a),sum(b)) for a,b in ww]
    hdr=[];store=[]
    for p in range(4):
        hp,st=offline(W[4+128*p:132+128*p]);hdr.append(hp);store.append(st)
    Vhot=[list(map(decode,row)) for row in W[:4]+W[516:]]
    # Euclidean bound via sqrt(64) times largest possible entry.
    vmax=8*max(max(abs(v) for r in Vhot for v in r),max(magnitude(128*m[0][0]+127) for m in hdr))
    hot=[]
    for lo,hi in ww:
        a,b=lo[:4]+lo[516:],hi[:4]+hi[516:]
        hot.append(([128*sum(x*w for x,w in zip(col,a)) for col in zip(*Vhot)],exactpage(Vhot,a,b)))
    ps=[0]*4;pages=[None]*4;caps=[x[1] for x in hdr]
    def update(p):
        lev=ps[p]*4
        sl=slice(4+128*p,132+128*p)
        pre=[[x>>(16-lev) for x in row] for row in store[p]] if lev else None
        pages[p]=consume(hdr[p],lev,pre,[(a[sl],b[sl]) for a,b in ww])
    for p in range(4):update(p)
    trace=[]
    while True:
        heads=[]
        for j,(L,H) in enumerate(bounds):
            center=[sum(seq)//(128*L) for seq in zip(hot[j][0],*(page[j][0] for page in pages))]
            R=ceildiv(sum(page[j][1] for page in pages),128*L)+ceildiv(2*(H-L)*vmax,L)+8
            box=divide([hot[j][1]]+[page[j][2] for page in pages],L,H)
            r=[max(abs(y-b),abs(y-a)) for (a,b),y in zip(box,center)]
            heads.append((center,r,R))
        trace.append((tuple(ps),heads))
        if ps==caps:break
        p=max((p for p in range(4) if ps[p]<caps[p]),key=lambda p:max(
            pages[p][j][1]*ONE//L for j,(L,_) in enumerate(bounds)))
        ps[p]+=1;update(p)
    D=[];G=[];rescue=[]
    for pct in (5,10,15):
        first={}
        for steps,heads in trace:
            tests=[proposals(*env,pct) for env in heads]
            for j,(flags,zs) in enumerate(tests):
                row=dict(split=split,group=idx,label=label,head=j,heads=len(q),tau_pct=pct,blocks=sum(steps),
                         levels='_'.join(str(4*x) for x in steps),**{k:int(v) for k,v in flags.items()})
                D.append((row,zs,heads[j]))
                if flags["joint"] and not flags["global"]:
                    rescue.append(dict(**row,center=heads[j][0],widths=heads[j][1],R=heads[j][2],z=zs['joint']))
            for key in tests[0][0]:
                if key not in first and all(g[key] for g,z in tests):first[key]=sum(steps)
        G.append(dict(split=split,group=idx,label=label,heads=len(q),tau_pct=pct,full=sum(caps),
                      **{k:first.get(k,'FAIL') for k in tests[0][0]}))
    full=[list(map(decode,r)) for r in W]
    truth=[divide([exactpage(full,a,b)],sum(a),sum(b)) for a,b in ww]
    from geometry import risk
    for row,zs,(c,r,R) in D:
        y=truth[row['head']]
        delta=[max(abs(a-x),abs(b-x)) for x,(a,b) in zip(c,y)]
        check(sum(v*v for v in delta)<=R*R and all(h>=e for h,e in zip(r,delta)),'truth containment')
        for tag,z in zs.items():
            if z is not None:
                check(risk(z,y,row['tau_pct']**2,10000)<=0,'false acceptance')
            row[tag+'_error_upper_display']=format(metrics(z,y),'.9g') if z is not None else ''
    return G,[r for r,_,_ in D],rescue

def main(src,dest):
    dest.mkdir(exist_ok=False,parents=True)
    G=[];D=[];Z=[]
    for split,ds in zip(['archive','secondary'],load(src)):
        for i,group in enumerate(ds):
            g,d,z=evaluate(split,i,*group)
            print(g[1],flush=True)
            G.extend(g);D.extend(d);Z.extend(z)
    for data,name in [(G,'groups'),(D,'decisions')]:
        with open(dest/(name+'.csv'),'x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
    (dest/'rescues.json').write_text(json.dumps(Z,indent=1,sort_keys=True)+'\n')
    for split in ['archive','secondary','all']:
        print(split,{k:sum(v[k] for v in G if split=='all' or v['split']==split) for k in list(G[0])[5:]})
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
