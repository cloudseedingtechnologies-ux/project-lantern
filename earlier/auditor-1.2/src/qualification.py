"""Run the small deterministic qualification, independently of the long arithmetic study."""
from pathlib import Path
import json
from types import FunctionType
import audit
import sources
import references
import controls12
import check32
import archived32
import oracle12
import lineage
import linkage
import timing
import lantern12
import extended
import routes12
from audit import need, dump


def cross_version(work):
    # Both callers check the v1.1 control source before running this suite.
    import baseline_controls
    work.mkdir()
    rows=baseline_controls.tests(work)
    changed=[r for r in rows if not r['pass']]
    need(len(rows)==82 and len(changed)==1,'inspect changed v1.1 expectations')
    case=changed[0]
    need(case['id']=='substituted observer against detached custody','unregistered compatibility difference')
    case['expected_v11']=case['expected']
    case['matches_v11']=case['pass']
    case['why']='Submitted bytes independently fail. Detached observer conflicts. No delivery credit.'
    case['expected']=dict(transfer='PASS',agreement='FAIL',numerical='FAIL',accept=False)
    case['pass']=audit.equal(case['expected'],case['actual'])
    return rows


def compatibility(frozen,work,current):
    """Replay the same frozen control code with v1.1 input construction only.

    A private namespace binds the source's example factory to the supported
    v1.1 profile, leaving the imported module and the producer untouched.
    Compare old expected fields separately from secondary observed fields.
    """
    import baseline_controls
    make=FunctionType(baseline_controls.tests.__code__,
                      dict(vars(baseline_controls),example=lambda:audit.example(audit.V11)))
    work.mkdir()
    upgraded=make(work)
    entries=[]
    for old,new,native in zip(frozen,upgraded,current,strict=True):
        label=old['id']
        need(label==new['id']==native['id'] and audit.equal(old['expected'],new['expected']),'control identity')
        need(audit.equal(new['actual'],native['actual']) and
             audit.equal(new.get('observed'),native.get('observed')),'profile divergence / '+label)
        metric=old['actual']
        explicit=type(metric) is dict and 'accept' in metric
        pa,pb=old.get('observed',{}),new.get('observed',{})
        need(set(pa)==set(pb),'different gate inventory')
        changes={k:[pa[k],pb[k]] for k in pa if pa[k]!=pb[k]}
        entries.append(dict(id=label,prior=metric,updated=new['actual'],selected_equal=audit.equal(metric,new['actual']),
             acceptance_field=explicit,acceptance_changed=explicit and metric['accept']!=new['actual']['accept'],
             full_gate_record=bool(pa),observed_changes=changes))
    differences={e['id']:e['observed_changes'] for e in entries if e['observed_changes']}
    need(differences=={
      'consumer record absent':{'certificate':['PASS','HOLD'],'resources':['PASS','HOLD']},
      'substituted observer against detached custody':{'downstream':['HOLD','PASS'],'numerical':['HOLD','FAIL']},
      'hidden completion exceeds i16':{'resources':['PASS','HOLD']},
      'missing work':{'deadline':['PASS','HOLD']},
      'logical order disagrees with clock':{'deadline':['PASS','FAIL']}},'compatibility table changed')
    facts=dict(v11_original=248,v11_controls_rerun_with_new_receiver=len(entries),
               identical_expected=sum(e['selected_equal'] for e in entries),
               changed_scope=sum(not e['selected_equal'] for e in entries),
               gate_records=sum(e['full_gate_record'] for e in entries),different_gate_records=len(differences),
               explicit_acceptance_fields=sum(e['acceptance_field'] for e in entries),
               acceptance_changes=sum(e['acceptance_changed'] for e in entries),
               v11_bridge_matches_v12_on_selected_fields=True)
    need([facts[k] for k in ('v11_controls_rerun_with_new_receiver','identical_expected','gate_records',
          'explicit_acceptance_fields','acceptance_changes')]==[82,81,65,48,0],'compatibility counts')
    return dict(summary=facts,changes=differences,rows=entries)


def build(root,work):
    """Original archive mode. Require the complete pinned input packages and logs."""
    from study import verify as study_readback
    info,raw=sources.inventory(root)
    file='evidence/results/controls.json'
    _,selected=sources.unpack_checked(sources.BASELINE,(root/'inputs'/sources.BASELINE).read_bytes(),take=[file])
    frozen=json.loads(selected[file])['integrated']
    readback=study_readback.validate()
    out=run_controls(root,work,raw,readback,frozen)
    dump(out/'sources.json',info)
    dump(out/'arithmetic.json',readback)
    return out


