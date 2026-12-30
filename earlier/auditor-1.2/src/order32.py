"""Rounding order challenge on the archived eight-leaf synthetic sums."""
from functools import cache
from itertools import permutations
from archived32 import (GRID, UNIT, MAX, powers, require, encode, generate, bitround, leaves,
                        reduce_left, reduce_balanced, run, shifted, sign, target_label)

@cache
def partitions(n):
    """Every unordered nonempty split once. A single bit breaks complement symmetry."""
    require(1<=n<=8,'one to eight leaves')
    layers=[]
    for mask in range(1,1<<n):
        if mask&(mask-1)==0:
            continue
        root=mask&-mask
        # Left contains root. Its remaining bits are a proper subset of 'rest'.
        rest=mask^root
        sub=rest
        pairs=[]
        while sub:
            pairs.append((sub,mask^sub))
            sub=(sub-1)&rest
        require(len(pairs)==(1<<(mask.bit_count()-1))-1,'partition count')
        layers.append((mask,pairs))
    return layers


def extrema(xs):
    """Exact extrema across all binary addition trees with arbitrary leaf order."""
    risk=sum(abs(x) for x in xs)
    require(0<len(xs)<=8 and risk*2<MAX,'unsupported leaf set')
    lo,hi=[0]*(1<<len(xs)),[0]*(1<<len(xs))
    for k,x in enumerate(xs):
        lo[1<<k]=hi[1<<k]=x
    for mask,pairs in partitions(len(xs)):
        # RNE is monotone. Min and max each need one rounding after considering splits.
        a,b=pairs[0]
        left=lo[a]+lo[b]
        right=hi[a]+hi[b]
        for i in range(1,len(pairs)):
            a,b=pairs[i]
            k=lo[a]+lo[b]
            if k<left:
                left=k
            k=hi[a]+hi[b]
            if k>right:
                right=k
        lo[mask]=bitround(left)
        hi[mask]=bitround(right)
    return lo[-1],hi[-1]


