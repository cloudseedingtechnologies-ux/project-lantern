"""Synthetic boundaries and negative controls for the Meridian audit."""
from pathlib import Path
import sys,json,lzma
from collections import Counter
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import reader,review,require,relation,group,wire,digest,truth,packet,verify_claims,recompute

def encode(rows):
    require(len(rows)==2048 and all(len(r)==6 and max(map(abs,r))<=128 for r in rows),'control dimensions')
    return b''.join(sum((v+128)<<(9*k)for k,v in enumerate(r)).to_bytes(7,'little')for r in rows).ljust(20480,b'\0')

def expand(items):
    rows=[]
    for x,y,c,desired in items:
        qr=[divmod(z,c) for z in desired]
        rows.extend([(x,y,*(w+(i<b)for w,b in qr)) for i in range(c)])
    return encode(rows)
def shape(terms):
    poly={0:1}
    for step,a,b in terms:
        p=Counter()
        for k,v in poly.items():
            p[k]+=v*a
            p[k+step]+=v*b
        poly={k:v for k,v in p.items()if v}
    return sorted(poly.items())
def mixed(terms,transpose=False,wide=False):
    # The point shifted off the axis makes the first moment linear with one projective root.
    z=shape(terms)
    count=[4*((abs(v)+239)//240)for k,v in z]
    require(sum(count)<=2048,'mass')
    count[-1]+=2048-sum(count)
    sites=[]
    for i,((k,r),c)in enumerate(zip(z,count)):
        x=k-110;y=0
        if i==0:
            if wide:x+=1;y=-15
            else:y=1
        if transpose:x,y=y,x
        sites.append((x,y,c,(r,-2*r,257*c//4+r,-257*c//4-r)))
    return expand(sites)
def four(mid):
    # (1-X)(1-Y)(1-XY)(1-X/Y). Four distinct projective roots give 16 claims.
    d={(0,0):1}
    for i,j in ((1,0),(0,1),(1,1),(1,-1)):
        p=Counter()
        for (x,y),w in d.items():
            p[x,y]+=w;p[x+i,y+j]-=w
        d={k:v for k,v in p.items()if v}
    require(max(map(abs,d.values()))==1,'coefficient')
    c,half=(4,8) if mid else (2,16)
    rows=[]
    for x,y in product(range(-16,16),range(-half,half)):
        t=d.get((x,y),0)
        vals=(511+t,-511-t,257+t,-257-t) if mid else (t,-t,2*t,-3*t)
        rows.append((x,y,c,vals))
    return expand(rows)
def constant():
    # Fixed signed ratios plus one lane that is constant only at a specific projection.
    # Counts are 3, 1021 and 1024. The first decoded site's count is not a power of two.
    return expand([(0,0,3,(3,-384,12,1)),(0,1,1021,(1021,-128*1021,4084,-1)),
                   (1,0,1024,(1024,-128*1024,4096,0))])
def transpose(wirepath,swap):
    # Use only the first wire of the public development controls.
    a=lzma.decompress((wirepath/'wires.xz').read_bytes())[:20480]
    require(digest(a)==json.loads((wirepath/'streams.jsonl').read_text().splitlines()[0])['raw'],'development wire')
    rows=[]
    for i in range(0,14336,7):
        z=int.from_bytes(a[i:i+7],'little')
        x,y,t=[((z>>(9*k))&511)-128 for k in range(3)]
        u,v=divmod(15*x+y+2016-378,3)
        if swap:u,v=v,u
        rows.append((u,v,t,-t,t,-t))
    return encode(rows)
def checks(raw,queries,tangle=False):
    p=reader.make(raw,len(queries))
    r=reader.receipt(p)
    require(reader.receipt(reader.receive(raw,len(queries),p.state.packet,r))==r,'receipt')
    require(p.route=='Arc','compact route')
    pack=p.state.packet
    sites=wire(raw)
    terms=packet(p.state,sites)
    result=[]
    for a,b in queries:
        ans=reader.ask(p,a,b)
        target,possible=truth(group(sites,a,b),ans)
        spent=ans['credits']
        require(spent<=ans['reserve']<=24576,'reserve')
        require(reader.ask(p,a,b,spent)==ans,'exact cap')
        for cap in (0,spent-1):
            alt=reader.ask(p,a,b,cap)
            require(alt['decision']=='HOLD'and alt['denied']and not alt['words']and not alt['stages']and
                    alt['credits']<=cap,'undercut')
        row=dict(q=[a,b],nearest=target,possible=possible,actual=ans['words'],uncertain=ans['uncertain'],
                 decision=ans['decision'],price=spent,prefix=ans.get('prefix'),direct=ans.get('direct'))
        result.append(row)
    if tangle:
        def reject(raw,packet,pin):
            try:reader.receive(raw,len(queries),packet,pin)
            except ValueError:return
            raise ArithmeticError('invalid receipt accepted')
        require(terms,'mutate proof')
        for i,bit in [(35,8),(37,128),(37,1),(7,8),(32+6*len(terms),1)]:
            bad=pack[:i]+bytes([pack[i]^bit])+pack[i+1:]
            reject(raw,bad,dict(r,packet=digest(bad)))
        a=raw[:7]
        j=next(j for j in range(7,14336,7)if raw[j:j+7]!=a)
        other=raw[j:j+7]+raw[7:j]+a+raw[j+7:]
        require(wire(other)==sites and other!=raw,'permutation')
        reject(other,pack,r)
        reject(raw,pack,dict(r,length=True))
        reject(raw,pack,dict(r,version='other'))
    return result

def main(control):
    records=[]
    def test(k,raw,qs,expected=None,reason=None,mutation=False):
        v,t=review(k,raw)
        require(len(verify_claims(raw,v['claims']))==len(v['claims']),'public verifier')
        v['probes']=checks(raw,qs,mutation)
        if expected is not None:
            require(len(v['claims'])==4 and all(tuple(r[-2:])==expected for r in v['claims']),('transitions',k))
        if reason is not None:
            require(not v['claims']and reason in {t[3]for t in v['proofs']},('rejection',k))
        records.append(v)
        return v
    op=[(1,1,-1)]*2
    cases=[
        ('positive',[(70,-3,2),(35,-3,2)],(3,6)),
        ('negative',[(70,-2,3),(35,-2,3)],(-3,-6)),
        ('mixed',[(70,-3,2),(35,-2,3)],(3,-6)),
        ('edge',[(13,-3,2)],(16,0)),
        ('both_edges',[(13,-3,2),(13,-2,3)],(16,-16)),
        ('first',[(1,-999,1000)],(-1,0))]
    for name,terms,target in cases:
        for t in (False,True):
            raw=mixed(op+terms,t)
            qs=[(0,k)if t else(k,0) for k in tuple(a for a in target if a)+(-1,1)]
            v=test(name+('_t' if t else ''),raw,qs,target,mutation=name=='mixed'and not t)
            if name=='mixed'and not t:
                s=wire(raw)
                # Challenge the mathematical checker separately from the binding check.
                term=v['claims'][0]
                j,odd,exp,u,w,h,l,r=term
                proj=group(s,u,w)
                for i,change in [(1,259),(5,-h),(5,abs(h)+1),(6,l+1),(7,0),(6,r)]:
                    q=list(term);q[i]=change
                    try:relation(proj,q)
                    except ArithmeticError:continue
                    raise ArithmeticError('incorrect relation accepted')
    triple=mixed(op+[(70,-3,2),(35,-3,2),(20,-3,2)])
    v=test('three_cuts',triple,[(3,0),(6,0),(11,0)],reason='uncertain')
    extra=recompute(triple,0,1,0)
    require(extra['cuts']==(3,6,11)and extra['signed_order']==-2,'third change')
    require(verify_claims(triple,[(0,0,0,1,0,-2,3,6,11)])==[extra],'extended code')
    v['extended_cuts']=extra['cuts']
    test('guarded_width',mixed([(15,1,-1)]*14,wide=True),[(15,1),(-15,-1)],reason='width')
    for mid in (False,True):
        raw=four(mid)
        v=test('four_midpoints'if mid else'full_packet',raw,[(1,0),(0,1),(1,1),(1,-1),(1,2)])
        require(len(v['claims'])==16 and all(not a[5]for a in v['claims']),'four roots')
        p=reader.make(raw,5)
        v['bytes']=p.state.used
        if not mid:require(v['bytes']==7680,'boundary')
    test('constant',constant(),[(1,0),(-1,0),(1,1)])
    for flag in (False,True):
        a,b=(1,3)if flag else (3,1)
        t=test('wide_y'if flag else'narrow_y',transpose(control,flag),[(a,b),(-a,-b)])
        require(all(tuple(w['actual'])==tuple(w['nearest'])and not w['uncertain']for w in t['probes']),'orientation')
    stats=Counter()
    for r in records:stats.update(r['statistics'])
    return dict(records=records,totals=stats,mathematical_rejections=6,receiver_rejections=8,
                exact_cap_checks=sum(len(r['probes'])for r in records))
if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=2))
