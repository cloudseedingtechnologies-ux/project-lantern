"""Targeted post-design check of the 96-tail cliff, with full physical inputs."""
from pathlib import Path
from math import comb
from collections import Counter
import runpy,json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import panel as h
from panel import need,b,sha,prism,store,visit,V,B,prices
def rows(seq):
    out=[]
    for k in range(21):
        t=2*sum((-1)**(17-j)*comb(17,j)*comb(3,k-j)
              for j in range(18)if 0<=k-j<=3)
        while t:
            v=max(-128,min(t,128));out.append((k-10,0,v,0,0,0));t-=v
    need(len(out)==314,'polynomial')
    for x,n in enumerate(seq,60):
        for sign in (-1,1):out.extend([(x*sign,0,0,0,0,0)]*n)
    need(len(out)==2048,'rows')
    return tuple(out)
def generate():
    for key,counts in [('A',(143,53,667,4)),('B',(142,56,664,5))]:
        yield key,rows(counts)
def analyze(out):
    buf=store.make();core=b.make()
    out.mkdir(mode=0o700)
    allpk={};ans={}
    for key,source in generate():
        z,base=b.build(source,core)
        pk,stats,bills,boxes=h.setup(source,z,buf,base['credits'])
        allpk[key]=dict(physical=h.reader.pack(source),Quartz=z,**pk)
        for k,v in allpk[key].items():
            with (out/(key+'-'+k+'.bin')).open('xb')as f:f.write(v)
        totals=Counter()
        cuts=set();records=[]
        for q in store.Q:
            truth=h.s.oracle.reference(source,q)
            old=b.read(z,core,q)
            need(h.qa['verify'](source,q,h.qa['verify_rom'](core),z,old),'base')
            votes=h.assess(q,truth,buf,pk,boxes,cuts)
            votes['Quartz']=old
            for tag,v in votes.items():
                totals[tag+'_'+v['outcome']]+=1
            if q[1]==0:
                records.append(dict(a=q[0],feasibility=truth.feasibility,nearest=truth.closest,
                    delta=h.targets(truth),events=votes))
        ans[key]=dict(totals=totals,build=stats,charges=bills,
            sha256={k:sha(v)for k,v in allpk[key].items()},controls=len(cuts),x_axis=records)
        print(key,totals,stats['Halo']['tails'],stats['Prism']['tails'],flush=True)
    delta={k:sum(x!=y for x,y in zip(v,allpk['B'][k],strict=True))for k,v in allpk['A'].items()}
    print(delta,flush=True)
    h.put(out/'comparison.json',dict(data=ans,unequal_bytes=delta))
if __name__=='__main__':analyze(Path(sys.argv[1]))
