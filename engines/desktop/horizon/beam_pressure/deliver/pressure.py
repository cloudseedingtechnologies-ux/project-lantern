"""Frozen-reader comparisons and exact negative controls for the new pressure wires."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirror import r,check,digest,data,single,update
from shapes import raw_shapes
def main():
    truth=json.loads(Path(__file__).with_name('exact.json').read_text())
    rows={};counts=Counter();bad=Counter();held={}
    for name,raw,(a,b),expected in raw_shapes():
        z=truth[name];check(digest(raw)==z['wire']and expected==z['verdict'],'wire')
        obj=r.make(raw,1)
        q,caps,deny,h=single(obj,a,b)
        check(q['decision'] in ('HOLD',expected),('verdict',name))
        if q['decision']=='YES':check(list(q['words'])==z['nearest'],('nearest',name))
        counts[q['decision']]+=1;counts['caps']+=caps
        if q['decision']=='HOLD':
            check(q['stages'][-1][6]=='overlap'and q['plan']==(105,),'numerical')
            held.setdefault(name.rsplit('_',1)[0],[]).append((q['stages'][-1][2],q['stages'][-1][1],expected))
        rows[name]=dict(call=q,counts=obj.state.counts,J=obj.state.n,setup=obj.setup,
                       reads=obj.reads,denials=deny,cap_trace=h,exact=expected)
        if name=='distinct_32_minus':
            pin=q['binding'];packet=obj.state.packet
            check(q==r.verify(raw,1,packet,pin,a,b,r.CAP,q),'receive')
            for mode in ('packet','raw','query','cap','record','pin'):
                def flip(x):return x[:-1]+bytes([x[-1]^1])
                try:r.verify(flip(raw)if mode=='raw'else raw,1,flip(packet)if mode=='packet'else packet,
                         dict(pin,length=2)if mode=='pin'else pin,-a if mode=='query'else a,b,
                         r.CAP-1 if mode=='cap'else r.CAP,dict(q,decision='YES')if mode=='record'else q)
                except ValueError:bad[mode]+=1
                else:raise ArithmeticError('accepted '+mode)
    for k,(x,y)in held.items():
        check(x[0]==y[0] and x[1]!=y[1] and x[2]!=y[2],('paired centers',k,x[0],y[0]))
    return dict(rows=rows,counts=counts,rejected=bad,same_center_opposed=sorted(held))
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
