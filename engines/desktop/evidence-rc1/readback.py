"""Independent readback and in-memory controls on original captured bytes."""
import contextlib, io, json, struct
from fractions import Fraction as F
from pathlib import Path
import reference as R
import records,controls,independent_reader,wire,judge,metrics as M
from reference import need,sha,line
from metrics import PASS,FAIL,HOLD

def read_again(rows):
    out=io.StringIO()
    with (records.HERE/'evidence/raw.txt').open('r',encoding='ascii') as f,contextlib.redirect_stdout(out):
        independent_reader.readback(f)
    raw=out.getvalue().encode('ascii')
    expected=''.join(f"{r['index']} {r['mode']} {r['fallback']} {r['accuracy']} {r['proxy']}\n" for r in rows).encode()
    need(raw==expected,'independent reader disagrees')
    return raw

def extract_case(index):
    s=list(R.specs())[index]
    with (records.HERE/'evidence/raw.txt').open('rb') as raw:
        for _ in range(19*index):raw.readline()
        return s,wire.group(raw,index,s)

def mutation_tests():
    # Fresh objects only. These tests also check physical records, not just identifiers.
    s,g=extract_case(8)
    entry,obs,diag=judge.make_case(8,s,g)
    actual=json.loads((records.HERE/'results/index.jsonl').read_bytes().splitlines()[8])
    need(entry==actual,'source of negative controls')
    claims=list(judge.judgements(s,g,entry,obs,diag,actual))
    need(claims[0]['fixture_evidence']==PASS,'positive control')
    out={}
    def probe(name,parts,description):
        try:
            x=wire.group(io.BytesIO(b''.join(parts)),8,s)
            current,w,d=judge.make_case(8,s,x)
            _=list(judge.judgements(s,x,current,w,d,actual))
        except ValueError as exc:
            out[name]=dict(status='REJECTED',reason=str(exc))
            need(description in str(exc),'wrong reason '+name+' '+str(exc))
        else:raise ValueError('accepted changed row '+name)
    orig=list(g['parts'])
    mod=orig.copy();r=mod[9].split()
    z=bytearray.fromhex(r[-1].decode())
    struct.pack_into('<d',z,63*8,2.0**-20)
    r[-1]=z.hex().encode();mod[9]=b' '.join(r)+b'\n'
    alt=wire.parse_row(mod[9],8,'FP64',True,g['wire'])
    need(M.delivery((F(1),F(1)),0,alt['z'])==PASS,'should still be accurate')
    probe('altered_output_coordinate_63',mod,'locked record')
    mod=orig.copy();mod[9],mod[10]=mod[10],mod[9]
    probe('exchange_requests',mod,'row identity')
    # Copy an entire delivery from a different query, retaining the original row label.
    _,other=extract_case(14)
    mod=orig.copy()
    t=other['parts'][9].split();t[1]=b'8';mod[9]=b' '.join(t)+b'\n'
    probe('wrong_observation_same_mode',mod,'locked record')
    mod=orig.copy()
    mod[2],mod[3]=mod[3],mod[2]
    probe('wrong_packet_order',mod,'record order')
    mod=orig.copy();tokens=mod[1].split()
    payload=bytearray.fromhex(tokens[-1].decode());payload[0]^=1
    tokens[-1]=payload.hex().encode();mod[1]=b' '.join(tokens)+b'\n'
    probe('wrong_stored_word',mod,'stored BF16/order')
    mod=orig.copy();t=mod[9].split();t[17]=b'-';mod[9]=b' '.join(t)+b'\n'
    probe('missing_budget',mod,'vectors/absent refusal')
    mod=orig.copy();t=mod[9].split()
    payload=bytearray.fromhex(t[17].decode());struct.pack_into('<d',payload,40,float('inf'))
    t[17]=payload.hex().encode();mod[9]=b' '.join(t)+b'\n'
    probe('infinite_bound',mod,'finite doubles')
    mod=orig.copy()
    t=mod[15].split();a=bytearray.fromhex(t[4].decode());a[0]^=1;t[4]=a.hex().encode()
    mod[15]=b' '.join(t)+b'\n'
    probe('single_inconsistent_radius',mod,'unequal observations')
    _,different=extract_case(0)
    mod=orig.copy()
    mod[15]=different['parts'][15].replace(b'W 0 ',b'W 8 ',1)
    need(mod[15]!=orig[15],'helper must differ')
    probe('mispaired_helper',mod,'locked record')
    proof=actual['records'][0].copy()
    proof.pop('proof')
    check=judge.binding(actual['records'][0],proof)
    need(check==HOLD,'absent witness must hold')
    out['detached_absent_proof']=dict(status=check)
    out['unchanged_original']=dict(status=claims[0]['fixture_evidence'])
    # Same tensor, same format, a different b label at d=0. Its proof is not interchangeable.
    s2,g2=extract_case(24)
    e2,_,_=judge.make_case(24,s2,g2)
    need(entry['raw']['stored_sha256']==e2['raw']['stored_sha256'],'duplicate tensor control')
    other=judge.binding(actual['records'][0],e2['records'][0])
    need(other==FAIL,'wrong label despite identical tensor')
    out['same_tensor_wrong_fixture']=dict(status=other)
    return out

def single(index,mode,enabled):
    need(0<=index<618,'fixture number')
    s,g=extract_case(index)
    entry,obs,diag=judge.make_case(index,s,g)
    actual=json.loads((records.HERE/'results/index.jsonl').read_bytes().splitlines()[index])
    j=R.ROUTES.index((mode,enabled))
    r=list(judge.judgements(s,g,entry,obs,diag,actual))[j]
    native=g['rows'][j]
    return dict(row=r,exact_return=[R.rat(t) for t in native['z']],returned_bits_le=native['z_raw'],
                exact_proxy=[R.rat(t) for t in native['y']],proxy_bits_le=native['y_raw'],
                proof_commitment=entry['records'][j],source=entry['source'],
                weight_observation=obs['fast' if r['route']=='fast' else 'tier1b'] if r['delivered'] else None,
                token_classes=obs['physical_weight_class'])

