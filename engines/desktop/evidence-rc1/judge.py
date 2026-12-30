"""Frozen claim separation and record binding. No pass by refusal or missing witness."""
from fractions import Fraction as F
from functools import lru_cache
import reference as R
import wire, metrics as M, weights
from metrics import PASS,FAIL,HOLD,NA,status,combine
from reference import need,sha,line,rat,interval
from sources import PINS,CARBON
FIELDS=('link1','link2','link2_Vs','link3','link4','output_diagnostic','pre_sum','proxy','box_03')
ROUTE={0:'fast',1:'uniform',2:'tier1b',3:'refused'}
def identity(s,r,src,ev):
    return dict(source=src,stored=ev['stored_sha256'],wire=ev['wire_sha256'],query=ev['query_sha256'],
             contract='411-A1',scale='1/1',tau='1/10',heads=1,hot=4,cold=128,gram=False,
             fixture=R.label(s),mode=r['mode'],fallback=r['fallback'])
def seal(s,r,ev,ref_sha,witness,src):
    k=identity(s,r,src,ev)
    # Raw line binds program status, budgets and the two exact 64-vectors.
    # Also bind interpretation of these bytes, the reference and witness.
    key=sha(line(k))
    body=dict(key=key,native_row=r['raw_sha256'],delivered=r['ok'],status=r['status'],
              z=[rat(x) for x in r['z']],y=[rat(x) for x in r['y']],budget=list(map(rat,r['budget'])))
    answer=sha(line(body))
    proof=dict(key=key,answer=answer,reference=ref_sha,weight_witness=witness,helpers=ev['helpers_sha256'])
    return dict(key=key,answer=answer,proof=sha(line(proof)))
def binding(expected,candidate):
    if not isinstance(candidate,dict):return HOLD
    if any(k in candidate and candidate[k]!=v for k,v in expected.items()):return FAIL
    if any(k not in candidate for k in expected):return HOLD
    return PASS if set(expected)==set(candidate) else FAIL
def eligible(is_return,claims,proof):
    if not is_return:return 'NO_DELIVERY'
    return M.certificate(claims,proof)
def make_case(i,s,g,src=PINS[CARBON][1]):
    ev=wire.evidence(g)
    ref=R.info(s)
    reference_hash=sha(line(ref))
    need(ev['stored_sha256']==ref['stored_sha256'] and ev['query_sha256']==ref['query_fp32_sha256'],'reference association')
    c,target,truth=R.reference(s)
    tags=[item[3] for item in R.canonical(s)]
    obs=weights.evaluate(tags,g['gaps'],g,truth)
    check=dict(index=i,fixture=R.label(s),physical_weight_class=tags,fast=obs[0][1],tier1b=obs[1][1])
    check_sha=sha(line(check))
    seals=[seal(s,r,ev,reference_hash,check_sha,src) for r in g['rows']]
    entry=dict(index=i,fixture=R.label(s),source=src,raw=ev,reference_sha256=reference_hash,
               weights_sha256=check_sha,records=seals)
    return entry,check,obs
