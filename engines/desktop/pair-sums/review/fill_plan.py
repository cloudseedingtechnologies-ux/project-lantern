"""Pure, per-group planning for checked fallback reads. No actual I/O.

Known page flags must describe completed, verified reads of this exact immutable
object and request generation. Standalone invocation exercises only synthetic data.
"""
from fractions import Fraction as F
from itertools import product
import json


def need(condition,name):
    if not condition:raise ValueError(name)


def plan(covered,per_call=0):
    """Return disjoint half-open ranges minimizing pages + per_call * calls.

    Quantize per_call in units of one cold page. A tie prefers fewer reads.
    """
    need(type(per_call) in (int,F) and per_call>=0,'use nonnegative int or Fraction')
    need(all(type(x)==bool for x in covered),'coverage requires booleans')
    begin=stop=None
    runs=[]
    for j,ok in enumerate(covered):
        if ok:continue
        if begin is None:begin=j
        elif j-stop>per_call:
            runs.append((begin,stop))
            begin=j
        stop=j+1
    if begin is not None:runs.append((begin,stop))
    return runs


def max_cost(total,active,blocks,groups,per_call):
    """Worst-case upper bound when every group needs full coverage."""
    need(total>=active>=blocks>=0 and groups>0 and (active==0)==(blocks==0),'invalid counts')
    cost=total-active+per_call*groups
    if blocks:
        q,r=divmod(active,blocks)
        cost+=(blocks-r)*min(per_call,q)+r*min(per_call,q+1)
    return cost


def count_runs(seq):
    return sum(x and (j==0 or not seq[j-1]) for j,x in enumerate(seq))


def verify(bits,per_call):
    spans=plan(bits,per_call)
    pos=set()
    for lo,hi in spans:
        need(0<=lo<hi<=len(bits) and not pos.intersection(range(lo,hi)),'span')
        pos.update(range(lo,hi))
    need(all(ok or j in pos for j,ok in enumerate(bits)),'coverage')
    cost=len(pos)+per_call*len(spans)
    need(cost<=max_cost(len(bits),sum(bits),count_runs(bits),1,per_call),'upper bound')
    return cost,len(spans)


def brute(bits,per_call):
    # Give the solver access to every possible reread subset.
    # For a fixed subset the fewest calls equal its maximal contiguous runs.
    return min((sum(read)+per_call*count_runs(read),count_runs(read))
               for read in product(*(( (False,True) if x else (True,) ) for x in bits)))


def demo():
    charges=(0,1,2,F(5,2),3,10)
    checked=0
    for n in range(10):
        for bits in product((False,True),repeat=n):
            for price in charges:
                need(verify(bits,price)==brute(bits,price),'optimality or tie')
                checked+=1
    rejected=0
    for bits,charge in [((False,1),0),((True,),-1),((False,),0.25)]:
        try:plan(bits,charge)
        except ValueError:rejected+=1
    need(rejected==3,'domain')
    # Construct an artificial pattern matching the published aggregate counts.
    # Every covered run is internal to its group. 31 have length two, 12 length three.
    groups=[]
    for runs,long_runs in ((4,2),(14,3),(13,3),(8,3),(4,1)):
        g=[]
        for j in range(runs):g+=[False]+[True]*(2+(j<long_runs))
        groups.append(tuple(g+[False]*(63-len(g))))
    need(sum(map(sum,groups))==98 and sum(map(count_runs,groups))==43,'aggregates')
    # The same pattern can satisfy the auxiliary L07 per-head counts.
    counts=((9,10,9),(31,19,17),(14,29,22),(19,7,5),(6,6,7))
    for mask,counts_g in zip(groups,counts,strict=True):
        avail=[i for i,x in enumerate(mask) if x]
        pos=0
        heads=[]
        for m in counts_g:
            heads.append({avail[(pos+j)%len(avail)] for j in range(m)})
            pos+=m
        need(tuple(map(len,heads))==counts_g and set.union(*heads)==set(avail),'head counts')
    rows=[]
    for price in charges:
        c=sum(verify(bits,price)[0] for bits in groups)
        need(c==max_cost(315,98,43,5,price),'sharp aggregate upper')
        rows.append(dict(per_call_in_pages=str(price),cost_full_fallback=str(315+price*5),
                         worst_optimal_over_aggregate_masks=str(c),guaranteed_saving=str(315+price*5-c)))
    return dict(tiny_mask_price_cases=checked,invalid_rejected=rejected,synthetic_scenarios=rows,
                constructed_group_union_sizes=[sum(g) for g in groups],auxiliary_head_counts=counts,
                scope='Fallback phase only. Assumes all five groups, 63 pages each, 98 checked pages in 43 runs. No storage or timing claim.')


if __name__=='__main__':print(json.dumps(demo(),sort_keys=True,indent=2))
