"""Validate the faster full-cap backends against independently priced reader logs."""
from pathlib import Path
from collections import Counter
import hashlib,sys,json,lzma
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'meter_speed/deliver'))
if hashlib.sha256((D/'meter_speed/deliver/sprint.py').read_bytes()).hexdigest()!='3c8b46216691d02bf31074afa66dc7b0b16614b1d4b56d0304446c116583d95e':raise ValueError('acceleration pin')
import sprint as turbo
from sprint import base,need,ck
from assay import sha
from assay import listing,dumps,get,tag

def test(a,b,c):
    first=get(a/'receipt.json');ha=sha((a/'receipt.json').read_bytes())
    need(listing(a)==first['files'],'source')
    for p in (b,c):
        t=get(p/'receipt.json');need(listing(p)==t['files'] and t['sources'][0]==ha,'reference')
    cnt=Counter()
    d=hashlib.sha256()
    with lzma.open(a/'wires.xz')as w,lzma.open(b/'calls.jsonl.xz','rt')as left,lzma.open(c/'calls.jsonl.xz','rt')as right:
        for m,p,q in zip(*(map(json.loads,(r/'streams.jsonl').read_text().splitlines())for r in (a,b,c)),strict=True):
            raw=w.read(20480);H=m['planner']['horizon']
            need(sha(raw)==m['raw']==p['raw']==q['raw']and m['id']==p['id']==q['id'],'identity')
            s=ck.make(raw)
            if s:
                obj=turbo.prepare(s)
                need(obj==base.arc.witness.prepare(s),'sign work')
                seal=obj[0].seal
                d.update(bytes.fromhex(tag([seal.digest,obj[0].fee,obj[0].width,obj[0].mult,obj[1]])))
                cnt['signed']+=1
            for side,which,target in ((left,'Shore',p),(right,'Ripple',q)):
                back=getattr(turbo,which)
                r=back.make(raw,H)
                need((r.setup,r.reads,r.route,back.receipt(r))==(target['setup'],target['reads'],target['route'],target['binding']),'plan')
                if which==r.route:need(r.state==seal,'compact')
                for i in range(1,H+1):
                    rec=json.loads(next(side));addr=rec['q']
                    need((rec['id'],rec['i'])==(p['id'],i)and (which in rec)==bool(s),'position')
                    if s:
                        z=back.core(seal,*addr,24576,True)
                        if tag(z)!=rec[which]['trace']:
                            o=getattr(turbo,which.lower()).core(seal,*addr,24576,False)
                            raise ValueError((p['id'],i,addr,which,tag(o)==rec[which]['trace'],{k:(o[k],z[k])for k in o if o[k]!=z[k]}))
                        cnt[which]+=1
                        d.update(bytes.fromhex(tag(z)))
                    if r.route!=which or i==1:
                        z=back.ask(r,*addr)
                        need(tag(z)==rec[r.route]['trace'],'route trace')
                    result=rec[r.route]
                    if i in (1,H//2,H)and 'cuts'in result:
                        need(tag(back.ask(r,*addr,result['v']))==result['trace'],'paid')
                        for cap,v,stopping in result['cuts']:
                            cut=back.ask(r,*addr,cap)
                            need((cut['denied'],cut['credits'],cut['decision'],cut['words'])==(stopping,v,'HOLD',()),'denied')
                            cnt['cut']+=1
                    cnt['policy']+=1
        need(not w.read()and not left.read()and not right.read(),'extra')
    print(dumps(dict(input=ha,verified=cnt,trace=d.hexdigest())),flush=True)
if __name__=='__main__':
    it=iter(map(Path,sys.argv[1:]))
    for a in it:test(a,next(it),next(it))
