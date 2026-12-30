"""Isolated signed-axis moments can recover key sums. Record a stronger impossibility test."""
import sys,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from packed_trial import controls
from trial import O,R,ROOT,snapshot,need,Counter
import anchors as A
from anchors import E,K
sys.path.insert(0,str(ROOT/'limitscheck'))
from families import twins

def opposite():
    for k in (7,8,9):
        for s in (-1,1):yield 'opposite'+str(k),s,twins(k,s)
    for k in (7,8):
        for s in (-1,1):yield 'unit'+str(k),s,twins(k,s,layout='unit')
def run(out,check=True):
    poly=R.coeffs(ROOT/'sources')
    pg=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    source=ROOT/'limits/aggregate'
    base=json.loads((source/'report.json').read_bytes())['experiments']
    traces=json.loads((source/'proofs.json').read_bytes())
    extra=iter(json.loads((out/'extra_proofs.json').read_bytes())) if check else None
    proof=[];records=[];negative=[];table={}
    for j,(name,amp,rs) in enumerate([*controls(),*opposite()]):
        st,meta=R.seal(rs,poly)
        observed=snapshot(st)
        packet=A.seal(rs,st)
        axis=A.fixed(st)
        q=(('fixture',name,len(rs),0,1,0),(1,0,0),(0,)*61)
        if j<len(traces):ref=traces[j]
        else:ref=next(extra) if check else None
        answers,w=R.ask(st,meta,[q],ref)
        t=answers[0]
        how,word=A.answer(st,q,t,packet)
        if j<len(base):
            need(word and (base[j]['words'] is None or word==base[j]['words']),'earlier loss')
        else:
            proof.append(w)
            need(t['hex'] is None and word is None,'unsound answer on opposed inputs')
            flags=(packet,K.seal(rs,st),E.seal(rs,st))
            need(flags==(b'\x00',)*3,'unexpected flag')
            if amp==-1:table[name]=(meta,observed,flags,t,w)
            else:need(table.pop(name)==(meta,observed,flags,t,w),'opposite states')
        # Check values directly across all physical keys before judging output.
        vals=[list(x[2]) for x in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]
        if packet!=b'\x00':
            need(K.box(A.decode(st,packet),q)==E.attention(st,q,vals),'key reconstruction')
            try:A.verify(rs,st,b'\x00')
            except ValueError:negative.append([name,amp,'changed flag'])
            else:raise ValueError('wrong packet accepted')
        vs=O.densify([x[:3] for x in rs],'initial')
        data,old=O.problem([(*v[:4],r[3]) for v,r in zip(vs,rs,strict=True)],(0,1,0,q[1],q[2]),pg)
        true=O.summed(data)
        need(old==t['old_hex'],'D64')
        truth=O.judge(true,old)
        outcome=O.judge(true,word) if word else None
        if word:
            need(outcome['status']=='PASS' and (word==old)==(truth['status']=='PASS'),'result')
            if old!=word:need(outcome['upper_ppq']*200<=10**15,'tight accuracy')
        else:need(truth['status']=='FAIL','lost accurate result')
        records.append(dict(name=name,amp=amp,state=meta['seal'],extra=packet.hex(),terms=t['terms'],
             extended=R.phash(['individual-axis-v1',meta['seal'],packet.hex()]),old=old,old_check=truth,
             decoded_words=word,route=how,score=outcome,axis_reads=len(axis),used_axis=sorted(v[0] for v in axis.values())))
    need(not table and (extra is None or next(extra,None) is None),'trace')
    for v in (0,1,2,127,128,129,2**74,3**64-1,3**64):need(A.number(A.encode(v))==v,'integer encoding')
    for malformed in (b'',b'\x80',b'\x00\x00',b'\x81\x00',b'\x7f'*16):
        try:A.number(malformed)
        except ValueError:negative.append(['bad encoding',malformed.hex()])
        else:raise ValueError('accepted malformed integer')
    first=records[:24];hard=records[24:]
    report=dict(earlier24=dict(Counter(t['route'] for t in first)),opposite10=dict(Counter(t['route'] for t in hard)),
         max_bytes=max(len(bytes.fromhex(t['extra'])) for t in records),max_extra_moments=max(t['axis_reads'] for t in records),
         worst_changed_upper_ppq=max(t['score']['upper_ppq'] for t in first if t['route']=='replaced'),
         rejected=negative,records=records)
    if not check:out.mkdir(mode=0o700)
    for k,v in {'report':report,'extra_proofs':proof}.items():
        file=out/(k+'.json')
        if check:need(R.canonical(v)==R.canonical(json.loads(file.read_bytes())),'drift')
        else:R.dump(file,v)
    print(json.dumps({k:v for k,v in report.items() if k not in ('records','rejected')},sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:run(ROOT/'limits/axis')
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]),False)
    else:raise SystemExit('anchor_trial.py [--propose FRESH_OUTPUT]')
