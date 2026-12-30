"""Derived tables and pairings. Never substitute one route's result for another's."""
import itertools,json
from fractions import Fraction as F
from collections import Counter,defaultdict
from pathlib import Path
import reference as R, metrics as M, records
from reference import need,rat,sha,line
from metrics import PASS,FAIL,NA,HOLD
def ordered(c):return dict(sorted(c.items()))
def count(rows):
    def n(**filters):
        return sum(all(str(r[k])==str(v) for k,v in filters.items()) for r in rows)
    result=dict(calls=len(rows),delivered=n(delivered=1),accurate=n(accuracy=PASS),wrong=n(accuracy=FAIL),refused=n(refusal=1),
            false_proxy=n(proxy=FAIL),accurate_false_proxy=n(accuracy=PASS,proxy=FAIL),
            accurate_proxy_bad_weights=n(accuracy=PASS,proxy=PASS,w_contains=FAIL),
            reversed=n(w_order=FAIL),weight_contained=n(w_contains=PASS),witness_pass=n(fixture_evidence=PASS),
            center_sum_one=n(w_sum_all_orders=PASS),center_nonunit=n(w_sum_all_orders=FAIL),center_uncertain=n(w_sum_all_orders=HOLD),
            no_legal_output=n(attainable=FAIL),wrong_despite_feasible=n(accuracy=FAIL,attainable=PASS),
            refused_despite_feasible=n(refusal=1,attainable=PASS),refused_unattainable=n(refusal=1,attainable=FAIL))
    need(result['accurate']+result['wrong']==result['delivered'] and result['calls']==result['delivered']+result['refused'],'disjoint totals')
    return result
def fallback_rows(rows):
    out=[]
    for x,y in zip(rows[::2],rows[1::2],strict=True):
        need(x['fallback']==1 and y['fallback']==0 and x['fixture']==y['fixture'] and x['mode']==y['mode'],'paired settings')
        out.append(dict(index=x['index'],mode=x['mode'],fixture=x['fixture'],on_key=x['key'],off_key=y['key'],
              on=x['accuracy'],off=y['accuracy'],on_proxy=x['proxy'],off_proxy=y['proxy'],
              new_refusal=int(x['delivered'] and y['refusal']),lost_accurate=int(x['accuracy']==PASS and y['accuracy']!=PASS),
              wrong_withheld=int(x['accuracy']==FAIL and y['refusal']),new_wrong=int(x['accuracy']!=FAIL and y['accuracy']==FAIL),
              newly_accurate=int(x['accuracy']!=PASS and y['accuracy']==PASS),
              still_wrong=int(x['accuracy']==FAIL and y['accuracy']==FAIL),
              both_refuse=int(x['refusal'] and y['refusal'])))
    return out
def equiv(rows):
    # All inactive squared norms are explicitly tested. Thus equality of
    # active coordinates after inverse transformation proves vector equality.
    need(all(r['z_other_norm2']=='0/1' and r['proxy_other_norm2']=='0/1' for r in rows if r['delivered']),'unexpected nonzero component')
    need(all(r['axis']==(63 if r['signed'] else 0) for r in rows),'signed map')
    groups=defaultdict(list)
    for r in rows:
        k=tuple(r[x] for x in ['family','m','b','S','d_exp','v','gap','amplitude','mode','fallback'])
        groups[k].append(r)
    res=[];summary=[]
    for j in range(1,6):
        pairs=[]
        for six in groups.values():
            need(len(six)==6 and six[0]['layout']=='original' and not six[0]['signed'],'layout cardinality')
            a,b=six[0],six[j]
            def mismatch(k):
                if a['delivered']!=b['delivered']:return 1
                return int(a['delivered'] and F(a[k])!=(-1 if b['signed'] else 1)*F(b[k]))
            rec=dict(base=a['key'],transformed=b['key'],index=b['index'],layout=b['layout'],signed=b['signed'],
                  mode=b['mode'],fallback=b['fallback'],both_delivered=int(a['delivered'] and b['delivered']),
                  decision_changed=int(a['delivered']!=b['delivered']),output_changed=mismatch('z_axis'),proxy_value_changed=mismatch('proxy_axis'),
                  route_changed=int(a['route']!=b['route']),reported_E_changed_including_diagnostics=int(a['E_pre']!=b['E_pre']),
                  final_level_changed=int(a['final_bits']!=b['final_bits']),accuracy_changed=int(a['accuracy']!=b['accuracy']),
                  containment_changed=int(a['proxy']!=b['proxy']),weight_verdict_changed=int(a['w_contains']!=b['w_contains']))
            res.append(rec);pairs.append(rec)
        summary.append(dict(layout=pairs[0]['layout'],signed=pairs[0]['signed'],pairs=len(pairs),
          **{k:sum(x[k] for x in pairs) for k in list(pairs[0])[7:]}))
    return summary,res
