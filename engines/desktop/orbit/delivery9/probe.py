"""Private raw-wire sample verifier. No third-party modules, GPU or network."""
from pathlib import Path
import argparse,json,sys
D=Path(__file__).resolve().parent
ROOT=D.parent
sys.path[:0]=[str(D),str(ROOT/'orbit9'),str(ROOT/'plane_truth'),str(ROOT/'orbit_prior'/'deliver')]
import negative_zero as fix,oracle,taylor
from switch import split as sp
from reader import sha,unpack,need,pack
sw=fix.sw
def fmt(codes):return ' '.join('%04x'%c for c in codes)
def examine(raw,a,b,policy='Frozen',cap=24576,pin=None):
    need(type(raw)is bytes and policy in ('Frozen','Sign') and type(cap)is int and 0<=cap<=24576,'policy')
    need(type(a)is int and type(b)is int and 1<=abs(a)+abs(b)<=16,'query')
    rows=unpack(raw)
    need(pack(rows)==raw,'canonical encoding')
    record=sw.start(raw)
    proof=sw.receipt(record)
    label=dict(**proof,policy=policy)
    if pin is not None:
        need(type(pin)is dict and label==pin,'trusted pin mismatch')
        record=sw.receive(raw,record.state.packet,proof)
    call=fix.ask if policy=='Sign' else sw.ask
    z=call(record,a,b,cap)
    result=z['decision'];codes=z['words']
    ref=oracle.reference(rows,(a,b))
    truth=taylor.Original(rows).check(a,b,codes)
    need(tuple(truth['nearest'])==ref.closest and truth['feasible']==ref.feasibility,'independent readers')
    need(result in ('YES','IMPOSSIBLE','HOLD')and z['credits']<=cap,'decision')
    if result=='YES':need(len(codes)==4 and ref.check(codes)[0]=='PASS','actual')
    else:need(not codes and (result=='HOLD'or ref.feasibility=='IMPOSSIBLE'),'abstention')
    return dict(binding=label,receiver_pin_checked=pin is not None,query=[a,b],cap=cap,
        decision=result,delivered=fmt(codes),credits=z['credits'],pages=z['visits'],
        offline=dict(nearest=fmt(ref.closest),feasible=ref.feasibility,ties=truth['ties'],zeros=truth['zeros']),
        signed_exact=(tuple(codes)==ref.closest)if codes else None)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wire',type=Path);p.add_argument('a',type=int);p.add_argument('b',type=int)
    p.add_argument('--cap',type=int,default=24576);p.add_argument('--policy',choices=['Frozen','Sign'],default='Frozen')
    p.add_argument('--pin',type=Path)
    a=p.parse_args()
    print(json.dumps(examine(a.wire.read_bytes(),a.a,a.b,a.policy,a.cap,
                             None if a.pin is None else json.loads(a.pin.read_bytes())),indent=2,sort_keys=True))
if __name__=='__main__':main()
