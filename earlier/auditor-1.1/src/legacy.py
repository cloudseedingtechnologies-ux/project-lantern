"""Read-only compatibility with the frozen 1.0.0 API. Never executes a submitted file."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import runpy, json
from audit import GATES, HOLD, PASS, FAIL, NA, sha, equal, need, ERRORS

@lru_cache(None)
def original():
    script=Path(__file__).resolve().parents[1]/'compat/lantern_v1.py'
    need(sha(script.read_bytes())=='fb3e840fd357e15143a11eec90a6885dbf31944caeb1a24e945779b8faa71597','legacy source pin')
    return runpy.run_path(str(script))

def evaluate(path,pins):
    v1=original()
    r=v1['safe_audit'](path,pins)
    g=dict.fromkeys(GATES,HOLD)
    try:
        g['transfer']=PASS if equal(v1['hashes'](path,v1['SET']),v1['js'](path/'checksums.json')) else FAIL
    except ERRORS:
        g['transfer']=FAIL
    g['downstream']=NA
    return dict(scope='lantern/1 • historical conditional decision preserved separately',verdicts=g,
                original=r,certified_numerical_acceptance=False,
                reasons=['v1 lacks the full return, build and proof record. Original observer pins may share custody.'])

def test(root):
    rows=[]
    for path in sorted((root/'fixtures').iterdir()):
        if not path.is_dir():
            continue
        r=evaluate(path,path/'observer-pins.json')
        v=r['original']
        expected=json.loads((path/'result.json').read_bytes())
        expected_pass=expected['has_qualified_point']
        exact=equal(expected,v)
        rows.append(dict(case=path.name,expected=dict(status=expected['status'],point=expected_pass,certificate=HOLD),
            actual=dict(status=v['status'],point=v['has_qualified_point'],certificate=r['verdicts']['certificate']),
            historical_reason=v.get('reason'),historical_false_accept=path.name=='colluding_observer' and v['has_qualified_point'],
            v11=r['verdicts'],exact_result_match=exact,**{'pass':exact and r['verdicts']['certificate']==HOLD}))
    return dict(rows=rows,original_status=dict(Counter(r['actual']['status'] for r in rows)),
                **{'pass':len(rows)==52 and all(r['pass'] for r in rows) and sum(r['historical_false_accept'] for r in rows)==1})


def phase_probe(root,work):
    """Vary only producer-owned phases for the 1,000 events in 0-Dense."""
    import shutil
    ref=root/'fixtures/valid'
    v1=original()
    original_report=json.loads((ref/'result.json').read_bytes())
    rows=[]
    for ms in (0,250,1550):
        folder=work/f'variant-{ms}'
        folder.mkdir()
        for k in ('plan.json','runs.jsonl','witness.jsonl'):
            shutil.copyfile(ref/k,folder/k)
        changed=0
        with (folder/'events.jsonl').open('xb') as dst, (ref/'events.jsonl').open('rb') as src:
            for line in src:
                event=json.loads(line)
                if event['run_id']=='0-Dense':
                    changed+=1
                    begin=event['start_ns']
                    event['busy_ns']=ms*1000
                    event['spans']=[] if not ms else [dict(name='fallback',start_ns=begin,finish_ns=begin+ms*1000)]
                    line=v1['canonical'](event)+b'\n'
                dst.write(line)
        v1['seal'](folder)
        actual=v1['safe_audit'](folder,ref/'observer-pins.json')
        expected=[1000,True,True,ms*1000000,900000]
        a=next((r for r in actual.get('runs',[]) if r['run_id']=='0-Dense'),{})
        seen=[changed,actual.get('has_qualified_point'),all(equal(actual.get(k),original_report[k]) for k in
              ('comparisons','highest_observed')),a.get('span_ns_by_name',{}).get('fallback',0),
              a.get('traffic_and_time',{}).get('fallback_ns')]
        rows.append(dict(id='v1_fallback_'+str(ms),expected=expected,actual=seen,
            fields=['changed_events','original_point','same_ranking','producer_fallback_ns','witness_fallback_ns'],
            **{'pass':seen==expected}))
    return rows