def run_controls(root,work,raw,readback,frozen):
    """Common qualification for verified archive inputs or public reconstruction."""
    out=work/'results'
    out.mkdir()
    preregistered=json.loads((root/'evidence/extended-plan.json').read_bytes())
    need(all(preregistered[k]==v for k,v in extended.plan().items()),'long study sources changed')
    historical=archived32.evaluate(raw,root/'evidence/astra-heads-local.json')
    dump(out/'archive32.json',historical)
    ordered,order_study=check32.orders(raw)
    for method in order_study.values():
        for item in method['rows']:
            source=historical['rows'][item['trial']]
            state=source['forced_shift' if item['shifted'] else 'base']
            need(item['verdict']==state['result'] and item['winner']==state['label'] and
                 item['target']==source['target_label'],'order proof and signed polynomial disagree')
    dump(out/'orders.json',order_study)
    native=lantern12.native()
    dump(out/'w142.json',native)
    routed=lantern12.router()
    for name in ('defaults','routes'):
        dump(out/(name+'.json'),routed[name])
    astra=references.original(root)
    matrix=references.exhaustive()
    stress=controls12.linkage_campaign()
    dump(out/'references.json',dict(historical_and_native=astra,grid=matrix))
    dump(out/'mixed-chronology.json',stress)
    time=timing.tests()
    dump(out/'timing.json',time)
    controls=dict(
        anchors=astra,
        head_and_time=controls12.integrated(),
        finite=controls12.finite(),
        file_recovery=controls12.file_controls(work/'transport'),
        bad_captures=controls12.capture_controls(root),
        routed=routes12.controls(root,routed),
        routed_format=routes12.malformed(root),
        independent_integer=oracle12.tests(),
        archived_fp32=ordered,
        work_graph=lineage.tests(),
        linkage=linkage.tests(),
        time=time['controls'],
        original_controls_new_receiver=cross_version(work/'original-controls'))
    counts={k:dict(total=len(v),matched=sum(r['pass'] is True for r in v)) for k,v in controls.items()}
    dump(out/'controls.json',controls)
    comp=compatibility(frozen,work/'compat-11',controls['original_controls_new_receiver'])
    dump(out/'compatibility.json',comp)
    examples=work/'examples'
    examples.mkdir()
    views={}
    for case in lantern12.SCENARIOS:
        directory=examples/case
        audit.store(directory,references.fixtures(case))
        receipt=audit.audit(directory/'submission',directory/'custody/pins.json')
        dump(directory/'result.json',receipt)
        views[case]=dict(verdicts=receipt['verdicts'],evidence=receipt['evidence'],
                         certified=receipt['certified_numerical_acceptance'])
    need([k for k,v in views.items() if v['certified']]==['clean','equality'],'illustration verdicts')
    need(views['missing-conflict']['verdicts']['certificate']=='FAIL' and
         views['missing-conflict']['evidence']['proof_verification']=='HOLD','contradiction disappeared')
    legacy_example=work/'bridge'
    audit.store(legacy_example,audit.example(audit.V11))
    result=audit.audit(legacy_example/'submission',legacy_example/'custody/pins.json')
    need(result['certified_numerical_acceptance'],'v1.1 read-only bridge')
    dump(out/'bridge.json',result)
    summary=dict(release='1.2.0',real_V72='HOLD',scope='offline synthetic receiver verification',
        counts=counts,named_controls=sum(d['total'] for d in counts.values()),
        matched=sum(d['matched'] for d in counts.values()),
        reference_grid={k:matrix[k] for k in ('cases','matched','counts','probes_sha256')},
        chronology_grid={k:stress[k] for k in ('cases','matched','seed','probes_sha256')},
        compatibility=comp['summary'],
        archived_heads=historical['summary'],
        order_study={k:{j:v[j] for j in ('reported','all_schedules')} for k,v in order_study.items()},
        direct_helpers={k:{j:v[j] for j in ('counts','unit_scale_wrong','contract_conditional_wrong',
                         'unsupported_ceilings','astra_tier_cases_matched')} for k,v in native['variants'].items()},
        gap={k:{j:v[j] for j in ('cases','false_acceptances','correct_acceptances')} for k,v in native['two_token'].items()},
        router={key:{k:{j:v for j,v in row.items() if j not in ('inputs','rows')}
                              for k,row in routed[key].items()} for key in ('defaults','routes')},
        clean_example=views['clean'],other_examples={k:v for k,v in views.items() if k!='clean'},
        long_study={k:v for k,v in readback.items() if k!='by_family'})
    summary['all_expected']=(summary['named_controls']==summary['matched'] and
        all(x['cases']==x['matched'] for x in (matrix,stress)) and
        matrix['cases']==4896 and matrix['counts']['retained_known_conflicts']==36 and
        matrix['counts']['retained_extra_field_conflicts']==36 and stress['cases']==880)
    dump(out/'summary.json',summary)
    need(summary['all_expected'],'unexpected decisions, preserve workspace and inspect mismatches')
    return out

