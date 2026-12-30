"""Light synthetic controls for packed grouping, frame algebra and scope limits."""
import json,sys
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
from itertools import permutations
from math import prod
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from public import a,b,c,r,s,pad,F,threshold,lattice,volume,mixed,repartition,ROOT
from arena import Arena,need,B

def digest(t):
    return sha256(t).hexdigest()

def det(M):
    total=0
    for p in permutations(range(4)):
        sign=(-1)**sum(p[i]>p[j] for i in range(4) for j in range(i+1,4))
        total+=sign*prod(M[i][j] for i,j in enumerate(p))
    return total

def coordinates(M,z):
    return tuple(Fraction(det(M[:i]+(z,)+M[i+1:]),det(M)) for i in range(4))

def reconstruct(P,M):
    slabs=[{}for _ in M]
    for p,z in P.items():
        coeff=coordinates(M,z)
        for i,k in enumerate(coeff):
            need(k.denominator==1,'nonintegral control')
            if k:slabs[i][p]=tuple(int(k)*t for t in M[i])
        need(tuple(sum(k*v[j] for k,v in zip(coeff,M,strict=True)) for j in range(4))==z,'exact identity')
    return [x for x in slabs if x]

def projected(P):
    flags=0
    for i,(u,v)in enumerate(c.bank.RAYS):
        tests={}
        for (x,y),z in P.items():
            cols=tests.setdefault(u*x+v*y,[0]*4)
            for j,t in enumerate(z):cols[j]+=t
        if not any(any(h)for h in tests.values()):flags|=1<<i
    return flags

def branch(rows,label,arena,P,M=None):
    payload,f=arena.visit(b,label,M)
    if label=='whole':groups=[P]
    elif label=='color':groups=a.colors((*k,*v)for k,v in P.items())
    else:groups=b.separate(P,M)
    items,e=s.compact(groups)
    ok=r.allowed(items)
    need((r.compound(items) if ok else None)==payload and e==f,'packed branch')
    if groups:
        need(a.expand(items)==P,'exact key reconstruction')
    return items

def logical(rows):
    w=Arena(rows)
    need(sum(len(z)for z in (w.bins,w.w,w.aux))==65536 and len(w.packet)==15872,'arenas')
    bins,_=c.reader.table(rows)
    P=c.nz(bins)
    need(dict(((x,y),z) for x,y,z in w.active())==P,'active cells')
    need(w.mass()==r.mass_fields(bins),'mass')
    need(w.powers()==b.powers_vanish(P),'moments')
    need(w.frequent(b)==b.frequent(P) and w.null(b)==b.annihilator(P),'frames')
    need(w.flags(c.bank.RAYS)==projected(P),'zero mask')
    return w,P

def compare(rows):
    w,P=logical(rows)
    chosen,trials,fail=w.plan(b,3)
    expected,info=s.build('Subspace',rows)
    need((trials,fail)==(info['trials'],info['failed_divisions']),'selector counters')
    actual=w.finish(b,c.bank.RAYS,chosen) if chosen else w.fallback(c.bank.RAYS)
    need(expected==actual,'complete packet')
    need(('grouped' if chosen and chosen[0]=='color' else chosen[0] if chosen else 'Ladder')==info['route'],'winner')
    return dict(packet_sha256=digest(actual),spool=w.peak,**info)

