"""Offline reconstruction and directed checks from raw physical controls."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import sys,json
D=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(D/'horizon10')]
import compact as c,reach,moment,repair
from spectrum import need
src=D/'budget480/deliver/contact.py'
need(sha256(src.read_bytes()).hexdigest()=='7f53fcdf8e3028f0aa796b1f604c1c4f22d27c58a261afa5a07189c14c8aed3f','source')
tools=run_path(str(src))
def test(s):
    u=moment.add(s)
    q=tools['QUERY']
    out=[]
    for mode in ('Light','Mono','Lift','Ray'):
        r=repair.ask(u.seal,*q)if mode=='Ray'else reach.ask(s,*q,mode)
        need(r['decision']=='YES'and not r['denied'],'accuracy')
        attempt=r['credits']
        if mode=='Ray':
            need(repair.ask(u.seal,*q,attempt)==r,'exact')
            for cap in (attempt-1,0):
                fail=repair.ask(u.seal,*q,cap)
                need(fail['denied'] and fail['decision']=='HOLD'and not fail['words']and not fail['stages'],'cut')
        out.append([mode,r['words'],r['uncertain'],attempt,r['width'],r.get('fixes',[])])
    return u,out
def main():
    data=[]
    for sign in (False,True):
        for start in tools['STARTS']:
            rows=tools['rows'](start,sign)
            w=tools['sign_witness'](tools['group'](rows),sign)
            raw=tools['wire'](rows)
            s=c.make(raw)
            expected=(0x3f00,32768 if sign else 0,0,0)
            ev,v=test(s)
            need(v[-1][1]==expected and not v[-1][2],'signed nearest')
            need(all(x[1]==expected or x[2]for x in v),'undetected')
            data.append(dict(start=start,sign=sign,expected=expected,source=s.raw,packet=ev.seal.digest,size=ev.seal.used,
                prep=s.screen+s.extra,extra=ev.fee,width=ev.width,mult=ev.mult,relations=ev.proofs,outputs=v,independent=w))
    print(json.dumps(data,sort_keys=True,indent=2))
if __name__=='__main__':main()
