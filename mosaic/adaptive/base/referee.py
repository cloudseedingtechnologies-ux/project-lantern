"""Independent Breakwater numerical audit.  Python >=3.11, standard library.
Usage: python3 -IBS referee.py EXTRACTED_HORIZON_ROOT FRESH_OUTPUT_DIR

No code imported from the handoff.  Each projected exponent uses bounds
from (1+x/M)^M <= exp(x) <= (1-x/M)^(-M) for M=2**p and x=1/512,
derived from log(1+y)<=y.  Repeated outward squaring and products use only
integers. All digits and comparisons are certified or the audit stops.
This offline oracle does not follow the deployment cost contract.
"""
from pathlib import Path
from hashlib import sha256
from math import isqrt
from functools import lru_cache
from bisect import bisect_left
from collections import Counter
import json,csv,lzma,sys

UNIT=1<<133
DEC=10**210
METHODS="harbor harbor64 horner tide tide64 shore ripple".split()

def check(b,why):
    if not b: raise ValueError(why)

def sha(b): return sha256(b).hexdigest()

def unpack(raw):
    check(len(raw)==20480 and not any(raw[14336:]),"wire envelope")
    rows=[]
    for i in range(0,14336,7):
        w=int.from_bytes(raw[i:i+7],"little")
        row=tuple(((w>>s)&511)-128 for s in range(0,54,9))
        check(w<1<<54 and max(row)<=128,"wire tick or padding")
        rows.append(row)
    return rows