def run():
    out={}
    # All four grouped selectors ignore both row reordering and an actual
    # redistribution of the four channels between physical rows at every key.
    X,Y=repartition()
    need(c.reader.table(X)[0]==c.reader.table(Y)[0] and X!=Y,'equivalent physical streams')
    grouped=[]
    for t in s.LEVELS:
        z=s.build(t,X)
        need(z==s.build(t,Y),'per-key invariance')
        grouped.append(digest(z[0]))
    old=[r.build('Early',rows)[0][0] for rows in (X,Y)]
    need(old==[4,3],'old physical color sensitivity')
    out['repartition']=dict(grouped=grouped,old_modes=old)
    P0=pad([(0,0,1,0,0,0)],False)
    P1=pad([(0,0,1,0,0,0)])
    need(a.coalesce(P0)==a.coalesce(P1),'signed keys')
    modes=[s.build('Subspace',rows)[0][0] for rows in (P0,P1)]
    need(modes==[1,4],'count-only change')
    out['count_only']=modes
    # Derived null frame versus the integral lattice spanned by its rows.
    plain,odd=[a.coalesce(pad(lattice(z))) for z in (False,True)]
    M=b.annihilator(plain)
    need(M==b.annihilator(odd) and set(M)==set(F) and abs(det(M))==2,'null frame')
    need(b.separate(plain,M)==reconstruct(plain,M),'unmixed lattice')
    need(not b.separate(odd,M),'parity refusal')
    v=coordinates(F,b.EYE[0])
    need(v[:2]==(Fraction(3,2),Fraction(-1,2)),'parity')
    out['lattice']=dict(frame=M,coefficients=[str(t)for t in v])
    # Exact components may violate the final volume test after grouping.
    rows=pad(volume())
    w,P=logical(rows)
    M=b.frequent(P)
    slabs=b.separate(P,M)
    need(slabs==reconstruct(P,M),'integral volume frame')
    pieces=[s.compact([H])[0] for H in slabs]
    need(all(r.allowed(items)for items in pieces),'individual admissibility')
    combined=branch(rows,'mode',w,P,M)
    merged=sum(c.l1(H)[0]for K,H in combined)
    need(merged==400010 and not r.allowed(combined),'aggregate admission')
    out['volumes']=dict(before=[c.l1(items[0][1])[0]for items in pieces],after=merged)
    # An actually cheaper valid packet can be screened out.
    rows=pad(threshold())
    w,P=logical(rows)
    cheap=branch(rows,'color',w,P)
    quote=s.build('Subspace',rows)[1]['quote']
    need(r.allowed(cheap) and quote==1958 and r.cost_bound(cheap)==1326,'early cutoff')
    out['cutoff']=dict(chosen=quote,available=r.cost_bound(cheap))
    rows=pad(mixed(True),False)
    w,P=logical(rows)
    M=w.null(b)
    need(not w.powers() and b.separate(P,M)==reconstruct(P,M),'first difference')
    items=branch(rows,'null',w,P,M)
    need(r.allowed(items) and (r.total_size(items),r.cost_bound(items))==(7358,13226),'missed frame')
    out['first_order']=dict(valid_bytes=r.total_size(items),valid_quote=r.cost_bound(items))
    out['packets']={name:compare(rows) for name,rows in (
        ('whole',pad(threshold())),('grouped',Y),('null',pad(mixed(),False)),('first_order',rows))}
    need(out['packets']['null']['route']=='null' and out['packets']['first_order']['route']=='Ladder','routes')
    # Compare the fallback itself on all four encodings. Its split packet
    # is exercised directly even when a grouped branch would win.
    modes=[]
    for rows in (pad([]),pad(lattice(),False),pad(threshold()),pad(mixed(True),False)):
        w=Arena(rows)
        actual=w.fallback(c.bank.RAYS)
        need(actual==c.build(rows,'Ladder')[0],'Ladder')
        modes.append(actual[0])
    need(modes==[0,1,2,3],'all fallback modes')
    out['fallback']=modes
    # Force the color spool maximum and the frame term cut.
    colors=tuple((i%257-128,i//257-128,1,i%96,1,0)for i in range(2048))
    w=Arena(colors)
    result,_=w.visit(b,'color')
    need(result is None and w.peak==11488,'color bound')
    out['max_color_spool']=w.peak
    for n in (386,387):
        rows=pad(((i%257-128,i//257-128,1,1,1,1)for i in range(n)),False)
        w=Arena(rows)
        payload,f=w.visit(b,'axis',b.EYE)
        need((payload is not None)==(n==386),'frame support cut')
        out['axis'+str(n)]=dict(accepted=payload is not None,spool=w.peak)
    # Endpoint signed fields and the round-to-nearest mass transform.
    for t in (-128,128):
        rows=((t,-t,t,-t,t,-t),)*2048
        w=Arena(rows)
        need(w.fallback(c.bank.RAYS)==c.build(rows,'Ladder')[0],'direct endpoints')
        need(w.mass()==r.mass_fields(c.reader.table(rows)[0]),'mass extrema')
    paths=('weave/basis.py','weave/sealer.py','stride/receiver.py','stride/divide.py',
           'stride_proof/inplace.py','oblique/seal.py','oblique/factors.py','oblique/weights.py',
           'stride_review/checks.py')
    out['inputs']={p:digest((ROOT/p).read_bytes())for p in paths}
    return out

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
