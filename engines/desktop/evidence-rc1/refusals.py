"""Post-capture investigation. Never turns a refused request into a delivered row."""
from fractions import Fraction as F
from collections import Counter
from math import isqrt
import json
import reference as R,metrics as M,records
from reference import pow2,need,rat
from metrics import PASS,FAIL
U=pow2(-1074)

def sqrt_up_subnormal_units(s):
    """The 397 sqrt_up routine on s least-subnormal units, via one integer root."""
    if s==0:return F(0)
    e=(s.bit_length()-1-1074)//2
    step=e-52
    n=s<<(-1074-2*step)
    t=isqrt(n)
    inc=(4*n>(2*t+1)**2)
    # Exact tie is impossible, since the left side is a multiple of four.
    return (t+int(inc)+2)*pow2(step)

def inspect(rows,weight_lines):
    observations=[json.loads(b) for b in weight_lines.splitlines()]
    g=rat(F(708)+F(190,256))
    report=[]
    for r in rows:
        if r['gap']!=g or not r['refusal']:continue
        need(r['accuracy']==r['proxy']=='NA' and r['status']==3,'no returned answer')
        # With one page, 407 returns status 3 only at the all-exact level.
        # The fast budget is retained when all alternatives fail. V has a
        # single nonzero component. Rebuild only this final fast multiplication.
        w=F(observations[r['index']]['fast']['groups']['tail']['mid'])
        a=F(r['amplitude'])*(-1 if r['signed'] else 1)
        c=r['axis']
        need(w>0 and w<pow2(-1022) and a!=0 and w%U==0,'tail source')
        q=w*a
        p=M.rounding(q,'FP64')
        nz=(p==0 and q<0)
        if p==0:need(0<abs(q)<U/2,'strict underflow')
        # At 407:173, -0 compares equal to 0 and retains its sign. At 236
        # the top 12 bits are tested together, including the sign bit.
        flag=(abs(p)>=pow2(-1022) or nz)
        pow_two=(abs(a)==pow2(M.floorlog(abs(a))))
        if flag and pow_two:
            units=0
        else:
            need(abs(p)<pow2(-1022),'subnormal product branch')
            # round_err returns U, add_up(0,U) gives 3U. The square
            # underflows to 0, mul_up adds 2U, then each remaining
            # add_up adds another 2U, including the active coordinate.
            need(9*U**2<U/2,'square underflow')
            units=2+2*(64-c)
        B=F(r['b_arith'])
        predicted=sqrt_up_subnormal_units(units)
        need(predicted==B,'arithmetic budget reconstruction')
        gap=abs(q-p)
        violation=gap>B
        need(violation==nz,'negative zero diagnosis')
        E=F(r['E_pre'])
        target=F(r['target_lo']),F(r['target_hi'])
        proxy_test=M.contains(target,p-E,p+E)
        # For a nonzero unshrunk FP64 return the mathematical Box-03
        # test is 11*E <= |p|, exactly, at tolerance 1/10.
        self_ball=p!=0 and 11*E<=abs(p)
        need(not p or abs(p)<pow2(-591),'small output grid')
        report.append(dict(index=r['index'],key=r['key'],mode=r['mode'],fallback=r['fallback'],layout=r['layout'],
              axis=c,signed_amplitude=rat(a),weight_units=int(w/U),exact_product=rat(q),
              inferred_fast_product=rat(p),inferred_negative_zero=int(nz),arithmetic_error=rat(gap),
              square_hi_units=units,reported_arith=rat(B),arithmetic_underbound=int(violation),
              modeled_E_contains=proxy_test,unshrunk_fp64_box_if_applicable=(
                  M.status(self_ball) if r['mode']=='FP64' and p else 'NA'),delivered=0))
    need(len(report)==432,'lower transition refusals')
    hist=Counter(t['unshrunk_fp64_box_if_applicable'] for t in report)
    d=dict(scope='Post-capture source reconstruction only. No refused output counted as a delivery.',
         refused_at_lower_transition=len(report),arithmetic_budgets_reproduced=len(report),
         inferred_negative_zero=sum(t['inferred_negative_zero'] for t in report),
         individual_arithmetic_underbounds=sum(t['arithmetic_underbound'] for t in report),
         reported_E_covers_inferred_proxy=sum(t['modeled_E_contains']==PASS for t in report),
         reconstructed_nonzero_fp64_box_sufficient=hist[PASS],reconstructed_nonzero_fp64_box_insufficient=hist[FAIL])
    return {'refusal-diagnostics.csv':records.csv_blob(report),'refusal-summary.json':R.line(d)}