def tails(rowset,wobs):
    invln2=F(float.fromhex('0x1.71547652b82fep+0'))
    need(M.rounding(F('1.44269504088896340736'),'FP64')==invln2,'inv ln2 literal')
    # 397::exp_nonpos_f64_v68. This is a source-based trace for the midpoint.
    # Original build uses separate binary64 operations and no contraction.
    tiny=M.rounding(M.rounding(F('1e-308'),'FP64')*R.pow2(-1022),'FP64')
    need(tiny==0,'underflow padding')
    trace=[]
    for g in R.GAPS:
        r=next(x for x in rowset if x['gap']==rat(g) and x['amplitude']==rat(1<<20) and x['default'] and not x['signed'] and x['layout']=='original')
        fast=wobs[r['index']]['fast']['groups']['tail']
        k=None if g>=709 else int(M.rounding(M.rounding(-g*invln2,'FP64')-F(1,2),'FP64'))
        cut=g>=709 or k < -1022
        need(cut==(F(fast['mid'])==0),'cut and observed weight')
        trace.append(dict(index=r['index'],gap=rat(g),source_k=k,source_underflow_pad=rat(tiny),
                     source_branch='x <= -709' if k is None else 'k < -1022' if cut else 'polynomial',
                     weight_mid=fast['mid'],weight_radius=fast['radius'],status=r['route'],delivered=r['delivered'],
                     z=r['z_axis'],truth=[r['target_lo'],r['target_hi'],'open'],accuracy=r['accuracy'],proxy=r['proxy']))
    return trace
def derived(rows,data):
    wobs=[json.loads(x) for x in data['weights.jsonl'].splitlines()]
    prior=json.loads(data['v12-overlap.json'])
    dup=json.loads(data['duplicates.json'])
    unique=list({(x['stored_sha256'],x['mode'],x['fallback']):x for x in rows}.values())
    pairs=fallback_rows(rows)
    sym,symlines=equiv(rows)
    hist=lambda key:ordered(Counter(x[key] for x in rows))
    sub=[]
    for m,f in R.ROUTES:
        c=[x for x in rows if (x['mode'],x['fallback'])==(m,f)]
        sub.append(dict(mode=m,fallback=int(f),**count(c)))
    sd={}
    for label,fn in [('default',lambda x:x['default']),('untransformed',lambda x:not x['signed'] and x['layout']=='original'),
                     ('max',lambda x:x['family']=='max'),('tail',lambda x:x['family']=='tail'),
                     ('zero_control',lambda x:x['amplitude']=='0/1'),('fast',lambda x:x['route']=='fast'),
                     ('tier1b',lambda x:x['route']=='tier1b')]:
        sd[label]=count([x for x in rows if fn(x)])
    by_gap={rat(g):count([x for x in rows if x['gap']==rat(g)]) for g in R.GAPS}
    mx=[]
    for (m,b),S,d,v in itertools.product(R.BASE,(0,1<<26),R.DS,(1,-1)):
        cs=[x for x in rows if (x['m'],x['b'],x['S'],x['d_exp'],x['v'])==(m,b,S,d,v)]
        default=next(x for x in cs if x['default'] and x['layout']=='original' and not x['signed'])
        mx.append(dict(m=m,b=b,S=S,d_exp=d,v=v,default_z=default['z_axis'],default_E=default['E_pre'],
                  default_accuracy=default['accuracy'],default_proxy=default['proxy'],default_weight=default['w_contains'],**count(cs)))
    disagreements=[x for x in rows if x['accuracy']==PASS and x['proxy']==FAIL]
    fields=('index','fixture','mode','fallback','key','axis','target_lo','target_hi','z_axis','proxy_axis','E_pre',
            'b_weight','accuracy','proxy','w_contains','w_order','w_sum','reversed_weights')
    subset=[{k:x[k] for k in fields} for x in disagreements]
    # Keep route-specific conditions for every row, including every refusal.
    summary=dict(all=count(rows),unique_input_settings=count(unique),scope=sd,by_mode=sub,by_gap=by_gap,
         prior_matching_settings=sum(6 for x in prior if x['identical']),
         repeated_input_groups_equal=sum(x['identical'] for x in dup),
         comparisons=len(pairs),fallback_disabled={k:sum(x[k] for x in pairs) for k in list(pairs[0])[9:]},
         transform_checks=sym,verdict_counts={k:hist(k) for k in
           ['route','accuracy','proxy','link1','link2','link2_Vs','link3','link4','pre_sum','output_diagnostic','box_03',
            'link2_all_orders','link3_all_orders','link4_all_orders','w_contains','w_proof','w_repr','w_order','w_radius_contains',
            'w_normalization_feasible','w_sum_exact','w_sum_all_orders','format','record_binding',
            'native_standalone_proof','fixture_evidence']},
         basis_matching=sum(x['tier1b']['reconstruction']['basis_centers_matching'] for x in wobs),
         basis_count=132*len(wobs),candidate_comparison='PENDING',real_V72='HOLD')
    return {'summary.json':(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode(),
            'modes.csv':records.csv_blob(sub),'maxima.csv':records.csv_blob(mx),
            'fallback-pairs.csv':records.csv_blob(pairs),'transform-pairs.csv':records.csv_blob(symlines),
            'accurate-false-bound.csv':records.csv_blob(subset),'tail-transition.json':line(tails(rows,wobs))}

