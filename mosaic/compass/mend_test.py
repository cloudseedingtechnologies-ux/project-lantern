"""Retroactive stress repair plus a second, separately seeded, same-family draw."""
import sys,json,csv,runpy
from pathlib import Path
from collections import Counter
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import study as s, mend, move_site
def main(root,out):
    s.verify(root);s.C.fold.audit_bank()
    out.mkdir()
    past={json.loads(l)['raw'] for p in (root/'records').glob('f*/streams.jsonl') for l in p.read_text().splitlines()}
    first={r['wire'] for r in csv.DictReader(open(K/'seeded/requests.csv'))}
    results={}
    for label,seedfile in (('seen','seed.txt'),('repeat','seed2.txt')):
        R=[];pr={};setup=read=0
        for i,f,w,qs in runpy.run_path(str(s.src(root)))['cases'](bytes.fromhex((K/seedfile).read_text().strip())):
            if f not in ('shelf','shoal'):continue
            s.ok(s.sha(w) not in past and (s.sha(w) in first)==(label=='seen'))
            u,m=move_site.relocate(w,qs)
            packet,bill=mend.build(u)
            pr[i]=dict(bill=bill,change=m,packet_bytes=len(packet))
            setup+=bill['setup'];read+=bill['reads']
            rows=s.R.unpack(u)
            for k,(a,b) in enumerate(qs,1):
                z=mend.ask(packet,a,b)
                (verdict,near,lo,hi,_),D,N=s.R.compute(rows,a,b)
                s.ok(z['v']<=24576 and z['visits']<=15 and z['width']<=1023 and z['mul']<=511)
                if z['y']=='YES':
                    s.ok(s.R.certify(D,N,[int(x,16) for x in z['words'].split()])[0]=='POSSIBLE')
                    s.ok(z['risk'] or z['words']==near)
                if z['y']=='IMPOSSIBLE':s.ok(verdict=='IMPOSSIBLE')
                if packet and z['y']!='HOLD':
                    s.ok(mend.ask(packet,a,b,z['v']-1)['y']=='HOLD' and mend.ask(packet,a,b,z['v'])==z)
                R.append(dict(id=i,family=f,wire=s.sha(u),index=k,a=a,b=b,protected=int(k==m['index']),
                        truth=verdict,nearest=near,**z))
        s.ok(len(R)==128 and len(pr)==8)
        if label=='seen':
            for x,y in zip(R,csv.DictReader(open(K/'relocated/requests.csv')),strict=True):
                s.ok(all(str(x[t])==y[t] for t in ('id','wire','index','a','b','truth','nearest','protected')))
        init=14042*len(pr)
        query=sum(x['v'] for x in R)
        results[label]=dict(answers=Counter(x['y'] for x in R),truth=Counter(x['truth'] for x in R),
           signed=sum(x['y']=='YES' and not x['risk'] for x in R),
           setup=setup,query=query,init=init,cold=setup+query+init,setup_read=read,
           read=read+sum(x['reads'] for x in R),peak={t:max(x[t] for x in R) for t in ('v','visits','mul','width')})
        s.table(out/(label+'.csv'),R);s.save(out/(label+'.json'),pr)
    s.save(out/'summary.json',results);print(results)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))

