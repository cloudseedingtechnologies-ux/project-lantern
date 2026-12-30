"""Reconcile independently reconstructed rc2 ledger with prior owner inputs and new arithmetic."""
from collections import Counter
import csv, hashlib, json, pathlib, sys
P=pathlib.Path
D=P(__file__).resolve().parent
def need(b,desc):
    if not b:raise ValueError(desc)
def csvrows(f):
    with f.open() as s:return list(csv.DictReader(s))
def keyed(rows,fmt):
    d={(int(x['index']),x['stored_sha256'],x[fmt],int(x['fallback'])):x for x in rows}
    need(len(rows)==len(d),'duplicate key')
    return d
def main(root,results):
    new=keyed(csvrows(root/'reconciled/all-requests.csv'),'format')
    old=keyed(csvrows(D/'inputs/archived3708.csv'),'mode')
    watch=keyed(csvrows(D/'inputs/watch324.csv'),'mode')
    off=keyed(csvrows(D/'inputs/historical_off744.csv'),'mode')
    need(len(old)==3708 and old.keys()==new.keys(),'archive ids')
    for k,r in new.items():
        for a,b in [('query_sha256','query_sha256'),('wire_sha256','wire_sha256'),('rc1_request','archived_key'),
                    ('rc1_raw','archived_raw_sha256'),('proxy','archived_proxy'),('accuracy','archived_accuracy'),('fixture','fixture')]:
            need(r[a]==old[k][b],(k,a))
    need(set(watch)=={k for k,r in new.items() if r['rc1_full_pass_status']=='PASS'} and
         set(off)=={k for k,r in new.items() if r['feasible']=='PASS'and k[3]==0 and r['accuracy']!='PASS'},'baseline')
    controls=csvrows(results/'certificates/controls.csv')
    wit={(int(r['index']),r['stored_sha256'],r['mode'],fb)for r in controls for fb in (1,0) if r['offline_outcome']=='WITNESS'}
    need(wit=={k for k,r in new.items()if r['feasible']=='PASS'},'attainability')
    prior=csvrows(D/'inputs/Lantern_1164.csv')
    win={(int(r['fixture']),r['stored_sha256'],r['format'],{'on':1,'off':0}[r['fallback']])for r in prior}
    need(len(win)==len(prior)==1164 and win=={k for k in wit if new[k]['accuracy']!='PASS'},'earlier recoveries')
    gain={(int(r['index']),r['stored_sha256'],r['mode'],0)for r in controls if r['hypothetical_OFF_gain']=='1'}
    need(gain==set(off)=={k for k in win if k[3]==0},'conditional OFF set')
    wrongbound={k for k,r in new.items()if r['accuracy']=='PASS'and r['proxy']=='FAIL'}
    signzero={k for k,r in new.items()if r['signed_zero_refusal']=='1'}
    need(len(wrongbound)==len(signzero)==36 and not wrongbound&signzero,'separate sets')
    comp=json.loads((root/'reports/double-rounding.json').read_bytes())['controls']
    need({r['mode'] for r in comp if r['direct']!=r['via_binary64']}=={'FP32','BF16'},'two controls')
    # Minimal 64D counterexample for a nominal-only pass after BF16 delivery.
    # BF16 neighbors at h=259/256 are 258/256, 260/256. RN-even selects 260.
    shifted={int(r['index'])for r in controls if r['kind']=='shift'}
    carried={int(r['index'])for r in controls if int(r['carried_tokens'])}
    need(len(carried)==len(shifted)==192 and len(carried&shifted)==96,'carry sets')
    print(json.dumps(dict(archived_only=True,fresh_candidate_rows=None,matched_rows=len(old),matched_fields=7,
       watch324=len(watch),distinct_watch_settings=len({k[1:] for k in watch}),historical_off744=len(off),
       signed_zero_refusals=len(signzero),accurate_false_bounds=len(wrongbound),overlap=len(signzero&wrongbound),
       offline_witnesses=len(wit),previously_missed_and_attainable=len(win),projected_OFF_intersection=len(gain&set(off)),
       projected_OFF_symmetric_difference=len(gain^set(off)),shift_and_carry=len(carried&shifted),
       shift_only=len(shifted-carried),carry_only=len(carried-shifted),double_rounding_controls=len(comp),
       arithmetic_model='Fresh offline calculations conditioned on receipt identities. No native Build 4 or Build 5 verdicts.'),sort_keys=True,indent=2))
if __name__=='__main__':main(P(sys.argv[1]),P(sys.argv[2]))
