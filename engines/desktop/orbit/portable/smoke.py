"""Replay the exact examples, reject short budgets and mispaired evidence."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'delivery9'))
from probe import examine,sw,need,fix
def main():
    p=D/'samples'
    cases=json.loads((p/'cases.json').read_bytes())
    events=[];bad=0;d={}
    def reject(f,*args):
        nonlocal bad
        try:f(*args)
        except ValueError:bad+=1;return
        raise ArithmeticError('improper record accepted')
    for i,a,b,m,file in cases:
        raw=(p/(i+'.bin')).read_bytes()
        pin=json.loads((p/file).read_bytes())
        z=examine(raw,a,b,m,pin=pin)
        events.append(z)
        state=sw.start(raw)
        f=sw.ask if m=='Frozen'else fix.ask
        e=f(state,a,b,z['credits'])
        need(z['decision']==e['decision']and z['credits']==e['credits'],'replay price')
        for c in (0,e['credits']-1):
            t=f(state,a,b,c)
            need(t['decision']=='HOLD' and not t['words']and t['credits']<=c,'short budget')
            bad+=1
        d[i,m]=z
    need(d['orb24','Frozen']['offline']['nearest']==d['orb25','Frozen']['offline']['nearest']=='8000 0003 0000 0000','pair')
    need(d['orb24','Frozen']['decision']=='IMPOSSIBLE'and d['orb25','Frozen']['decision']=='YES','verdict')
    need(d['c04_hinge','Frozen']['signed_exact']==False and d['c04_hinge','Sign']['signed_exact']==True,'sign')
    pin=d['orb25','Frozen']['binding'];raw=(p/'orb25.bin').read_bytes()
    for k in pin:
        reject(examine,raw,-11,-5,'Frozen',24576,dict(pin,**{k:'mismatch'}))
    reject(examine,(p/'orb24.bin').read_bytes(),-11,-5,'Frozen',24576,pin)
    reject(examine,raw,-11,-5,'Sign',24576,pin)
    reject(examine,raw,0,0)
    reject(examine,raw[:-1]+b'\x01',1,0)
    return dict(examples=events,negative_controls=bad)
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
