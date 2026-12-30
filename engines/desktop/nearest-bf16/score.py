"""Match the three extra proof policies to the observed Cobalt prefixes.
No reconstructed suffix is used. Writes a ledger or its compact summary to stdout."""
import sys,json,io,csv,hashlib,gzip
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads((HERE/p).read_bytes())
def score():
    trial=read('trial02/records.json')
    old=read('trial01/records.json')
    need(trial['n']==old['n']==1728 and trial['originals_kept']==old['originals_kept']==1678,'source totals')
    result=read('prefix_bounds.json');by_line={v['line']:v for v in result['rows']}
    observed={t['line']:t for t in read('prefixcheck/results.json')['cases']}
    answers={tuple(r['key']):r for r in observed.values()}
    need(len(answers)==len(observed)==len(by_line)==len(trial['attempts'])==len(old['attempts'])==50,'coverage')
    tests=['base','extra_multiple','extra128','extra256']
    counts={tag:Counter() for tag in tests}
    upper={tag:[] for tag in tests}
    report=[]
    for a,b in zip(trial['attempts'],old['attempts'],strict=True):
        k=tuple(a['key']);r=answers.pop(k)
        line=r['line'];d=by_line[line]
        need(d['key']==r['key']==b['key']==a['key'] and b['identity']==a['identity'],'input disagreement')
        need(a['status']=='proved' and a['hex']==r['nearest_64'],'unproved or non-optimal')
        need((b['status']=='proved' and b['hex']==a['hex']) or b['status']=='wide coefficient','first solver')
        need(d['desktop']==r['desktop_ppq'] and d['best_completion']==r['finite_best_ppq'] and
             d['bf16_floor']==r['nearest_64_ppq'],'interval disagreement')
        need(d['bf16_floor'][1]<d['desktop'][0] and d['old'][0]>10**14,'comparison')
        rows=dict(line=line,batch=k[0],family=k[1],n=k[2],draw=k[3],T=k[4],gain=k[5],
              observed_prefix_8=r['observed_prefix_hex'],best_completion_lower_ppq=d['best_completion'][0],
              best_completion_upper_ppq=d['best_completion'][1],base_upper_ppq=d['desktop'][1],
              optimal_lower_ppq=d['bf16_floor'][0],optimal_upper_ppq=d['bf16_floor'][1],
              base_terms=a['prior_terms'],optimal_terms=len(a['packet'][0]),bits=a['bits'],
              extra_multiple=int(a['groups']>1 and a['pairs']<=128),base_64=a['base'],optimal_64=a['hex'],id=a['identity'])
        report.append(rows)
        for tag,take in zip(tests,[False,rows['extra_multiple'],a['pairs']<=128,True]):
            v=d['bf16_floor' if take else 'desktop']
            update=rows['optimal_terms'] if take else 0
            n=update or a['prior_terms']
            z=counts[tag];z.update(cases=1,closer=int(bool(take)),nearest=int(bool(take)),final_terms=n,
                extra_terms=update,total_attempted=a['prior_attempted']+update,
                strict_vs_BF16=int(v[1]<d['best_completion'][0]),strict_vs_real=int(v[1]<d['prefix_only'][0]))
            z['peak']=max(z['peak'],n)
            upper[tag].append(v[1])
    need(not answers,'leftover records')
    for tag,z in counts.items():
        a=sorted(upper[tag])
        z['max_ppq']=a[-1];z['twice_median_ppq']=sum(a[24:26])
    b=io.StringIO()
    w=csv.DictWriter(b,fieldnames=report[0].keys(),lineterminator='\n')
    w.writeheader();w.writerows(sorted(report,key=lambda a:a['line']))
    raw=b.getvalue().encode()
    return dict(matched=counts,ledger_sha256=sha(raw)),raw
if __name__=='__main__':
    s,doc=score()
    if sys.argv[1:]==['--csv']:sys.stdout.buffer.write(doc)
    else:print(json.dumps(s,sort_keys=True,indent=2))