def judgements(s,g,entry,check,obs,expected):
    need(expected==entry,'row or proof did not match locked record')
    c,target,truth=R.reference(s)
    vs=[row.get(c,F(0)) for row in g['vectors']]
    tags=check['physical_weight_class']
    wire_pk=g['wire']
    for j,r in enumerate(g['rows']):
        rec=entry['records'][j]
        just=binding(expected['records'][j],rec)
        route=ROUTE[r['status']]
        budget=r['budget']
        mode=r['mode'];f=r['fallback'];ok=r['ok']
        att,nearest=M.attainable(target,mode)
        row=dict(index=entry['index'],fixture=entry['fixture'],family=s['family'],layout=s['layout'],signed=int(s['signed']),
            m=s.get('m',''),b=s.get('b',''),S=s.get('S',''),d_exp=s.get('d_exp',''),v=s.get('v',''),
            gap=s.get('gap',''),amplitude=s.get('amplitude',''),mode=mode,fallback=int(f),default=int(mode=='FP64' and f),
            key=rec['key'],stored_sha256=entry['raw']['stored_sha256'],raw_sha256=r['raw_sha256'],
            reference_sha256=entry['reference_sha256'],route=route,status=r['status'],delivered=int(ok),
            refusal=int(not ok),box01=int(r['box01']),first_bits=r['first_bits'],final_bits=r['final_bits'],
            fetch_mask=r['fetch_mask'],axis=c,target_lo=rat(target[0]),target_hi=rat(target[1]),
            target_kind='point' if target[0]==target[1] else 'open',
            attainable=att,nearest=nearest,record_binding=just,proof_id=rec['proof'],
            native_standalone_proof='not_exported' if ok else NA,
            budget_scope='claimed' if ok else 'refusal_diagnostic')
        row.update(zip(['b_repr','b_weight','b_prog','b_arith','b_output','E_pre'],map(rat,budget)))
        row.update({k:NA for k in ('format','accuracy','z_axis','proxy_axis','z_other_norm2','proxy_other_norm2',
            'relative_error_squared_bounds','weighted','progressive','w_repr','w_order','w_contains','w_radius_contains',
            'w_sum','w_sum_exact','w_normalization_feasible','w_proof','proof_available','invalid_weights','reversed_weights',
            'gap_overflows','proof_source','basis_consistency','bounded_return','fixture_evidence','w_sum_upper','w_sum_all_orders','w_order_all_orders',
            'link2_all_orders','link3_all_orders','link4_all_orders','weighted_min','weighted_max',*FIELDS)})
        row['fixture_evidence']='NO_DELIVERY'
        if not ok:
            need(not r['z'] and not r['y'],'empty refusal')
            yield row
            continue
        need(r['status'] in (0,2),'unexpected route for nonuniform input')
        z,y=r['z'],r['y']
        chosen,w=obs[int(r['status']==2)]
        centers=[chosen[t][0] for t in tags]
        progressive=vs[:4]+list(wire.decoded(wire_pk[1],tuple(wire_pk[3:]),c,r['final_bits']))
        weighted=sum((a*b for a,b in zip(centers,vs) if a and b),F(0))
        wp=sum((a*b for a,b in zip(centers,progressive) if a and b),F(0))
        prog_target=M.progressive_target(s,tags,progressive,truth)
        vals=M.link_claims(c,target,y,z,budget,weighted,wp,prog_target)
        lo={t:data[0] for t,data in chosen.items()}
        hi=lo if r['status']==0 else {t:F(d['mid']) for t,d in w['read_before_call']['groups'].items()}
        env=M.envelope_claims(c,target,y,budget,tags,vs,progressive,lo,hi)
        row.update(env)
        row['w_sum_upper']=w['center_sum'] if r['status']==0 else w['midpoint_mass_envelope'][1]
        row['w_sum_all_orders']=w['center_normalized'] if row['w_sum_upper']==w['center_sum'] else (FAIL if w['all_orders_have_nonunit_mass'] else HOLD)
        row['w_order_all_orders']=w['ordered'] if r['status']==0 or w['orders_agree']['ordered'] else HOLD
        acc=M.delivery(target,c,z)
        form=M.format_ok(z,mode)
        row.update(vals)
        row.update(accuracy=acc,format=form,z_axis=rat(z[c]),proxy_axis=rat(y[c]),
            z_other_norm2=rat(M.norm2(z)-z[c]**2),proxy_other_norm2=rat(M.norm2(y)-y[c]**2),
            relative_error_squared_bounds=R.dump(M.rel_interval(target,c,z)),weighted=rat(weighted),progressive=rat(wp),
            w_repr=w['representable'],w_order=w['ordered'],w_contains=w['containment'],
            w_radius_contains=w['center_radius_containment'],w_sum=w['center_sum'],w_sum_exact=w['center_normalized'],
            w_normalization_feasible=w['feasible_normalization'],w_proof=w['proof'],
            invalid_weights=w['failed_weight_tokens'],reversed_weights=w['reversed_weight_tokens'],
            gap_overflows=w['reconstruction']['ceil_overflow_tokens'] if r['status']==2 else 0,
            proof_source='public_fast_helper' if r['status']==0 else 'integer_reconstruction_plus_basis',
            proof_available='budget_plus_observer',basis_consistency=w['basis_consistency'])
        # 'bounded_return' independently checks the reported ball and exact Box-03.
        # 'fixture_evidence' requires a consistent packet/claim witness as well.
        # The printed diagnostic b_output is not an addend of E_pre.
        # The midpoint sum is reported separately from feasible normalization.
        row['bounded_return']=combine(form,vals['proxy'],vals['box_03'])
        row['fixture_evidence']=eligible(ok,dict(format=form,accuracy=acc,weight_witness=w['proof'],**vals),just)
        yield row
