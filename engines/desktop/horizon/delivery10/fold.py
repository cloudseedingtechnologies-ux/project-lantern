"""Positive and negative order-77 translations under a mixed-radix change of keys."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contacts import tools,need,repair,moment,c,reach
import polar
def cases():
    for start in (-638,-630):
        for sign in (False,True):
            y=[]
            for a,b,*v in tools['rows'](start,sign):
                x,r=divmod(15*a+b+128,4)
                need(-128<=x<=128,'key')
                y.append((x,r-128,*v))
            yield 'fold%d-%d'%(start,sign),sign,y
def run():
    res=[]
    for key,sign,y in cases():
        s=c.make(c.old.pack(y));v=moment.add(s);t=polar.add(s)
        need(t.proofs and all(x[2:4]==(4,1)and abs(x[4])==77 for x in t.proofs),'order')
        need(not v.proofs,'old relation')
        for a,b in ((4,1),(-4,-1)):
            r=repair.ask(v.seal,a,b);z=repair.ask(t.seal,a,b)
            expected=(0x3f00 if a>0 or sign else 0x3f01,0x8000 if a>0 and sign else 0,0x8000 if a<0 and sign else 0,0)
            # Only check the tiny relation on these two directions. The independent
            # physical reader later checks every one of these statements.
            need(z['words']==expected and not z['uncertain'] and z['decision']=='YES',('answer',key,a,z['words']))
            need(r['words']==expected or r['uncertain'],'missed')
            need(repair.ask(t.seal,a,b,z['credits'])==z,'exact')
            cut=repair.ask(t.seal,a,b,z['credits']-1)
            need(cut['denied'] and not cut['words'] and not cut['stages'],'cut')
            res.append(dict(name=key,raw=s.raw,q=[a,b],truth=expected,base=r['words'],risks=r['uncertain'],
                result=z['words'],prep=t.fee,price=z['credits'],size=t.seal.used,proof=t.proofs,extra=z['extra']))
    return res
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
