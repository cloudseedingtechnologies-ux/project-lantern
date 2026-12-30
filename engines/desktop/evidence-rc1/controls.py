"""Positive and negative tests. No router use, no writes to any historical row."""
from copy import deepcopy
from fractions import Fraction as F
import reference as R
from reference import need,rat,sha
import judge as J,metrics as M,weights as W
from metrics import PASS,FAIL,HOLD
def zero(x=0):
    return (F(x),)+(F(0),)*63
def tests():
    observed={}
    def t(k,x,y):
        need(x==y and k not in observed,(k,x,y))
        observed[k]=dict(expected=y,observed=x)
    u=(F(1),F(1));o=(F(0),F(0))
    t('exact 1',M.delivery(u,0,zero(1)),PASS)
    t('exact 0',M.delivery(o,0,zero()),PASS)
    t('absolute nonzero at zero',M.delivery(o,0,zero(F(1,1<<1074))),FAIL)
    t('inclusive 10 percent',M.delivery(u,0,zero(F(11,10))),PASS)
    t('beyond tolerance',M.delivery(u,0,zero(F(11,10)+F(1,1<<90))),FAIL)
    t('off-axis contribution',M.delivery(u,0,zero(1)[:-1]+(F(1,8),)),FAIL)
    t('z accurate',M.delivery(u,0,zero(F(13,12))),PASS)
    t('insufficient pre-output bound',M.ball(u,0,zero(F(13,12)),F(1,100)),FAIL)
    t('positive tail vs zero',M.delivery(R.tail_ref(F(712),1<<20)[0],0,zero()),FAIL)
    t('true zero vs zero',M.delivery(R.tail_ref(F(712),0)[0],0,zero()),PASS)
    m,_=R.max_ref(2,-1)
    t('strict open upper endpoint',M.ball(m,0,zero(1),F(0)),FAIL)
    t('strictly less than 1 and accurate',M.delivery(m,0,zero(1)),PASS)
    t('format FP32 true',M.format_ok(zero(F(1,1<<149)),'FP32'),PASS)
    t('BF16 smaller than grid',M.format_ok(zero(F(1,1<<134)),'BF16'),FAIL)
    t('FP64 subnormal hole',M.attainable(R.tail_ref(F(712),F(1,1<<38))[0],'FP64')[0],FAIL)
    t('reversed interval',M.contains(u,F(2),F(0)),FAIL)
    t('overlap must hold',M.contains((F(1),F(3)),F(0),F(2)),HOLD)
    t('box same value',M.box(zero(1),zero(1),F(0)),PASS)
    t('box false zero',M.box(zero(),zero(),F(1,1<<2000)),FAIL)
    t('max shortcut',W.qexp(F(65536))[2],'huge_shortcut')
    t('Q112 last bit',W.qexp(65536-F(1,1<<112))[2],'representable')
    t('Q112 gap carry',W.qexp(65536-F(1,1<<113))[2],'ceil_overflow')
    c={'a':(F(1,2),F(1,2),F(1,2),F(0))}
    t('honest normalized weights',W.check(['a','a'],c,{'a':(F(1,2),F(1,2))})['proof'],PASS)
    t('unit mass false point',W.check(['a','a'],c,{'a':(F(49,100),F(1,2))})['proof'],FAIL)
    claims={k:PASS for k in M.MANDATORY}
    t('complete consistent proof',J.eligible(True,claims,PASS),PASS)
    t('empty claim set',J.eligible(True,{},PASS),HOLD)
    t('missing proxy claim',J.eligible(True,{k:v for k,v in claims.items() if k!='proxy'},PASS),HOLD)
    t('missing proof',J.eligible(True,claims,HOLD),HOLD)
    t('contradiction without proof',J.eligible(True,dict(claims,proxy=FAIL),HOLD),FAIL)
    t('refusal',J.eligible(False,claims,PASS),'NO_DELIVERY')
    t('missing proof digest',J.binding(dict(key='x',proof='y'),dict(key='x')),HOLD)
    t('paired to another key',J.binding(dict(key='x',proof='y'),dict(key='z',proof='y')),FAIL)
    return observed

def row_tests(s,g,entry,check,rows):
    # Exercise the same binding code on an actual accurate, complete record.
    idx=next(j for j,row in enumerate(rows) if row['fixture_evidence']==PASS)
    origin=entry['records'][idx]
    row=g['rows'][idx]
    claims={k:rows[idx][k] for k in M.MANDATORY-{'weight_witness'}}
    claims['weight_witness']=rows[idx]['w_proof']
    def make(r,spec=s):
        return J.seal(spec,r,entry['raw'],entry['reference_sha256'],entry['weights_sha256'],entry['source'])
    def test(received):
        return J.eligible(True,claims,J.binding(origin,received))
    altered=deepcopy(row)
    z=list(altered['z'])
    coord=(rows[idx]['axis']+1)%64
    z[coord]=F(1,1<<20)
    altered['z']=tuple(z)
    # This is a legal, tiny change. Even if numerically acceptable, it must change identity.
    acc=M.delivery(R.reference(s)[1],rows[idx]['axis'],z)
    missing={k:v for k,v in origin.items() if k!='proof'}
    swapped=entry['records'][(idx+1)%6]
    paired=dict(origin,proof=swapped['proof'])
    alt=dict(s,layout='swap4' if s['layout']=='original' else 'original')
    out={'untouched':test(make(row)),'changed_coordinate':test(make(altered)),
         'accuracy_after_change':acc,'proof_removed':test(missing),
         'different_request':test(swapped),'mismatched_proof':test(paired),
         'wrong_input':test(make(row,alt)),'contradiction_missing_proof':J.eligible(True,dict(claims,proxy=FAIL),J.binding(origin,missing))}
    need(out==dict(untouched=PASS,changed_coordinate=FAIL,accuracy_after_change=PASS,
            proof_removed=HOLD,different_request=FAIL,mismatched_proof=FAIL,wrong_input=FAIL,
            contradiction_missing_proof=FAIL),'record control')
    return dict(fixture=R.label(s),record=origin['key'],changed_coordinate_index=coord,results=out)
