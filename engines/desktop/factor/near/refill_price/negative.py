"""Negative controls targeting billing independently of the aggregate credit value."""
from copy import deepcopy
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a
from bounds import check,fee

def run(paths):
    name,raw=next(a.archived(paths))
    p=a.r.build(raw,a.TABLE)
    q=1
    z=a.r.read(p,a.TABLE,q)
    bins=a.rows(raw)
    truth=a.Truth({i-128:v for i,v in enumerate(bins)if v},q)
    check(z['outcome']=='IMPOSSIBLE' and z['attempts']==2 and z['credits']==18881,'fixture')
    expected=a.actual_counts(p,bins,q,z,truth)
    check(fee(expected)==z['credits'],'positive control')
    rejected={}
    for k in ('waived_wide','balanced','wrong_total','wrong_stage','last_gate','incorrect_outcome',
              'wrong_mask','wrong_last_word','delivery_for_exclusion'):
        x=deepcopy(z)
        if k in ('waived_wide','balanced'):
            x['units']['wide']-=1
            if k=='balanced':
                x['units']['Add']+=2
                check(fee(x['units'])==x['credits'],'balanced edit')
            else:x['credits']-=2
        if k=='wrong_total':x['credits']+=1
        if k=='wrong_stage':x['trace'][0]['cost']+=1
        if k=='last_gate':x['trace'][-1]['negative']['cost']-=1
        if k=='incorrect_outcome':x['outcome']='HOLD'
        if k=='wrong_mask':x['trace'][-1]['mask']=1
        if k=='wrong_last_word':x['trace'][-1]['words']=(0,0,0,0)
        if k=='delivery_for_exclusion':x['words']=x['trace'][-1]['words']
        try:a.actual_counts(p,bins,q,x,truth)
        except (ArithmeticError,ValueError) as e:rejected[k]=str(e)
        else:raise ValueError('missed '+k)
    check(len(rejected)==9,'rejection count')
    return dict(status='PASS',source=name,genuine='matched',negative=rejected)
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,indent=2))
