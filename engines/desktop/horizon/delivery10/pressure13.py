"""Replay numerical pressure with all three successive policies. No holdout claims."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json,hashlib
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'beam_pressure/deliver'),str(R/'horizon13')]
from shapes import raw_shapes
import reader13 as b,shore as c
a=b.base
# Isolate the two auxiliary auditors named audit in this standalone process.
sys.modules.pop('audit',None)
import shorecheck as ck
from measure import probe,taylor,independent,assess
from assay import need,get,listing,sha,dumps,tag
D=R/'beam_pressure/deliver'
def run():
    for p,s in [('shapes.py','109c91781f9fa8f025e32e022690a324887dfe6c1dc6ab605ca61e631997cdec'),
        ('shapes.json','299528075f821db33dfc2d564811f0db8b6c7cdb548203b2a071a0dc98f56015'),
        ('exact.json','87566321f74766b79428e52ca3c43f3f9577ae6a29ded65a2ee53feb2b8367e6')]:
        need(sha((D/p).read_bytes())==s,'source')
    marks=get(D/'shapes.json');true=get(D/'exact.json')
    log={};stats=defaultdict(Counter)
    for k,raw,q,y in raw_shapes():
        ref=taylor.Original(independent.pack(raw));doc=ref.check(*q,None)
        w=tuple(doc['nearest'])
        need(sha(raw)==marks[k]==true[k]['wire']and tuple(true[k]['nearest'])==w and
             true[k]['verdict']==y and(y=='YES')==(doc['feasible']=='POSSIBLE'),'truth')
        row=dict(raw=sha(raw),q=q,id=k,truth=y,nearest=w)
        for name,reader in [('Arc12',a),('Beam',b),('Shore',c)]:
            r=reader.make(raw,1)
            need(r.route==name,'policy')
            ask=lambda t:reader.ask(r,*q,t)
            o=ask(24576)
            info=assess(o,row,doc,w)
            if name=='Shore':
                need(o==reader.ask(r,*q,rapid=True),'bulk')
                ck.audit_stage(o,doc,ref,q)
            info.update(cuts=probe(o,ask),plan=o['plan'],J=r.state.n,P=o['bins'],trace=tag(o),prepare=r.setup,reads=r.reads,
                bank=25117 if name=='Arc12'else 39159,reserve=o['reserve'])
            row[name]=info
            h=stats[name]
            h[info['y']]+=1
            for key in ('cert','miss','sign','v','b','prepare','reads','bank'):h[key]+=info[key]
            for key in ('v','mult','width','visits'):h['peak_'+key]=max(h['peak_'+key],info[key])
        log[k]=row
    need(set(log)==set(marks)==set(true)and len(log)==30,'coverage')
    print(dumps(dict(stats=stats,records=log)))
if __name__=='__main__':run()
