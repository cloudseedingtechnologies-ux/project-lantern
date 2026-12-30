"""Compare the fixed radial policy on all calls. Bind proofs and every selected answer to a wire."""
from pathlib import Path
import sys,lzma,json,hashlib
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import reader11 as x
import grade,tensor
from spectrum import need,sha,old
from assay import snapshot,listing,dumps,get,fmt,tag,numeric,truth

def compact(s,meta):
    ev,notes=x.witness.prepare(s)
    z=ev.seal
    need(s.raw==meta['raw'] and s.digest==meta['compact']['packet'] and ev.width<=1023 and
         ev.mult<=511 and ev.fee<=1400000 and z.used<=7680 and len(z.packet)==15872 and
         not any(z.packet[z.used:]) and list(x.ck.decode(z.packet))==list(x.ck.decode(s.packet)),'seal')
    return ev,dict(fee=ev.fee,status=ev.status,mult=ev.mult,width=ev.width,proofs=ev.proofs,notes=notes,
        bytes=z.used,packet=z.digest,reads=ev.public_reads+512*((s.used+511)//512))
def assess(v,e,rows):
    k=tuple(int(s,16)for s in e['nearest'].split())
    truth_label=e['truth']
    y=v['decision'];w=tuple(v['words'])
    need((y=='YES'and len(w)==4)or (y in ('HOLD','IMPOSSIBLE')and not w),'response')
    need(y=='HOLD' or (y=='YES')==(truth_label=='POSSIBLE'),'truth')
    need(not v['denied'] and 0<v['credits']<=24576 and v['attempts']<=10 and v['visits']<=15,'caps')
    miss=sign=diff=0
    if w and w!=k:
        ref,target,state,*_=truth(rows,e['q'])
        need((target,state)==(k,truth_label)and ref.check(w)[0]=='PASS','non-nearest')
        diff=sum(1<<i for i,(l,r)in enumerate(zip(w,k,strict=True))if l!=r)
        need(not (diff & ~v['uncertain']),'silent difference')
        miss=int(numeric(w)!=numeric(k));sign=1-miss
    return dict(y=y,w=fmt(w),v=v['credits'],b=v['public_reads']+v['visits']*512,visits=v['visits'],
        attempts=v['attempts'],miss=miss,sign=sign,mismatch=diff,risk=v['uncertain'],
        cert=int(y=='YES' and not v['uncertain']))
def main(src,out):
    desc=get(src/'receipt.json')
    need(desc['files']==listing(src),'input manifest')
    strict=desc['strict']
    out.mkdir(mode=0o700)
    data=Counter();counts=Counter()
    with lzma.open(src/'wires.xz','rb')as wires,lzma.open(src/'ledger.jsonl.xz','rt')as ledger, \
        (out/'streams.jsonl').open('x')as meta,lzma.open(out/'calls.jsonl.xz','xt',preset=2)as fh:
        for m in map(json.loads,(src/'streams.jsonl').read_text().splitlines()):
            raw=wires.read(20480);need(sha(raw)==m['raw'],'source')
            rows=old.unpack(raw);p=m['planner'];h=p['horizon']
            s=x.ck.make(raw)
            if s:
                ev,a=compact(s,m)
                data.update(n[3]for n in a['notes'])
                data[a['status']]+=1
            else:ev=a=None
            selected=x.make(raw,h)
            target=x.receipt(selected)
            use=selected.route=='Arc'
            need(selected.raw==m['raw'] and use==(p['route']=='Ray'),'selection')
            if use:
                need(selected.state==ev.seal and
                    (selected.setup,selected.reads)==(p['probe']+s.screen+s.extra+ev.fee,
                     p['probe_reads']+20480+a['reads']),'arc cost')
            else:
                need((selected.setup,selected.reads,target['packet'])==(p['setup'],p['reads'],p['packet']),'dense cost')
            if strict:
                checked=x.receive(raw,h,selected.state.packet,target)
                need(x.receipt(checked)==target,'reconstruction')
            uid=m['id']
            meta.write(dumps(dict(id=uid,raw=m['raw'],certificate=a,binding=target,setup=selected.setup,
                reads=selected.reads,route=selected.route,horizon=h))+'\n')
            meta.flush()
            probes=set()
            for j in range(1,h+1):
                e=json.loads(next(ledger));q=e['q']
                need(e['id']==uid and e['index']==j,'row identity')
                row=dict(id=uid,i=j,q=q)
                if s:
                    call=lambda t:x.compact_call(ev.seal,*q,t)
                    obj=call(24576)
                    arc=assess(obj,e,rows)
                    need(arc['v']<=obj['reserve']<=24576 and obj['mult']<=511 and obj['width']<=1023,'proof reserve')
                    row['arc']=arc
                    row.update(direct=obj['direct'],fixes=obj['fixes'],prefix=obj['prefix'],extra=obj['extra'],
                        deferred=obj['deferred'],bound=obj['reserve'],width=obj['width'],mult=obj['mult'],tag=tag(obj))
                    if not obj['direct']:
                        ly=e['results']['Lift']
                        need((ly['v']+obj['extra']+obj['prefix'],ly['y'])==(arc['v'],arc['y'])and
                             tag(obj['stages'])==tag(e['stage']['stages']),'calculation')
                    else:
                        need(not arc['mismatch'] and arc['cert'] and arc['y']=='YES' and arc['visits']==1,'shortcut')
                    probe=(obj['plan'],obj['direct'],bool(obj['fixes']),obj['decision'],obj['deferred'])
                    if strict or probe not in probes:
                        row['cuts']=grade.captest(obj,call);probes.add(probe)
                if use:
                    if strict or j==1:need(obj==x.ask(selected,*q),'selected')
                    value=arc
                else:
                    chosen=x.ask(selected,*q)
                    value=assess(chosen,e,rows)
                    need(all(value[k]==e['results']['Checked'][k]for k in value),'dense replay')
                    row['dense_tag']=tag(chosen)
                for k in ('cert','miss','sign','v','b'):counts[k]+=value[k]
                counts[value['y']]+=1
                counts['direct']+=int(use and row['direct'])
                counts['peak']=max(counts['peak'],value['v'])
                counts['visits']=max(counts['visits'],value['visits'])
                fh.write(dumps(row)+'\n')
            print('checked',uid,selected.route,file=sys.stderr,flush=True)
        need(not wires.read()and not ledger.read(),'trailing')
    payload=dict(source=sha((src/'receipt.json').read_bytes()),counts=counts,proofs=data,files=listing(out))
    snapshot(out/'receipt.json',payload)
    print(dumps(payload))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
