"""CPU integer-only case generation, replay and controls."""
import sys,json,hashlib,random,collections,csv
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rescue as R
import oracle as O
from math import comb
A=1<<149
CHECK=R.check
proto=tuple((0x3f80,0xbf00,0x3e80,0)[i%4] for i in range(64))
last=(0,)*63+(0x3f80,)
def sign(v,k):
    return tuple(w^32768 if k%2 and w else w for w in v)
def block(r,j):
    return [(j,b,sign(proto,r-b),comb(r,b)) for b in range(r+1)]
def negs(x):
    return (0,)+tuple(k*i for i in x for k in (-1,1))
def cases():
    ticks=negs([1<<(149-i) for i in (0,1,4,6,12,18,19,20,21,25,26,30,32,33,41,43,60,63,64,65,66,100,120,126,128,129,130,131,132,133,134,140,149)])
    for r in range(1,7):
        rows=block(r,-144)+block(r,-17)+block(r,0)
        for t in ticks:
            yield 'degree'+str(r),t,rows
    for j in (0,-1,-15,-16,-31,-32,-63,-64,-100,-112,-120,-124,-126,-127,-128,-129,-130,-131,-132,-133,-134,-140,-144):
        rows=[(0,0,last,1),(0,0,sign(last,1),1),(j,3,last,1)]
        for t in negs([A//4,A//2,A]):yield 'tail'+str(j),t,rows
    for t in negs([A,A//4,1]):
        yield 'zero',t,[(j,b,sign(v,k),2) for j,b,v in [(0,2,proto),(-144,5,last),(-1,6,last)] for k in (0,1)]
    # ln 2 from 2 * atanh(1/3). Only a source of candidate dyadic tests.
    base=2*sum(F(1,(2*k+1)*3**(2*k+1)) for k in range(140))
    seen=set()
    for shift in (1,2,15,30,42,63,82,95,112,120,126,128,130,131,132,133,134,140,146,149):
        b=int(base*2**shift)
        for h in (b,b+1):
            t=h<<(149-shift)
            if t in seen: continue
            seen.add(t)
            yield 'cross'+str(shift),t,[(0,1,last,1),(-1,0,sign(last,1),4)]
def family(label):
    return ''.join(c for c in label if c.isalpha())
def packed(w):
    return ''.join('%04x'%x for x in w)
def audit(label,t,rows):
    d=R.Groups()
    for rec in rows:d.append(rec)
    bank=d.get()
    raw=O.truth(rows,t)
    candidates=[R.certify(bank,t,O.absolute32(t),32),R.route(bank,t,7),R.shifted(bank,t),R.route(bank,t,192)]
    status=[]
    for w,ok in candidates:
        err=O.reference(raw,w)
        CHECK(not ok or err>=0,'false certification')
        status.append('pass' if ok else ('decline_accurate' if err>=0 else 'decline_wrong'))
    best,impossible=O.nearest(raw)
    valid=O.reference(raw,best)>=0
    CHECK(valid!=impossible,'feasibility')
    choice=next((i for i in (1,2) if candidates[i][1]),0)
    z=candidates[choice][0] if choice else None
    upper=O.reference(raw,z) if z else None
    return dict(case=label,query=t,rows=sum(r[-1] for r in rows),absolute32=status[0],q7=status[1],shifted=status[2],q192=status[3],feasible=valid,
        route=['refuse','q7','shifted'][choice],out=packed(z) if z else '',relative_upper_ppq=upper)

def control():
    def decline(f):
        try:f()
        except ValueError:return
        raise ValueError('invalid input accepted')
    # all positive BF16 words, negative analogues and midpoint ties
    words=O.words
    for i,x in enumerate(words):
        for s in (-1,1):
            CHECK(R.word(s*x,1)==i+(32768 if s==-1 and i else 0),'round-trip')
            if i:
                k=i-(i%2)
                CHECK(R.word(s*(x+words[i-1]),2)==k+(32768 if s==-1 and k else 0),'tie')
    # exactly 10% on a target of ten BF16 subnormal units
    tar=O.truth([(0,0,(0,)*63+(10,),1)],A)
    for i in (8,9,10,11,12):CHECK((O.reference(tar,(0,)*63+(i,))>=0)==(9<=i<=11),'threshold')
    a=R.Groups()
    decline(a.get)
    a.append((0,0,last,65536));a.get()
    decline(lambda:a.append((0,0,last,1)));decline(a.get)
    bad_inputs=[(-145,0,last,1),(1,0,last,1),(0,7,last,1),(0,-1,last,1),(0,2,last[:-1],1),
                 (0,0,(0x7fc0,)*64,1),(0,0,(0x7f80,)*64,1),(0,0,(0x4000,)*64,1),(0,0,last,65537),(0,0,last,0)]
    for x in bad_inputs:
        a=R.Groups();decline(lambda:a.append(x));decline(a.get)
    decline(lambda:R.route(a.bank,A+1,7))
    rng=random.Random(2501)
    count=partial=0
    for r in range(1,7):
        guard=R.Blocks(r,proto)
        decline(guard.get)
        for i in range(128):
            rows=[(j,b,v,1) for j,b,v,n in block(r,-(i*67%145)) for _ in range(n)]
            rng.shuffle(rows)
            for x in rows[:-1]:
                guard.append(x);decline(guard.get);partial+=1
            guard.append(rows[-1])
            t=rng.choice([-1,1])*rng.randint(1<<130,A)
            w,ok=R.route(guard.get(),t,7)
            CHECK(ok and O.reference(O.truth(block(r,0),t),w)>=0,'streaming block')
            count+=1
        guard.append(block(r,0)[0])
        decline(lambda:guard.append(block(r,0)[0]));decline(guard.get)
        for x in [(0,0,sign(proto,r+1),1),(-1,1,sign(proto,r-1),1)]:
            g=R.Blocks(r,proto);g.append(block(r,0)[0])
            decline(lambda:g.append(x));decline(g.get)
    L=2*sum(F(1,(2*k+1)*3**(2*k+1)) for k in range(70))
    CHECK(R.LOG2<A*L<A*(L+F(9,4*141*3**141))<R.LOG2+1,'logarithm')
    bound=F(257,256)*F(128,127)**6-1
    CHECK(bound<F(1,10) and F(1,4)*F(1,3*2**19)**6>F(1,2**126),'theorem')
    return dict(bf16_signed_roundtrips=2*len(words),bf16_signed_ties=2*(len(words)-1),threshold_checks=5,
        malformed_groups=len(bad_inputs),completed_blocks=count,partial_abstentions=partial,theorem=str(bound))
def run(out):
    out.mkdir(exist_ok=False)
    totals=collections.defaultdict(collections.Counter)
    rows=[];rng=random.Random(25025);keys=set()
    for label,t,data in cases():
        key=t,tuple(sorted(data))
        CHECK(key not in keys,'duplicate input')
        keys.add(key)
        rec=audit(label,t,data)
        original=data[:]

        rng.shuffle(data)
        if data==original: data.reverse()
        CHECK(data!=original and rec==audit(label,t,data),'permutation')
        rows.append(rec)
        for name in (family(label),'all'):
            a=totals[name];a['calls']+=1
            a['delivered' if rec['route']!='refuse' else 'refused']+=1
            a['feasible' if rec['feasible'] else 'impossible']+=1
            a['route_'+rec['route']]+=1
            a['abs32_to_q7_'+str(int(rec['absolute32']=='pass'))+str(int(rec['q7']=='pass'))]+=1
            CHECK(rec['feasible']==(rec['route']!='refuse'),'feasibility split')
            if rec['route']!='refuse':a['maximum_ppq']=max(a['maximum_ppq'],rec['relative_upper_ppq'])
            for k in ('absolute32','q7','shifted','q192'):
                a[k+'_'+rec[k]]+=1
    with (out/'verdicts.csv').open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    controls=control()
    summary=dict(tolerance='1/10',cases=len(rows),permutations=len(rows),counts=totals,controls=controls,
                 csv_sha256=hashlib.sha256((out/'verdicts.csv').read_bytes()).hexdigest())
    with (out/'summary.json').open('x') as f:json.dump(summary,f,sort_keys=True,indent=2);f.write('\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':run(Path(sys.argv[1]))
