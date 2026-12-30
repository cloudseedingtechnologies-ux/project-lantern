"""Post-draw, optional source-only cost ablation. No change to the main adapter.
Skip stripe work if the publicly worst-case plan always offers an F816 path.
The skip can leave a valid answer uncertified on new inputs.
"""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import samples,physical,need,sha

def main():
    # One comparison with each fixed threshold. No supplied query or outcome enters it.
    picks={}
    for key,w,qs in samples():
        j=len({v[:2]for v in physical(w)})
        picks[key]=dict(sites=j,wire=sha(w))
        for engine,(r,_,_)in stripe.c.BANKS.items():
            m=r.Meter(1)
            picks[key][engine]=m.op('Gt',j,552 if engine=='Shore'else 321)
            need(m.credits==1,'price')
    # Evaluate only after choosing.
    setup=json.loads((D/'certify.json').read_text())
    per=json.loads((D/'online.json').read_text())
    duplex=json.loads((D/'duplex.json').read_text())
    ref=json.loads((D/'stripe_oracle.json').read_text())
    out={}
    for engine in stripe.c.BANKS:
        rows=setup[engine]['rows'];online=per[engine]
        s=Counter();selected=[]
        for k,item in picks.items():
            z=rows[k]
            need(z['raw']==item['wire'],'binding')
            s['fee']+=1
            if item[engine]:
                selected.append(k)
                s['fee']+=z['receipt']['fee']
                s['reads']+=z['receipt']['source_reads']+z['receipt']['public_reads']
        for row in online['rows']:
            key=row['id'];use=picks[key][engine]
            if not use:need(not row['plan'] or 816 in row['plan'],'coarse upper bound')
            truth=ref[key]['calls'][row['index']-1]
            s['credits']+=row['credits'][int(use)]
            if row['gate']!='YES':s['impossible']+=1;continue
            risk=row['risk_after' if use else 'risk_before']
            words=row['new' if use else 'old']
            s['miss']+=words!=truth['words'];s['cert']+=not risk
            s['omitted_success']+=bool(risk and not row['risk_after'])
        mix=[r[engine]['sites']>(552 if engine=='Shore'else 321)for r in duplex['rows']]
        out[engine]=dict(selected=selected,selected_controls=sum(mix),
                baseline_fee=setup[engine]['totals']['fee'],counterfactual=dict(s))
    return out
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
