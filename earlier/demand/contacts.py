"""Readback of stronger count ambiguity probes. Each pair is a separate post-reveal control."""
from pathlib import Path
import sys,json,os,struct,math
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'demand6'),str(D/'mass6'),str(D/'mass_peer')]
import run
from inputs import get,dump,need
from run import physical,bill,branch,eager,eager_bill,ref
import proof,make,search
def pairs():
    h=search.construct(12,list(range(1,23)))
    yield 'linear22',h['q'],22,make.open_case(h)
    h=search.construct(13,search.cycles(22,24))
    yield 'linear24',13,24,[make.wire(h['count'+str(i)],h['values'],1)for i in (0,1)]
    for p in sorted((D/'mass6'/'recipes').glob('*.json')):
        h=get(p)
        yield p.stem,h['q'],h['degree'],[make.wire(h['count'+str(i)],h['values'],1)for i in (0,1)]
    for s in get(D/'mass_peer'/'witnesses.json'):
        yield 'joint'+str(s['order']),1,s['order'],proof.material(s)
def portal(raw,q,box,truth,words,rom):
    lk=branch.seal(raw,'Line102');br=branch.seal(raw,'Branch102')
    pk=eager.seal(raw);boxes=ref.assess(raw,br,lk)
    need(physical.packet_row(pk,q)==(boxes[q][2],int(boxes[q][1]==498),list(boxes[q][0])),'packet')
    target=boxes[q]
    run.physical_check(target,box)
    summary={}
    for m,k in [('Line102',lk),('Branch102',br),('EagerReuse',pk),('Swift',run.swift.build(raw,rom))]:
        if m=='Swift':
            z,cuts=run.test_swift(k,rom,q,box)
        else:
            if m=='EagerReuse':
                a=run.zero102.SignedReceiver(raw,k).ask(q)
                charge=lambda t:eager_bill.measure(k,q,t)
            else:
                a=branch.Client(raw,m,k).ask(q)
                charge=lambda t:bill.charged(k,q,m,t)
            z=charge(24576)
            cuts=run.verify_signed(charge,a,target,z)
        w=z['words'];v=z['outcome']
        if v=='YES':need(v==truth and physical.decision(box,w)[0]=='YES','positive')
        else:need(not w and v in (truth,'HOLD'),'other')
        summary[m]=dict(verdict=v,delivered=physical.fmt(w),nearest=bool(w and list(w)==list(words)),credits=z['credits'],tries=z['attempts'],route=z['route'],cuts=cuts)
    return summary
def main(out):
    os.umask(0o077);out.mkdir()
    rows=[]
    rom=run.swift.make()
    for name,q,d,pair in pairs():
        r=make.verify(pair,q)
        need(r['first_separating_moment']==d and r['support']==257,'geometry')
        # Coordinates can be zero even if their signed numerators are not.
        r.update(name=name,active_lanes=sum(any(v[j] for v in struct.iter_unpack('<5h',pair[0]))for j in range(1,5)))
        for i,(entry,raw)in enumerate(zip(r['rows'],pair)):
            f=out/(name+'_'+str(i)+'.bin')
            with f.open('xb')as h:h.write(raw)
            need(f.read_bytes()==raw,'readback')
            entry.update(arms=portal(raw,q,entry['bounds'],entry['decision'],entry['words'],rom))
            print(name,i,entry['decision'],[entry['arms'][k]['verdict']for k in ('EagerReuse','Line102','Branch102','Swift')],flush=True)
        rows.append(r)
    dump(out/'contacts.json',rows)
if __name__=='__main__': main(Path(sys.argv[1]))
