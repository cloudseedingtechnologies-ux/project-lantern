"""End-to-end capacity, rounding, and record controls. Standard library only."""
from pathlib import Path
import runpy,sys,json,hashlib,copy
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import visit,prices,prism,store
from store import need
PC=runpy.run_path(str(ROOT/'prism_review/checks.py'))
HC=PC['C']
B=PC['V']
V=prices.V
def sha(b):return hashlib.sha256(b).hexdigest()
def controls():
    rom,axis,direct=HC['tables']()
    need(store.make()==rom,'powers')
    tests=Counter()
    def reject(label,f,*args):
        try:f(*args)
        except ValueError:
            tests[label]+=1
            return
        raise ValueError('unexpected acceptance '+label)
    def change(b,i):
        return b[:i]+bytes([b[i]^1])+b[i+1:]
    cases=HC['CASES']+tuple(k for k,mode,n in PC['CASES']if k not in HC['CASES'])
    checks=[]
    for k in cases:
        rows,old,spec,_=HC['mock'](k,axis,direct)
        z,_=store.b.build(rows,store.b.make())
        packet,m=store.extend(rows,rom,z)
        lite,_=store.extend(rows,rom,z,'Lite')
        need(z==old and packet==spec and lite==prices.lite(packet),'fixture mismatch')
        boxes=V['layout'](rows,z,packet,rom)
        extra={}
        for label,policy in (('Key480','Direct'),('Axis480','Axis'),('Prism','Auto')):
            px,pm=prism.extend(rows,rom,z,policy)
            bb=B['layout'](rows,z,px,rom)
            need(pm['tails']==sum(s is not None for _,s,_ in bb.values()),'screen')
            need(PC['fixture'](k,pm['formula'],pm['tails'],axis,direct)[2]==px,'Prism bytes')
            extra[label]=(px,bb,pm)
        need(extra['Prism'][0]in(extra['Key480'][0],extra['Axis480'][0]),'choice')
        checks.append(dict(halo=m['tails'],prism=pm['tails'],bits=pm['bits'],old=sha(z),halo_packet=sha(packet),
                           choice=pm['route'],prism_packet=sha(px)))
        methods={'Lite':(lite,boxes,None),'Halo':(packet,boxes,None),'Jump':(packet,boxes,None),**extra}
        seen=set()
        for q in store.Q:
            truth=V['T']['reference'](rows,q)
            for label,(pkt,bb,meta)in methods.items():
                j=label not in ('Lite','Halo')
                p=meta is not None
                v=visit.read(pkt,rom,q,jump=j,prism=p)
                prices.verify(v,bb[q],q,pkt,label)
                V['verify_truth'](truth,bb[q])
                answer=v['outcome']
                if answer=='YES':need(truth.check(v['words'])[0]=='PASS','vote')
                elif answer=='IMPOSSIBLE':need(truth.feasibility=='IMPOSSIBLE','impossible')
                elif label!='Lite':need(bb[q][1]is not None,'first-only guarantee')
                tests[label+'_'+answer]+=1
                tag=label,answer,len(v['visits']),v['attempts']
                if tag in seen:continue
                seen.add(tag)
                c=v['credits']
                need(visit.read(pkt,rom,q,c,j,p)==v,'limit')
                for cap in (0,4,c//2,c-1):
                    w=visit.read(pkt,rom,q,cap,j,p)
                    need(w['denied']and w['outcome']=='HOLD'and not w['words']and w['credits']<=cap,'missed cap')
                    tests['budget_negative']+=1
                for which in ('visits','trace','credits','words','units','negative'):
                    bad=copy.deepcopy(v)
                    if which=='visits':bad[which][0]+=1
                    if which=='trace':bad[which][-1]['mask']^=1
                    if which=='credits':bad[which]+=1
                    if which=='words':bad[which]=(1,1,1,1) if not bad[which] else (bad[which][0]^1,*bad[which][1:])
                    if which=='units':bad[which]['wide']+=1
                    if which=='negative':bad[which]={}
                    reject('event_'+which,prices.verify,bad,bb[q],q,pkt,label)
        # Test integrity failures separately from the reader's assumed seal.
        for op,pk in ((V['layout'],packet),(B['layout'],px)):
            for loc in (0,10,507,6144,15871):
                reject('packet',op,rows,z,change(pk,loc),rom)
            reject('ROM',op,rows,z,pk,change(rom,69640))
    # An exactly-zero target demands a zero word, regardless of a possible
    # bias in the separable high arithmetic. A tie is a proposal test.
    for title,rows,q in [
        ('cancellation',((1,-1,1,-1,0,0),(0,0,-1,1,0,0))*1024,(1,1)),
        ('tie',((0,0,128,0,0,0),)*2+((0,0,1,0,0,0),)+((0,0,0,0,0,0),)*2045,(1,0))]:
        z,_=store.b.build(rows,store.b.make());pkt,m=prism.extend(rows,rom,z)
        which=B['layout'](rows,z,pkt,rom)
        vote=visit.read(pkt,rom,q,jump=True,prism=True)
        r=V['T']['reference'](rows,q)
        prices.verify(vote,which[q],q,pkt,'Prism')
        need(vote['words']==store.b.read(z,store.b.make(),q)['words']and r.check(vote['words'])[0]=='PASS','proposal')
        if title=='tie':need(vote['words']!=r.closest,'rounded as exact midpoint')
        else:need(vote['words']==(0,0,0,0),'true zero')
        checks.append(dict(special=title,words=vote['words'],nearest=r.closest,actual=r.check(vote['words'])[0]))
    for q in ((0,0),(17,0),(1,16),(True,0),(0.0,1)):
        reject('query',visit.read,pkt,rom,q)
    for cap in (True,-1,24577):
        reject('cap',visit.read,pkt,rom,(1,0),cap)
    print(json.dumps(dict(status='PASS',rom=sha(rom),fixtures=checks,counts=tests),indent=2,sort_keys=True))
if __name__=='__main__':
    need(__debug__ and sys.flags.isolated and sys.flags.no_site,'use -IBS')
    controls()
