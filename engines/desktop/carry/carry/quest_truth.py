"""Use the other implementation on all six streams after unblinding.
Require agreement on the physical input, nearest values, signs and key geometry.
"""
from pathlib import Path
from collections import Counter
import json,sys,runpy,csv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
T=runpy.run_path(str(HERE/'trial.py'))
G=runpy.run_path(str(ROOT/'carry_challenge/verify.py'))
need,sha=T['need'],T['sha']
def recode(s):return tuple(T['p'].C['unit'](int(w,16))for w in s.split())
def main(src,out):
    need(__debug__ and sys.flags.isolated,'assertions needed')
    receipt=json.loads((src/'summary.json').read_bytes())
    import commit_reader
    need(receipt['lock']==commit_reader.bound()and receipt['draw']==sha((HERE/'draw.json').read_bytes()),'binding')
    need(all(sha((src/k).read_bytes())==v for k,v in receipt['digests'].items()),'inventory')
    out.mkdir(mode=0o700)
    data=list(T['inputs']('quest'))
    with (src/'ledger.csv').open()as f:ledger=list(csv.DictReader(f))
    need(len(ledger)==3264 and len(data)==6,'length')
    proofs=[];notes={};counts=Counter()
    for i in range(0,6,2):
        pair=data[i:i+2];tag=pair[0][2]
        q0,sites,_,lanes,_=G['EXPECTED'][tag]
        a,b=pair[0][3],pair[1][3]
        need(all(r[:2]==s[:2]for r,s in zip(a,b,strict=True))and sum(any(x[j]!=y[j]for x,y in zip(a,b))
                   for j in range(2,6))==lanes,'key multiset')
        ids=[sha(T['reader'].pack(r))for r in(a,b)]
        for _,_,family,rows,qs,targets in pair:
            need(family==tag and G['inspect'](rows)==sites and tuple(qs)==G['REQUESTS']and
                 tuple(targets)==(q0,tuple(-x for x in q0)),'shape')
        for j,q in enumerate(qs):
            marked=q in targets
            tabs=[G['projection'](r,q)for r in(a,b)]
            tests=[G['verdict'](t,marked)for t in tabs]
            if marked:
                notes[tag+' '+str(q)]=G['verify_geometry'](tag,tabs,tests)
            for m,(status,words,cert)in enumerate(tests):
                counts[status]+=1
                r=ledger[544*(i+m)+j]
                need((r['name'],r['raw'],int(r['a']),int(r['b']),int(r['target']))==(pair[m][1],ids[m],*q,int(marked)),'identity')
                need(words==recode(r['nearest'])and (r['feasible']=='POSSIBLE')==(status!='IMPOSSIBLE'),'reference')
                if marked:
                    G['direct'](pair[m][3],q,words,cert)
                    _,lo,hi=cert;S=G['REPORT']
                    flag=bool(r['eta_delta_lower']!='unknown'and int(r['eta_delta_lower'])<=0<=int(r['eta_delta_upper']))
                    if r['eta_delta_lower']!='unknown':
                        need(int(r['eta_delta_lower'])*S<=hi*int(r['den'])and int(r['eta_delta_upper'])*S>=lo*int(r['den']),'display')
                    proofs.append({k:r[k]for k in ['panel','family','name','raw','a','b','feasible','nearest',
                       'Quartz_vote','Wedge_vote','Prism_vote','RayGuard_vote','Carry_vote','Carry_actual','Carry_bits','event']}|
                       dict(lower=lo,upper=hi,scale=S,prior_display_touches_zero=int(flag)))
        print(tag,dict(counts),flush=True)
    need(len(proofs)==12 and len(notes)==6,'targets')
    with(out/'pairs.csv').open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(proofs[0]));w.writeheader();w.writerows(proofs)
    T['put'](out/'receipt.json',dict(status='PASS',queries=3264,counts=counts,notes=notes,draw=receipt['draw'],
                tagged=len(proofs),bound=sha((out/'pairs.csv').read_bytes())))
    print('PASS')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
