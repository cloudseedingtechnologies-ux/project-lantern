"""Apply the optional checker's accuracy criterion to prior independent synthetic controls."""
from collections import Counter
import json,struct
from fractions import Fraction as F
from sealed import sha,need
import five

def run_bank(root):
    folder=root/'checks/fixture_bank'
    bank=(folder/'cases.json').read_bytes()
    need(sha(bank)=='dd5fb80bcf0f628d9fd419810c7b1c68a326550627268c0c9c4e05d1cbc79f37','case bank')
    baseline=json.loads((root/'development/first_interval_attempt.json').read_bytes())
    need(sha((root/'development/first_interval.py').read_bytes())==baseline['method_sha256'],'initial attempt digest')
    entries=json.loads(bank)
    detail=[]; tally=Counter(); changed=[]
    for test in entries:
        f=test['name']
        r=(folder/(f+'.rkv')).read_bytes()
        z=(folder/(f+'.z64le')).read_bytes()
        need(sha(z)==test['proposed_output_sha256'] and sha(r)==test['rkv1_sha256'],'case pair')
        m=dict(T=132,H_q=1,H_kv=1,layer_idx=0,cold_pages=1,bytes=33952,sha256=test['rkv1_sha256'])
        five.validate(m,r)
        y=list(map(F,struct.unpack('<64d',z)))
        _kv,q,k,v=five.split(r,m,0)
        for p in (96,192,384):
            box=five.enclose(q,k,v,p)
            decision=five.compare(box,y,y,(0,0))['relative_10_percent']
            if decision!='HOLD':break
        label=test['decisions']['FP64']['status']
        need(decision==label and label!='HOLD','accuracy '+f)
        prior=next(x for x in baseline['cases'] if x['case']==f)
        if decision!=prior['observed_initial']: changed.append(f)
        tally[decision]+=1
        detail.append(dict(case=f,initial=prior['observed_initial'],now=decision,expected=label,precision=p))
    need(set(changed)=={'underflow-zero','many-scores-boundary'} and len(detail)==21,'bank coverage')
    return dict(controls=detail,totals=dict(tally),prior_HOLD_to_decision=changed,
        source_sha256=baseline['parent_sha256'],synthetic_only=True,scope='relative accuracy of supplied 64 output words')
