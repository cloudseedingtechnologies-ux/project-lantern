"""Test only the independent transcript reader and its end-to-end fail-closed behavior."""
from pathlib import Path
from copy import deepcopy
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import lantern as L
def run():
    src=L.parse(ROOT/'integration/input.json')
    p=L.parse(ROOT/'integration/proof.json')
    case=L.prove(src,p)
    count=L.abstract(case)
    L.need((count['records'],count['retained'],count['corrected'],count['refused'])==(3,1,2,0),'positive control')
    def corrupt(obj,steps):
        z=deepcopy(obj)
        for keys,value in steps:
            v=z
            for field in keys[:-1]:v=v[field]
            if callable(value):value=value(v[keys[-1]])
            v[keys[-1]]=value
        return z
    cases=[
        ('last returned word',('outputs',1,'hex'),lambda s:s[:-4]+'7f80'),
        ('change last coordinate by one bit',('outputs',2,'hex'),lambda s:s[:-1]+format(int(s[-1],16)^1,'x')),
        ('swap an input identity',('outputs',0,'id'),p['outputs'][2]['id']),
        ('alter verdict',('outputs',1,'original'),'PASS'),
        ('invented bound',('outputs',1),lambda item:dict(item,claimed_radius=0)),
        ('missing evidence',('evidence',),None),
        ('missing prefix',('evidence',2,2),[]),
        ('cross-paired proofs',('evidence',),lambda rows:[rows[0],rows[2],rows[1]]),
        ('trailing trace',('evidence',),lambda rows:rows+[rows[1]]),
        ('change integer coefficient',('evidence',1,2,0,1,0),2**62),
        ('duplicate column',('evidence',1,1,0),p['evidence'][1][1][-1]),
        ('boolean column',('evidence',1,1,0),True),
        ('hidden extra term',('evidence',1,1),lambda x:x+[6208]),
        ('missing matrix',('state','ordered_components','residual_matrix'),None),
        ('relax tolerance',('contract',),[9,200]),
        ('misreported cost',('outputs',1,'attempted'),0),
        ('dropped returned coordinate',('outputs',0,'hex'),lambda h:h[4:])]
    bad=[]
    def rejects(name,doc,claim):
        try:L.prove(doc,claim)
        except (ValueError,OverflowError,TypeError,KeyError,IndexError,StopIteration,RuntimeError) as ex:
            bad.append([name,ex.__class__.__name__])
        else:raise ValueError('unexpected acceptance of '+name)
    for name,k,v in cases:rejects(name,src,corrupt(p,[(k,v)]))
    for name,k,v in [('alter mass',('rows',0,'mass'),5),('wrong vector length',('rows',0,'v'),[0]*63),
        ('float input',('queries',0,'T'),1.0),('unsupported gain',('queries',0,'gain'),5),
        ('unknown question field',('queries',0),lambda t:dict(t,answer=0)),('noncanonical row order',('rows',),lambda rs:list(reversed(rs)))]:
        rejects(name,corrupt(src,[(k,v)]),p)
    # Individual ordering is bound. Recomputing just the outer file pin after
    # a physical permutation should recover the same canonical state and proofs.
    reverse=deepcopy(src);reverse['rows'].reverse()
    again=L.prove(reverse,dict(p,input_sha256=L.phash(reverse)))
    L.need(L.canonical(again['outputs'])==L.canonical(p['outputs']),'reordered replay')
    return dict(demo=count,physical_reorder_with_new_input_pin='same state, witnesses and words',
                rejected=bad,failures_accepted=0)
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
