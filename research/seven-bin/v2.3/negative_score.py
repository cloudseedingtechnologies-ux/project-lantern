"""Truth join for the dual route, separate from all decisions."""
from pathlib import Path
import sys,json,csv,collections
def need(x):
    if not x:raise ArithmeticError("check")
votes=collections.Counter()
with Path(sys.argv[1]).open() as f,Path(sys.argv[2]).open() as h:
    for i,(q,line) in enumerate(zip(csv.DictReader(f),h,strict=True),1):
        ref=json.loads(line)
        need(ref['key']==[q['batch'],q['family'],*[int(q[v]) for v in ('prefix','draw','T','gain')]] and i==ref['receipt_line']==int(q['receipt_line']))
        ok=ref['accurate'];status=q['status']
        need(status in ('PASS','DEFER','MISS') and (status!='PASS' or ok) and (status!='MISS' or (not ok and int(q['dual_slack_doubled'])>0)))
        votes[status]+=1
        if not ok:
            terms=int(q['terms'])
            votes['sum_incorrect_last']+=terms
            votes['incorrect_sum_over_trials']+=int(q['cost'])
            votes['peak_incorrect']=max(votes['peak_incorrect'],terms)
            if status=='MISS':
                for cap in (0,16,32,64,96,128,160,192,256,320,384,448,480,504,512):
                    votes['miss_by_'+str(cap)]+=int(terms<=cap)
need(i==1728)
print(json.dumps(votes,sort_keys=True,indent=2))
