"""Offline proof for marked directions. Off-axis requests require an independent referee."""
from pathlib import Path
from collections import Counter
from math import comb,prod
from hashlib import sha256
from runpy import run_path
import json

def need(v,label):
    if not v:
        raise ValueError(label)

def wire(rows):
    need(len(rows)==2048 and all(len(r)==6 and all(type(x)is int and -128<=x<=128 for x in r)
                                   for r in rows),'wire input')
    return b''.join(sum((t+128)<<(9*j) for j,t in enumerate(row)).to_bytes(7,'little')
        for row in rows).ljust(20480,b'\0')

def raw_poly(F,L,offset):
    """Construct projected coefficients using binomial convolution per distinct stride."""
    if not F:return {}
    p={offset:1}
    for r,m in sorted(Counter(F).items()):
        t=Counter()
        for j in range(m+1):
            b=comb(m,j)*(-1)**j
            for i,z in p.items():
                t[i+j*r]+=z*b
        p={i:z for i,z in t.items() if z}
    if L:
        t=Counter()
        for i,z in p.items():
            t[i]+=2*z
            t[i+L]-=z
        p={i:z for i,z in t.items() if z}
    return p

def shape(c):
    dx=dy=dxx=dxy=dyy=0
    for (x,y),v in c.items():
        dx+=x*v;dy+=y*v
        dxx+=x*x*v;dxy+=x*y*v;dyy+=y*y*v
    if dx or dy:return 'linear'
    if not (dxx or dxy or dyy):return 'flat'
    return 'rank2' if dxx*dyy!=dxy*dxy else 'rank1'

def project(rows,desc):
    m,a,b=desc['mid'],*desc['direction']
    order=desc['order'];signs=desc['signs']
    need(sorted(order)==[0,1,2,3] and all(t in (-1,1)for t in signs),'transform')
    pts={}
    for x,y,*raw in rows:
        co=pts.setdefault((x,y),[0,0,0,0,0])
        co[0]+=1
        for i,j in enumerate(order):
            co[j+1]+=signs[i]*raw[i]
    need(0<len(pts)<=1024,'sites')
    p=Counter();z=Counter();d=Counter()
    u={};v={}
    for (x,y),(c,anchor,h,j,w)in pts.items():
        s=a*x+b*y
        need((h+j)==0 and w==(-anchor if m else 0),'paired values')
        if not m:
            need(anchor==(0 if desc['mode']in ('zero','tiny') else 64*c),'anchor')
        r=4*anchor-m*c if m else 0
        p[s]+=r;z[s]+=h;d[s]+=c
        u[x,y]=r;v[x,y]=h
    poly=raw_poly(desc['factors'],desc['length'],desc['offset'])
    def clean(t):return {k:r for k,r in t.items() if r}
    need(clean(p)==(poly if m else {}),'mid polynomial')
    need(clean(z)==(poly if desc['mode']!='mid'else {}),'zero polynomial')
    need(sum(d.values())==2048 and min(d.values())>0 and set(poly)<=set(d),'mass')
    need(not sum(u.values()) and not sum(v.values()),'mean')
    rank=[shape(t) if any(t.values())else 'unused'for t in (u,v)]
    expected={'line':'linear','square':'rank1','cross':'rank2','cube':'flat','none':'flat'}
    if desc['stencil'] in expected:
        need(expected[desc['stencil']]in rank,'moments')
    if desc['stencil']=='pair':need(rank==['linear','rank1'],'pair moments')
    lo=min(d)
    identity=sha256(json.dumps([(i-lo,d[i],p[i],z[i])for i in sorted(d)],separators=(',',':')).encode()).hexdigest()
    return len(pts),len(d),rank,identity

def sign(desc,k):
    F,L=desc['factors'],desc['length']
    if not F:return 0
    need(len(F)>=63 and max(F)<=31 and min(F)>=1 and abs(k)<=2 and L<=186,'bounds')
    # ln(2)=2 atanh(1/3). Four terms and a geometric upper estimate of the omitted tail.
    from fractions import Fraction as R
    partial=2*sum(R(1,(2*j+1)*3**(2*j+1))for j in range(4))
    upper=partial+2*R(1,9*3**9)*R(9,8)
    need(R(693,1000)<partial<upper<R(694,1000),'ln2')
    if k*L*1000>512*694:terminal=-1
    else:
        need(k*L*1000<512*693,'terminal sign')
        terminal=1
    # 1-T^r is negative exactly for positive signed k.
    return terminal*(-1 if k>0 and len(F)%2 else 1)

def marked_reference(desc,k):
    """Signed nearest words. Exclusions return the minimizing vector for comparison only."""
    m=desc['mid'];mode=desc['mode']
    s=sign(desc,k)
    # For nonzero s, the absolute perturbation in any physical lane is <2^-180.
    need((4<<180)<128*7**63,'unit certificate')
    if m:
        need(257<=m<=509 and m%2==1,'midpoint')
        nearest=0x3f00+(m-257)//2
        anchor=nearest+int(s>0 or (s==0 and nearest%2))
    else:anchor=0 if mode in ('tiny','zero') else 0x3f00
    z=s if mode!='mid'else 0
    vals=(anchor,0,0,anchor if m else 0)
    side=(int(bool(anchor)),z,-z,-1 if m else 0)
    words=[vals[j]+32768*int(side[j]*desc['signs'][i]<0)for i,j in enumerate(desc['order'])]
    return dict(a=k*desc['direction'][0],b=k*desc['direction'][1],residual_sign=s,
                nearest=words,verdict='IMPOSSIBLE' if mode=='tiny'else 'POSSIBLE')

def audit(seed):
    gen=run_path(str(Path(__file__).with_name('generate.py')))
    raws=set();labels=set();images=set();records=[];families=Counter();nrequests=0
    for name,family,rows,queries,desc in gen['draw'](seed):
        h=sha256(wire(rows)).hexdigest()
        need(h not in raws and name not in labels,'duplicate')
        need(len(set(queries))==len(queries)==8 and all(1<=abs(a)+abs(b)<=16 for a,b in queries),'addresses')
        raws.add(h);labels.add(name);families[family]+=1;nrequests+=len(queries)
        J,P,rank,ident=project(rows,desc)
        images.add(ident)
        targets=[marked_reference(desc,k)for k in ((1,-1,2,-2)if family=='radial'else (1,-1))]
        need(all((z['a'],z['b'])in queries for z in targets),'pairing')
        F=desc['factors']
        # D >= T^offset. This optional stronger radius concerns k in {1,-1}.
        contact=bool(F and (2*prod(F)<<481)<128*prod(512-r for r in F))
        records.append(dict(id=name,family=family,raw=h,sites=J,scores=P,annotated=targets,signature=rank,
                            below_2m481=contact,projected_identity=ident,description=desc))
    need(len(raws)==42 and nrequests==336 and len(families)==7 and set(families.values())=={6},'panel')
    return dict(algorithm='direction-panel-v1',seed=seed.hex(),wires=len(raws),addresses=nrequests,
                marked=sum(len(t['annotated'])for t in records),projection_classes=len(images),
                below_2m481=sum(t['below_2m481']for t in records),records=records)

def main():
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('--seed',required=True)
    a=cli.parse_args()
    need(len(a.seed)==64,'64 hex digits')
    print(json.dumps(audit(bytes.fromhex(a.seed)),sort_keys=True,separators=(',',':')))

if __name__=='__main__':main()
