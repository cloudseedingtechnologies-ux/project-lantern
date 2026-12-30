"""Extra contacts for signed thresholds and base-gate comparison deltas."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagnostic import prior,post,packet,vote,truth,z,sha
from fixtures_signed import draw,poly,new_cases

def isolated():
    p=poly(36)
    b=[5*x-6*y for x,y in zip([0]*48+p,p+[0]*48)]
    b+=[0]*(256-len(b))
    for sign in (-1,1):yield 'isolated_'+str(sign),draw([(257,sign*v,0,0)for v in b])
    yield next(new_cases())

def run():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    limits=Counter()
    for bits,d in [(110,1<<264),(513,1<<669)]:
        for sig in (-1,1):
            for delta in (-1,0,1):
                for moved in (-1,0,1):
                    n=sig*((d>>(bits+126))+delta)
                    den=d+moved
                    a=z.sign_test(n,den,bits)
                    assert a==(sig if (abs(n)<<126)>(den>>bits) else 0)
                    if not delta and not moved:assert a==0
                    limits[str(bits)+'_'+('resolved'if a else 'unknown')]+=1
        assert z.sign_test(0,d,bits)==0
    controls=[]
    for name,raw in isolated():
        p,_,g,pts=packet(raw)
        original,box,path,_=pts[1]
        assert z.layout(raw,p,z.table())[1]==(box,[1]) and z.signed(raw,p,z.table())[1]
        a,b=[vote.predict(x) for x in (original,box)]
        w=post(box,b,12)
        _,expected=truth(prior.truth(g,1))
        assert w['words']==expected
        h=len(w['paid'])
        delta=b['credits']-a['credits']
        if name=='zero_triple':
            assert (a['credits'],b['credits'],h)==(87,90,10)
        else:
            assert delta==int(name.split('_')[1])
            assert (original[0][1],box[0][1])==((-1,1)if delta<0 else (0,-1))
        controls.append(dict(name=name,raw=sha(raw),q=1,old_gate=a['credits'],new_gate=b['credits'],
                             signed_suffix=h,delta_gate=delta,total=b['credits']+h,
                             old_field=original[0][1],new_field=box[0][1],words=w['words']))
    assert 106+189+93==388 and 106+189+10==305 and 25+16*4+2*4+3==100
    return dict(status='PASS',thresholds=limits,isolated=controls)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
