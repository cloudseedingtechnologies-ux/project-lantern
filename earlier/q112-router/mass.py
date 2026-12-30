"""Receiver test on observed interval weights. Detection is necessary, not sufficient."""
import json
from pathlib import Path
from trace import explain
from cases import need,sha
S=1<<112
def totals(trace):
    return [sum(a['count']*a['observed_q'][j] for a in trace['runs']) for j in (0,1)]
def check(root):
    data=json.loads((root/'observed/trace.json').read_bytes())
    rows=[]
    for tag,entry in data.items():
        where='extra/original' if tag.startswith('extra_') else 'observed/original'
        need(sha((root/where/(tag+'.bin')).read_bytes())==entry['output_sha256'],'trace pin')
        need(explain(entry['stderr'])==entry['tier1b'],'trace parser')
        for i,head in enumerate(entry['tier1b']):
            a,b=totals(head)
            contains=a<=S<=b
            qmatch=all(r['q_match'] for r in head['runs'])
            rows.append(dict(case=tag,call=i,T=head['T'],sum_lo_units=a,sum_hi_units=b,
                       lo_approx=a/S,hi_approx=b/S,contains_one=contains,
                       exact_division_replay_matched=qmatch,overflow_in_sum=head['overflow_in_sum']))
    return rows
if __name__=='__main__':print(json.dumps(check(Path(__file__).resolve().parent),indent=2))
