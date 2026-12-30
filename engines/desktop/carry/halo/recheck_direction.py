"""Post-score independent Taylor adjudication of all 324 designated trials.
No new draw and no use of the leading-order construction in the verifier.
"""
from pathlib import Path
from collections import Counter
import sys,runpy,csv,json
ROOT=Path(__file__).resolve().parents[1]
C=runpy.run_path(str(ROOT/'direction/campaign.py'))
D=runpy.run_path(str(ROOT/'direction_challenge/verify.py'))
need=C['need'];sha=C['sha']
def main(prior,out):
    need(__debug__ and sys.flags.isolated and sys.flags.no_site,'-IBS required')
    data=json.loads((prior/'summary.json').read_bytes())
    need(data['draw']==sha((ROOT/'direction/draw.json').read_bytes()),'draw')
    need(all(sha((prior/n).read_bytes())==h for n,h in data['digests'].items()),'evidence')
    out.mkdir(mode=0o700)
    totals=Counter();pairs={};proofs=[]
    with (prior/'ledger.csv').open()as f:
        reader=csv.DictReader(f)
        for panel,name,family,rows,qs,targets in C['inputs']('fresh'):
            need(set(targets)==D['expected'](family),'target binding')
            raw=sha(C['reader'].pack(rows))
            keys=sha(repr(sorted(r[:2]for r in rows)).encode())
            for q in qs:
                r=next(reader)
                need((r['name'],r['raw'],int(r['a']),int(r['b']),int(r['target']))==(name,raw,*q,int(q in targets)),'row')
                if q not in targets:continue
                lo,hi,k=D['check'](rows,q)
                old=tuple(C['unit'](int(v,16))for v in r['nearest'].split())
                feasible='POSSIBLE'if hi<0 else'IMPOSSIBLE'
                need(old==k and r['feasible']==feasible and (lo>0 or hi<0),'Taylor')
                if r['bits']!='low precision':
                    need(int(r['eta_delta_lower'])*D['PRINT']<=hi*int(r['den']) and
                         int(r['eta_delta_upper'])*D['PRINT']>=lo*int(r['den']),'margin disjoint')
                label=family,q
                if label in pairs:
                    ks,v,ok=pairs.pop(label)
                    need(keys==ks and v==k and ok!=feasible,'not paired')
                    totals['pairs']+=1
                else:pairs[label]=(keys,k,feasible)
                totals[feasible]+=1
                totals['nondiagnostic_old_display']+=int(int(r['eta_delta_lower'])<=0<=int(r['eta_delta_upper']))
                proofs.append(dict(name=name,raw=raw,keys=keys,family=family,a=q[0],b=q[1],
                     nearest=r['nearest'],eta_minus_limit_lower=lo,eta_minus_limit_upper=hi,
                     divisor=D['PRINT'],feasible=feasible,source_event=r['event']))
        need(next(reader,None)is None and not pairs and totals['pairs']==162,'incomplete')
    with (out/'pairs.csv').open('x',newline='')as f:
        g=csv.DictWriter(f,fieldnames=list(proofs[0]));g.writeheader();g.writerows(proofs)
    C['put'](out/'receipt.json',dict(status='PASS',counts=totals,draw=data['draw'],ledger=sha((out/'pairs.csv').read_bytes())))
    print(totals)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