def fast(xs):
    """Uniform forward rounding bound at tree depth <= n-1. All leaves already rounded."""
    depth=len(xs)-1
    ratio=1<<24
    exact=sum(xs)
    scale=sum(abs(x) for x in xs)
    require(0<=depth<=7 and 2*scale<MAX,'unsupported leaf set')
    e=(ratio+1)**depth-ratio**depth
    radius=-((-scale*e)//(ratio**depth))
    return exact-radius,exact+radius


def buffers(den,terms,experiment):
    dlo,dhi=experiment(den)
    require(0<dlo<=dhi,'denominator interval')
    box=[]
    for col in terms:
        a,b=experiment(col)
        lo=bitround(a*UNIT,dlo if a<0 else dhi)
        hi=bitround(b*UNIT,dhi if b<0 else dlo)
        require(lo<=hi,'coordinate interval')
        box.append((lo,hi))
    return box


def offset(box):
    return [(bitround(l+UNIT//4),bitround(h+UNIT//4)) for l,h in box]


def norm2(a,b):
    require(a<=b,'squared interval')
    return (0 if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)


def proof(scores,values,box):
    """Enclose the unnormalized signed residual across the entire output box."""
    m=max(scores)
    w=[powers()[m-s] for s in scores]
    dl=sum(a for a,b in w)
    dh=sum(b for a,b in w)
    a=b=0
    for col,(l,h) in zip(zip(*values,strict=True),box,strict=True):
        lo=sum(x*(s if x>=0 else t) for x,(s,t) in zip(col,w,strict=True))*(UNIT//64)
        hi=sum(x*(t if x>=0 else s) for x,(s,t) in zip(col,w,strict=True))*(UNIT//64)
        low_h=min(dl*l,dh*l)
        high_h=max(dl*h,dh*h)
        target_lo,target_hi=norm2(lo,hi)
        error_lo,error_hi=norm2(lo-high_h,hi-low_h)
        a+=100*error_lo-target_hi
        b+=100*error_hi-target_lo
    return a,b


def preserves(box,row):
    """Sufficient across all independent coordinates. Ties go to the earliest index."""
    i=row.index(max(row))
    minimum=box[i][0]
    return all(k==i or minimum>hi or (k>i and minimum==hi) for k,(_,hi) in enumerate(box))


def evaluate(raw,exact):
    require(type(raw) is bytes and len(raw)==60*256, 'expected 60 exact returns')
    records=[]
    for i in range(60):
        scores,values,t,u=generate(i)
        w,terms=leaves(t,u)
        first=run(w,terms)
        target=target_label(scores,values)
        candidates=[first,run(w,terms,reduce_balanced),run(w,terms,lambda data: reduce_left(reversed(data)))]
        approximate=buffers(w,terms,fast)
        box=buffers(w,terms,extrema) if exact else approximate
        require(all(a<=l<=h<=b for (a,b),(l,h) in zip(approximate,box,strict=True)),'invalid forward estimate')
        require(all(all(l<=v<=h for v,(l,h) in zip(c,box,strict=True)) for c in candidates),'missed schedule')
        for plus in (False,True):
            y=shifted(first) if plus else first
            intervals=offset(box) if plus else box
            margin=proof(scores,values,intervals)
            measured=plus==(i%7==0)
            if measured:
                require(raw[i*256:i*256+256]==encode(y),'baseline bytes')
            candidate_orders=[shifted(c) for c in candidates] if plus else candidates
            records.append(dict(trial=i,shifted=plus,observed=measured,verdict=sign(margin),
                margin=list(map(str,margin)),fixed_words=sum(l==h for l,h in intervals),
                label_stable=preserves(intervals,y),winner=y.index(max(y)),target=target,
                three_labels=[c.index(max(c)) for c in candidate_orders]))
    actual=[r for r in records if r['observed']]
    def summary(subset):
        return dict(cases=len(subset),passed=sum(r['verdict']=='PASS' for r in subset),
                    failed=sum(r['verdict']=='FAIL' for r in subset),
                    held=[(r['trial'],r['shifted']) for r in subset if r['verdict']=='HOLD'],
                    label_unresolved=[(r['trial'],r['shifted']) for r in subset if not r['label_stable']],
                    concrete_flips=[(r['trial'],r['shifted']) for r in subset if len(set(r['three_labels']))>1],
                    fixed_words=sum(r['fixed_words'] for r in subset))
    return dict(scope='fixed rounded leaves, every binary addition tree, independent sums',
                method='subset extrema' if exact else 'forward estimate', margin_scale='2^(2*309)',
                reported=summary(actual),all_schedules=summary(records),rows=records)


def independent_checks():
    """Compare subset recursion against ordered Catalan trees for signed small fixtures."""
    @cache
    def all_orders(row):
        if len(row)==1:
            return {row[0]}
        results=set()
        for k in range(1,len(row)):
            results.update(bitround(a+b) for a in all_orders(row[:k]) for b in all_orders(row[k:]))
        return results
    cases=((0,0,0,0),(UNIT,UNIT>>24,-UNIT),(UNIT,UNIT>>24,-UNIT,-(UNIT>>24), UNIT>>25),
           tuple(map(bitround,(1,2,-3,1<<62,-(1<<62),1<<39))),
           tuple(map(bitround,(-UNIT,UNIT//3,UNIT//7,UNIT//9,-UNIT//3,UNIT//100))))
    results=[]
    for j,src in enumerate(cases):
        possible=set()
        for row in set(permutations(src)):
            possible.update(all_orders(row))
        reached=extrema(src)
        lo,hi=fast(src)
        results.append(dict(id=f'orders.{j}',expected=[min(possible),max(possible)],actual=list(reached),
                            discrete=len(possible),**{'pass':reached==(min(possible),max(possible))
                                                       and lo<=reached[0]<=reached[1]<=hi}))
    return results

