"""Exact reconstruction of the 407 Q112 branch on these gaps, and public FP64 helper checks."""
from fractions import Fraction as F
from functools import lru_cache
from collections import Counter
from reference import need,Q112,rat
from metrics import contains,status,rounding,combine,PASS,FAIL,HOLD,NA
TOP=1<<128

@lru_cache(None)
def qexp(g):
    # Domain-limited translation of 407 lines 1075-1125 using unbounded integers.
    # At every positive, non-huge test gap, floor(g*Q)/Q exceeds 700.
    # The original exp routine then returns [0,1] in Q112. For a wrapped
    # zero it returns [Q,Q]. Keep both facts even when their endpoints cross.
    need(0<=g<=65536,'fixture gap')
    if g==0:return Q112,Q112,'exact_max',0,0
    if g>=65536:return 0,1,'huge_shortcut',None,None
    L=int(g*Q112)
    U=-((-g*Q112)//1)
    need(700*Q112<L<TOP and U<=TOP,'Q112 domain')
    # 407 kLn2Q112Hi < one. The integer quotient therefore exceeds 113.
    return (Q112 if U==TOP else 0),1,('ceil_overflow' if U==TOP else 'representable'),L,U
def qcenters(groups,gaps,unit,early_read=False):
    mapping=dict(zip(groups,gaps))
    need(all(mapping[g]==x for g,x in zip(groups,gaps)),'group gaps')
    exps={g:qexp(x) for g,x in mapping.items()}
    lo=max(Q112,sum(exps[t][0] for t in groups))
    hi=sum(exps[t][1] for t in groups)
    need(0<lo<1<<127 and 0<hi<1<<127,'sum width')
    q={};diagnostic={}
    for t,(a,b,why,low,high) in exps.items():
        need(a<=hi and b<=lo,'division domain')
        l=(a*Q112)//hi
        h=(b*Q112+lo-1)//lo
        # The ex_hi read in 407 has an unspecified order relative to the
        # function call. An earlier read sees the initial false on exact ratios.
        exact=(b*Q112)%lo==0
        h+=int(early_read and exact)
        c=(l+h)//2
        rad=max(0,h-c,c-l)
        q[t]=(F(c,Q112),F(l,Q112),F(h,Q112),F(rad,Q112))
        diagnostic[t]=dict(gap=rat(mapping[t]),branch=why,gap_q_floor=low,gap_q_ceiling_mathematical=high,
            exact_high_division=exact,gap_q_ceiling_machine=None if high is None else high%TOP,
            exp_q_lo=a,exp_q_hi=b,weight_q_lo=l,weight_q_hi=h,weight_q_mid=c,reported_radius_q=rad)
    checks=[rounding(q[t][0],'FP64')==w for t,w in zip(groups,unit)]
    count=Counter(groups)
    extra=dict(denominator=Q112,exp_sum_lo=lo,exp_sum_hi=hi,
        ceil_overflow_tokens=sum(count[t] for t,x in exps.items() if x[2]=='ceil_overflow'),
        reversed_exp_tokens=sum(count[t] for t,x in exps.items() if x[0]>x[1]),
        sums_ordered=lo<=hi,by_group=diagnostic,basis_centers_matching=sum(checks),
        basis_disagreements=[i for i,x in enumerate(checks) if not x])
    return q,extra

def evaluate(groups,gaps,g,truth):
    q,extra=qcenters(groups,gaps,g['unit'])
    fast={}
    for name,m,r in zip(groups,g['mu'],g['rho']):
        record=(m,m-r,m+r,r)
        need(fast.setdefault(name,record)==record,'unequal observations within equal-logit group')
    fast_eval=check(groups,fast,truth)
    tier_eval=check(groups,q,truth,extra)
    alt,diag=qcenters(groups,gaps,g['unit'],True)
    variant=check(groups,alt,truth,diag)
    tier_eval['read_before_call']=variant
    tier_eval['orders_agree']={k:tier_eval[k]==variant[k] for k in
        ['ordered','representable','containment','center_radius_containment','center_normalized','feasible_normalization']}
    tier_eval['midpoint_mass_envelope']=[tier_eval['center_sum'],variant['center_sum']]
    tier_eval['all_orders_have_nonunit_mass']=not (F(tier_eval['center_sum'])<=1<=F(variant['center_sum']))
    tier_eval['all_orders_inverted_tokens']=sum(alt[t][1]>alt[t][2] for t in groups)
    tier_eval['alternative_distinguishable_by_basis']=diag['basis_centers_matching']<132
    return [(fast,fast_eval),(q,tier_eval)]

def check(groups,cls,truth,extra=None):
    sizes=Counter(groups)
    n_bad=n_rev=n_missing=n_rad_bad=0
    mass=lower=upper=F(0)
    per={}
    for tag,(m,l,h,r) in cls.items():
        n=sizes[tag]
        need(0<=m<=1 and r>=0,'weight midpoint and radius')
        coverage=contains(truth[tag],l,h) if l<=h else FAIL
        reported=contains(truth[tag],m-r,m+r)
        n_bad+=n*(coverage==FAIL)
        n_missing+=n*(coverage==HOLD)
        n_rev+=n*(l>h)
        n_rad_bad+=n*(reported==FAIL)
        mass+=n*m
        # Feasibility is about intervals intersected with the probability simplex.
        lower+=n*max(l,0);upper+=n*min(h,1)
        per[tag]=dict(count=n,mid=rat(m),lower=rat(l),upper=rat(h),radius=rat(r),order=status(l<=h),
            true_weight=coverage,center_radius=reported)
    rep_ok=not extra or extra['ceil_overflow_tokens']==0
    ordered=n_rev==0 and (not extra or extra['reversed_exp_tokens']==0 and extra['sums_ordered'])
    basis=PASS if not extra or extra['basis_centers_matching']==132 else FAIL
    usable=rep_ok and ordered and basis==PASS
    cov=FAIL if n_bad else HOLD if n_missing else PASS
    rad=combine(*(p['center_radius'] for p in per.values()))
    feasible=status(lower<=1<=upper) if usable else NA
    return dict(groups=per,representable=status(rep_ok),ordered=status(ordered),reversed_weight_tokens=n_rev,
         failed_weight_tokens=n_bad,undecided_weight_tokens=n_missing,failed_center_radius_tokens=n_rad_bad,
         containment=cov,center_radius_containment=rad,center_sum=rat(mass),center_normalized=status(mass==1),
         feasible_normalization=feasible,interval_sum=[rat(lower),rat(upper)] if usable else None,
         basis_consistency=basis if extra else NA,
         proof=combine(status(rep_ok),status(ordered),cov,rad,feasible,basis),
         source='407 Q112 reconstruction + basis observation' if extra else '407 public FP64 midpoint and radius',
         reconstruction=extra)
