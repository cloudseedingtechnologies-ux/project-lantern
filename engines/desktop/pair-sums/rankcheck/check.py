"""Exact rank of the base D64 measurement over distinct scalar keys.
Uses no rank routines, slot builder or score/proposal code from the receiver.
"""
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
import json,math,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/sub) for sub in ('integration','limits','limitscheck')]
from assemble import portfolio
from final_panel import panel
from families import twins

def need(ok,why):
    if not ok: raise ValueError(why)

def triples(d):
    return [t for t in product(range(d+1),repeat=3) if sum(t)<=d]

@lru_cache(None)
def order(d):
    return sorted(enumerate(triples(d)),key=lambda pair:sum(pair[1]))

def independent(keys,ids,d):
    """Return degree-d monomial slots spanning evaluations on major coordinates.
    Eliminate by nonzero integer pivot multiplication, subtraction and exact gcd.
    This is rational rank and hence real rank for integer input.
    """
    n=len(ids)
    echelon=[];slots=[]
    coords=[keys[i][0] for i in ids]
    for slot,(a,b,c) in order(d):
        nextrow=[x**a*y**b*z**c for x,y,z in coords]
        for p,prev in echelon:
            if nextrow[p]:
                u,v=prev[p],nextrow[p]
                nextrow=[u*x-v*y for x,y in zip(nextrow,prev,strict=True)]
                scale=math.gcd(*nextrow)
                if scale>1: nextrow=[j//scale for j in nextrow]
        if any(nextrow):
            p=next(i for i,x in enumerate(nextrow) if x)
            echelon.append((p,nextrow));slots.append(slot)
            if len(slots)==n: break
    return slots

def blocks(keys,include_work=False):
    # Consider only the two sign-separated lifts and the pure major bank.
    # On each selected block the lift is an invertible column scaling.
    available=set(range(len(keys)))
    signs=[set() for _ in range(122)]
    for i,(_,minor) in enumerate(keys):
        for j,x in enumerate(minor):
            if x: signs[j+(0 if x>0 else 61)].add(i)
    history=[]
    while True:
        progress=False
        for k in sorted(range(122),key=lambda i:len(signs[i]&available)):
            pending=signs[k]&available
            if not pending or len(pending)>35: continue
            cols=sorted(pending)
            chosen=independent(keys,cols,4)
            if len(chosen)==len(cols):
                history.append([61+k,cols,chosen])
                available.difference_update(pending)
                progress=True
        if not progress:break
    tail=sorted(available)
    pure=independent(keys,tail,6) if tail else []
    if tail: history.append([None,tail,pure])
    lower=sum(len(c) for _,_,c in history)
    # If any mixed term could further constrain this tail, do not claim a deficit.
    need(lower==len(keys) or all(not any(keys[j][1]) for j in tail),'unresolved mixed tail')
    if include_work: return history
    return dict(rank=lower,major_remaining=len(tail),major_rank=len(pure),
                blocks=len(history),peak=max(len(ids) for _,ids,c in history))

def keys_for(rows):
    return tuple(sorted({(a,b) for a,b,v,m in rows}))

def run():
    cache={};full=[];seen=set();families=Counter()
    for tag,series,_ in portfolio():
        for key,rows,qs in series:
            keys=keys_for(rows)
            if keys not in cache: cache[keys]=blocks(keys)
            result=cache[keys]
            need(len(qs)==72,"questions per presentation")
            seen.add(tuple(sorted(rows)))
            families[tag]+=1
            full.append(dict(panel=tag,key=key,queries=len(qs),physical=len(rows),
                    distinct_keys=len(keys),duplicate_rows=len(rows)-len(keys),**result))
    ctr=[]
    for n,w,rows,qs in panel():
        keys=keys_for(rows);r=blocks(keys)
        need(r['rank']==sum(7-j for j in range(min(n,7))),'rectangular rank')
        # All measured value moments are zero on this grid. Reversing all
        # values keeps the bank, yet query (2,0,0) has a nonzero target.
        need(qs[1][1]==(2,0,0) and qs[1][0][-1]==0,'control query')
        vs=[r[2] for r in rows[7::8]]
        need(any(sum(t) for t in zip(*vs,strict=True)),'nonzero sum')
        for i,(major,minor,v,m) in enumerate(rows):
            group,j=divmod(i,8)
            need(major==(j-4,group-4,0) and not any(minor) and m==math.comb(7,j)
                 and v==tuple(x*(-1)**(7-j) for x in vs[group]),'control grid')
        ctr.append(dict(kind='directions',patterns=n,width=w,physical=len(rows),
                        distinct_keys=len(keys),**r))
    for k in (6,7,8):
        rows=twins(k,1,layout='unit')
        keys=keys_for(rows);r=blocks(keys)
        need(r['rank']==min(k+1,7),'unit rank')
        # With k>=7, a fourth coordinate that flips a kth difference
        # leaves its complete major moment column unchanged. All minor keys vanish.
        def moments(amp):
            return [sum(row[2][3]*row[3]*row[0][0]**i for row in twins(k,amp,layout='unit')) for i in range(k+1)]
        pos,neg=moments(1),moments(-1)
        need(pos[-1]==3*math.factorial(k) and neg[-1]==-pos[-1] and
             all(x==0 for x in pos[:-1]+neg[:-1]),'unit counterexample')
        ctr.append(dict(kind='units',degree=k,physical=len(rows),distinct_keys=len(keys),**r))
    summary=dict(panels=dict(families),presentations=len(full),
                 different_weighted_streams=len(seen),different_key_sets=len(cache),
                 physical=sum(x['physical'] for x in full),sum_distinct_keys=sum(x['distinct_keys'] for x in full),
                 full_rank=sum(x['rank']==x['distinct_keys'] for x in full),
                 peak_block=max(x['peak'] for x in full),
                 physical_counts=dict(Counter(x['physical'] for x in full)))
    need(summary['presentations']==168 and len(ctr)==15,'coverage')
    print(json.dumps(dict(summary=summary,streams=full,controls=ctr),indent=2,sort_keys=True))

if __name__=='__main__':run()