def ceil(n,d): return -((-n)//d)

@lru_cache(None)
def factors(p):
    q=1<<p
    # The O(2**p) growth in relative rounding errors is paid at >2p bits.
    S=1<<(2*p+32)
    j=512*q
    l=S*(j+1)//j
    h=ceil(S*j,j-1)
    for _ in range(p):
        l=l*l//S
        h=ceil(h*h,S)
    a=l*q//S
    b=ceil(h*q,S)
    check(q<a<=b<=2*q,"Euler bracket")
    out=[(q,q)]
    for _ in range(4096):
        u,v=out[-1]
        out.append((u*a//q,ceil(v*b,q)))
    return out

def grouped(rows,a,b):
    check(type(a)==type(b)==int and 1<=abs(a)+abs(b)<=16,"query")
    bank={}
    for x,y,u,v,w,z in rows:
        k=x*a+y*b
        block=bank.setdefault(k,[0,0,0,0,0])
        block[0]+=1;block[1]+=u;block[2]+=v;block[3]+=w;block[4]+=z
    return bank

def boxes(bank,p):
    # Shift by the minimum logit to express all weights as positive powers.
    offset=min(bank)
    powers=factors(p)
    lo=[0]*5
    hi=[0]*5
    for k,coeff in bank.items():
        l,h=powers[k-offset]
        for j,c in enumerate(coeff):
            if c>=0:
                lo[j]+=l*c
                hi[j]+=h*c
            else:
                lo[j]+=h*c
                hi[j]+=l*c
    check(hi[0]>=lo[0]>0,"denominator")
    return (128*lo[0],128*hi[0]),list(zip(lo[1:],hi[1:]))

def tick(u):
    # Value in units of 2^-133. BF16 fields are sign:1, exponent:8, fraction:7.
    e=(u>>7)&255
    m=u&127
    check(0<=u<65536 and e!=255,"nonfinite")
    v=m if e==0 else (128+m)<<(e-1)
    return -v if u>>15 else v

POS=[tick(w) for w in range(0x3f81)]

def rnd(n,d):
    # All physical targets are in [-1,1]. Saturating the outward interval at
    # this exact domain bound is valid. Zero here is canonical positive.
    a=abs(n)*UNIT
    j=bisect_left(POS,ceil(a,d))
    if j>=len(POS):j=len(POS)-1
    elif j:
        delta=2*a-d*(POS[j-1]+POS[j])
        if delta<0 or (delta==0 and j%2):j-=1
    return j | (0x8000 if n<0 else 0)

def nearest(d,N,bank):
    dl,dh=d
    out=[]
    for i,(l,h) in enumerate(N,1):
        left=rnd(l,dh if l>=0 else dl)
        right=rnd(h,dl if h>=0 else dh)
        if left!=right:
            # A constant rational coordinate over all projected score classes
            # is exact, even if its value lies at a BF16 midpoint.
            one=next(iter(bank.values()))
            if all(row[i]*one[0]==one[i]*row[0] for row in bank.values()):
                left=rnd(one[i],128*one[0])
            else:return None
        out.append(left)
    return tuple(out)

def squares(intervals):
    low=high=0
    for l,h in intervals:
        low+=0 if l<=0<=h else min(l*l,h*h)
        high+=max(l*l,h*h)
    return low,high

def certify(d,N,words):
    # No division and no squared floats. Residual and target share denominator
    # 128*sum(weights)*2**133, which cancels exactly in relative comparisons.
    dl,dh=d
    T=[(a*UNIT,b*UNIT) for a,b in N]
    R=[]
    for (a,b),w in zip(T,words,strict=True):
        t=tick(w)
        R.append((a-max(dl*t,dh*t),b-min(dl*t,dh*t)))
    nl,nh=squares(T)
    rl,rh=squares(R)
    if 100*rh<=nl: verdict="POSSIBLE"
    elif 100*rl>nh: verdict="IMPOSSIBLE"
    else:return None
    if nh==0:return verdict,None,None
    if nl==0:return None
    x=isqrt(rl*DEC**2//nh)
    y=isqrt(rh*DEC**2//nl)
    return verdict,x-DEC//10,y+int(y*y*nl<rh*DEC**2)-DEC//10

def textwords(words):
    return ' '.join(f'{v:04x}' for v in words)

def compute(rows,a,b):
    bank=grouped(rows,a,b)
    for p in (1280,2048,3072):
        d,N=boxes(bank,p)
        w=nearest(d,N,bank)
        if w is None:continue
        z=certify(d,N,w)
        if z is None:continue
        v,lo,hi=z
        if lo is None or hi-lo<=1:
            return (v,textwords(w),lo,hi,p),d,N
    raise ArithmeticError(f"unresolved {(a,b)}")

def judge(raw,a,b):
    return compute(unpack(raw),a,b)[0]

def controls():
    for i in range(len(POS)-1):
        for sign in (-1,1):
            a=sign*(POS[i]+POS[i+1])
            want=i+(i&1) | (0x8000 if sign<0 else 0)
            check(rnd(a,2*UNIT)==want,("midpoint",i,sign))
    check(rnd(-1,3*UNIT)==0x8000 and rnd(0,1)==0,"signed zero")
    z=(0x3f80,0,0,0)
    for k,expect in ((0,'POSSIBLE'),(1,'IMPOSSIBLE'),(-1,'POSSIBLE')):
        d=11*10**200+k
        check(certify((d,d),[(10**201,10**201)]+[(0,0)]*3,z)[0]==expect,"10% threshold")
    check(certify((1,1),[(0,0)]*4,(0,0,0,0))[0]=="POSSIBLE","zero")
    check(certify((1,1),[(0,0)]*4,(0,0,0,1))[0]=="IMPOSSIBLE","nonzero")
    return {"signed_midpoints":2*(len(POS)-1),"zero_and_sign":4,"threshold_and_neighbors":3}

def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def main(src,dest):
    path=Path(src); records=path/'records/fbreakwater'
    out=Path(dest)
    ctr=controls()
    wiredata=lzma.decompress((records/'wires.xz').read_bytes())
    streams=[json.loads(row) for row in (records/'streams.jsonl').read_bytes().splitlines()]
    ledger=[json.loads(row) for row in lzma.decompress((records/'ledger.jsonl.xz').read_bytes()).splitlines()]
    check(len(streams)==24 and len(wiredata)==24*20480 and len(ledger)==384,"counts")
    rawrows={}
    prs={}
    calculations={}
    for k,meta in enumerate(streams):
        raw=wiredata[k*20480:(k+1)*20480]
        name=meta['id']
        check(name not in rawrows and sha(raw)==meta['raw'],"raw identity")
        rows=unpack(raw)
        rawrows[name]=rows
        for ordinal,lb in enumerate(ledger[16*k:16*k+16],1):
            a,b=lb['q']
            check(lb['id']==name and lb['index']==ordinal and (name,a,b) not in prs,"ordinal")
            answer,d,N=compute(rows,a,b)
            v,w,l,h,p=answer
            record=dict(id=name,family=meta['family'],wire=sha(raw),index=ordinal,a=a,b=b,
                        truth=v,nearest=w,gap_lo=l,gap_hi=h,precision=p)
            prs[name,a,b]=record
            calculations[name,a,b]=(d,N)
            check(v==lb["truth"] and w==lb["nearest"],("ledger",name,a,b))
    check(len({r["wire"] for r in prs.values()})==24,"digest collision")
    totals={m:Counter() for m in METHODS}
    withheld=[]
    data=list(csv.DictReader((path/'controls/panel15.csv').open()))
    check(len(data)==len(prs),"panel")
    for prior,row in zip(data,prs.values(),strict=True):
        tag=(row["id"],row["a"],row["b"])
        for fld in ('id','family','wire','index','a','b','truth','nearest'):
            check(prior[fld]==str(row[fld]),(tag,fld))
        d,N=calculations[tag]
        for m in METHODS:
            score=totals[m]
            y,w,cert,risk,mismatch=(prior[m+'_'+f] for f in ('y','w','cert','risk','mismatch'))
            score[y]+=1
            if y=="YES":
                words=tuple(int(v,16) for v in w.split())
                result=certify(d,N,words)
                check(result is not None and result[0]=="POSSIBLE",(tag,m,"wrong delivery"))
                bad=sum((u!=v)<<j for j,(u,v) in enumerate(zip(w.split(),row['nearest'].split(),strict=True)))
                check(bad==int(mismatch) and bad & ~int(risk)==0,(tag,m,"mask"))
                check(int(cert) in (0,1) and (not int(cert) or w==row["nearest"]),(tag,m,"proof"))
                score["proved"]+=int(cert)
                score["nearest_match"]+=int(not bad)
            else:
                check(y in ("IMPOSSIBLE","HOLD") and not w and not int(cert),(tag,m,"status"))
                if y=="IMPOSSIBLE":check(row["truth"]==y,(tag,m,"false exclusion"))
        if prior['harbor_y']=='HOLD':
            withheld.append(dict(row,harbor64=prior["harbor64_y"],horner=prior["horner_y"]))
    pairs=[]
    original=json.loads((path/'controls/pairs15.out').read_bytes())
    for prior in original['pairs']:
        i,j=prior['ids']
        diff=Counter(tuple(y-x for x,y in zip(v,w,strict=True)) for v,w in zip(rawrows[i],rawrows[j],strict=True))
        check(diff==Counter({(0,0,0,0,0,0):1024,(0,-1,0,0,0,0):1024}),("wire changes",i,j))
        Q=lambda name:{(a,b) for sid,a,b in prs if sid==name}
        check(Q(i)==Q(j) and len(Q(i))==16,"paired queries")
        flips=[]
        same=0
        for a,b in sorted(Q(i)):
            left,right=prs[i,a,b],prs[j,a,b]
            same+=left['nearest']==right['nearest']
            if left["truth"]!=right["truth"]:
                f=next(q for q in prior['flips'] if q['q']==[a,b])
                check(left['nearest']==right['nearest'],"different words")
                for side,who in (("left",left),("right",right)):
                    check([who["gap_lo"],who["gap_hi"]]==f[side]["gap"],("gap",who))
                flips.append(dict(q=[a,b],left=left,right=right))
        check(same==prior["identical_nearest_at"] and len(flips)==len(prior["flips"]),"flips")
        pairs.append(dict(ids=[i,j],identical_nearest=same,moved=1024,flips=flips))
    summary=dict(controls=ctr,rows=len(prs),truth=Counter(v['truth'] for v in prs.values()),
                 negative_zero_words=sum(r["nearest"].split().count("8000") for r in prs.values()),
                 held=Counter(r['truth'] for r in withheld),methods=totals,
                 precision=Counter(r['precision'] for r in prs.values()),disagreements=0)
    out.mkdir(exist_ok=False)
    for n,rows in [('oracle.csv',list(prs.values())),('withheld.csv',withheld)]:
        with (out/n).open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    save(out/'pairs.json',pairs)
    save(out/'summary.json',summary)
    print(json.dumps(summary,sort_keys=True))

if __name__=='__main__':main(*sys.argv[1:])
