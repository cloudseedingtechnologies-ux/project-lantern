"""Replay the entire locked row set, including packet comparison with the prior release."""
import csv, io, json, struct, hashlib
from pathlib import Path
from collections import Counter, defaultdict
import reference as R, wire, judge, controls
from reference import sha,need,line,dump
from sources import PINS,CARBON
HERE=Path(__file__).resolve().parent
PRIOR={6:'constant_neutral',8:'constant_threshold',10:'constant_edge',14:'constant_shift',
       64:'positive_tail',65:'true_zero',67:'unit_tail'}
def prior():
    b=(HERE/'evidence/v12-original-O3.txt').read_bytes()
    need(sha(b)=='e4105a76b5a448f59b0fe511899299e00cfa5ef49b4c654f326c50d9b68c6e2b','v1.2 overlap digest')
    lines=b.splitlines()
    return {lines[i].split()[1].decode():lines[i:i+16] for i in range(0,len(lines),16)}
def compare12(i,g,old):
    case=PRIOR[i]
    v=old[case]
    q=bytes.fromhex(v[0].split()[-1].decode())
    packets=[bytes.fromhex(x.split(b' ',3)[3].decode()) for x in v[1:9]]
    w=g['parts'][15].split()
    result=dict(index=i,label12=case,query=g['q']==q,packet_bytes=packets==g['wire'],
                fast_weight_observation=[w[0],*w[2:]]==v[9].split(),responses=[])
    for k in range(6):
        r=g['parts'][9+k].split()
        old=v[10+k].split()
        new=[r[0],*r[2:10],r[17],r[19],r[20]]
        result['responses'].append(dict(mode=int(r[2]),fallback=int(r[3]),flags_counts=old[:9]==new[:9],
                                      budget=old[9]==new[9],proxy=old[10]==new[10],output=old[11]==new[11]))
    result['identical']=all(result[t] for t in ['query','packet_bytes','fast_weight_observation']) and all(
        all(m[t] for t in ['flags_counts','budget','proxy','output']) for m in result['responses'])
    return result

def csv_blob(rows):
    need(rows,'empty table')
    out=io.StringIO(newline='')
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for r in rows:
        need(r.keys()==rows[0].keys(),'row schema')
        w.writerow(r)
    return out.getvalue().encode()
def verify_source():
    ev=HERE/'evidence'
    capture=json.loads((ev/'capture.json').read_bytes())
    need(capture['archive']==PINS[CARBON][1] and capture['calls']==3708 and capture['fixtures']==618
            and capture['exit_code']==0 and capture['process_count']==1,'capture provenance')
    need(capture['observer_sha256']==sha((HERE/'probe.cpp').read_bytes()),'observer')
    need(capture['checker_pin']==sha((HERE/'frozen/CHECKER.sha256').read_bytes()),'precommit')
    need(capture['reference_pin']==sha((HERE/'frozen/REFERENCE.sha256').read_bytes()),'reference')
    h=hashlib.sha256(struct.pack('<I',618))
    for s in R.specs():h.update(R.tensor(s))
    need(h.hexdigest()==capture['input_stream_sha256'],'input identity')
    with (ev/'raw.txt').open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==capture['raw_sha256'],'raw transcript')
    return capture
def adjudicate(locked):
    # "locked" is the sender's immutable transport ledger, or None only at first sealing.
    meta=verify_source()
    previous=prior()
    rows=[]; old=[]; ledger=[]; wobs=[]; dup={}; repeats=[]
    ctr=controls.tests()
    need(ctr==json.loads((HERE/'frozen/preflight.json').read_bytes())['tests'],'preflight controls')
    actual_control=None
    frozen=(HERE/'frozen/reference.jsonl').read_bytes().splitlines(keepends=True)
    if locked is not None:need(len(locked)==len(frozen),'incomplete ledger')
    with (HERE/'evidence/raw.txt').open('rb') as raw:
        for i,s in enumerate(R.specs()):
            g=wire.group(raw,i,s)
            entry,w,obs=judge.make_case(i,s,g)
            need(sha(frozen[i])==entry['reference_sha256'],'fixture reference changed')
            ledger.append(line(entry));wobs.append(line(w))
            if i in PRIOR:old.append(compare12(i,g,previous))
            expected=json.loads(locked[i]) if locked is not None else entry
            group=list(judge.judgements(s,g,entry,w,obs,expected))
            need(len(group)==6,'six settings per fixture')
            if actual_control is None and any(k['fixture_evidence']=='PASS' for k in group):
                actual_control=controls.row_tests(s,g,entry,w,group)
            # Strip only the varying fixture sequence for identical-input comparisons.
            outcome=sha(b''.join(b.split(b' ',2)[2] for b in g['parts'][1:]))
            earlier=dup.setdefault(entry['raw']['stored_sha256'],(i,outcome))
            if earlier[0]!=i:repeats.append(dict(first=earlier[0],repeated=i,identical=earlier[1]==outcome))
            rows.extend(group)
        need(raw.read(1)==b'','trailing observations')
    need(len(rows)==3708 and len({r['key'] for r in rows})==len(rows),'missing or repeated request')
    need(actual_control is not None,'no positively verified row')
    need(len(old)==7 and len(dup)==570,'coverage')
    ctl=dict(preflight=ctr,record_tests=actual_control)
    rawfiles={'index.jsonl':b''.join(ledger),'weights.jsonl':b''.join(wobs),'rows.csv':csv_blob(rows),
              'controls.json':line(ctl),'v12-overlap.json':line(old),'duplicates.json':line(repeats)}
    return rows,rawfiles
