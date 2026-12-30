"""Run the two-question example and check refusal and tamper behavior."""
from copy import deepcopy
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import nearest as N
from run import readbase,need

def controls(base):
    L=readbase(base)
    given=L.parse(HERE/'example/input.json')
    record=L.parse(HERE/'example/proof.json')
    checked=N.use(L,given,record)
    a,b=checked['rows']
    best=[x for x in map(json.loads,(HERE/'prefixcheck/nearest50.jsonl').read_bytes().splitlines()) if x['line']==1644]
    need(len(best)==1 and best[0]['key']==['two_cell','paired',128,4,2,16],'reference key')
    need(a['status']=='kept' and a['hex']==a['old_hex'] and a['original']=='PASS','keep')
    need(b['status']=='replaced' and b['hex']==best[0]['hex'] and b['original']=='MISS','replace')
    refused={}
    for test in ('word 64','lost proof','missing slot','boolean','width','duplicate feature',
                 'zero coefficient','wrong coefficient','wrong charge','wrong terms','query mismatch',
                 'input change','wrong contract','omitted row','unsupported claim','beyond support'):
        src=deepcopy(given);p=deepcopy(record)
        proof=p['proof'];q=proof[1][1];r=p['rows'][1]
        if test=='word 64':r['hex']=r['hex'][:-4]+format(int(r['hex'][-4:],16)^1,'04x')
        if test=='lost proof':proof[1][1]=None
        if test=='missing slot':proof.pop()
        if test=='boolean':q[1][0]=True
        if test=='width':q[1][0]=2**62
        if test=='duplicate feature':q[0][0]=q[0][1]
        if test=='zero coefficient':q[1][0]=0
        if test=='wrong coefficient':q[1][0]+=1<<50
        if test=='wrong charge':r['charge']+=1
        if test=='wrong terms':r['terms']-=1
        if test=='query mismatch':proof.reverse()
        if test=='input change':src['queries'][1]['gain']=8
        if test=='wrong contract':p['contracts'][1]=100
        if test=='omitted row':p['rows'].pop()
        if test=='unsupported claim':p['unexamined']=1
        if test=='beyond support':
            q[0].append(next(i for i in range(6489) if i not in q[0]));q[1].append(1)
        try:N.use(L,src,p)
        except ValueError as exc:refused[test]=str(exc)
        else:raise ValueError('accepted change '+test)
    # A submission may truthfully withhold a result, without delivering any words.
    p=deepcopy(record)
    p['proof'][1][1]=None
    p['rows'][1]={k:b[k] for k in ('id','key','old_hex')}
    p['rows'][1].update(status='HOLD',original='HOLD',hex=None,terms=0,reason='no proof')
    hold=N.use(L,given,p)['rows'][1]
    need(hold['status']=='HOLD' and hold['hex'] is None,'silent fallback')
    odd=deepcopy(given);odd['rows']=odd['rows'][:1]
    result=N.use(L,odd)
    need(all(r['status']=='HOLD' and r['hex'] is None for r in result['rows']),'unpaired row')
    N.use(L,odd,json.loads(L.canonical(result)))
    return dict(rejected=refused,correctly_held=['missing proof','unpaired example'],
                valid=['kept','replaced'],matched_receipt=1644,matched_words=64)
if __name__=='__main__':print(json.dumps(controls(Path(sys.argv[1])),sort_keys=True,indent=2))
