"""Finite v1.1 evidence lab. All records are synthetic and in memory.
The test receipt is a narrow per-head object. No authentication or clock claims."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from copy import deepcopy
import json,struct,sys
from receiver import inspect,fixture

def check_case(k,actual,witness,obj):
    # 'witness' is the independently preserved delivered vector. The fixture
    # generator and numerical contract live on the receiver side.
    record_ok=(actual==witness)
    if actual is None:return dict(identity='missing',proof='hold',numeric='hold')
    try:truth=inspect(k,actual)
    except ValueError:return dict(identity='match' if record_ok else 'disagree',proof='reject',numeric='invalid')
    proof='hold' if obj is None else 'replayed' if truth==obj else 'reject'
    return dict(identity='match' if record_ok else 'disagree',proof=proof,numeric=truth['direct'])

def roster(dispatch,children,end):
    # Independently expected dispatch. Arrivals and completion can differ.
    expected=[(p,attempt,c) for p,attempt,count in dispatch for c in range(count)]
    if end is None:return 'hold'
    if Counter(expected)!=Counter(children):return 'reject'
    if end:return 'hold'
    return 'complete'

def run(path):
    raw=(path/'returns.f32le').read_bytes()
    receipt=json.loads((path/'receipt.json').read_text())['proofs']
    a=raw[256:512];b=bytes(256)
    good=receipt[1];changed=inspect(1,b)
    edited=deepcopy(good);edited['returned_id']=sha256(b).hexdigest()
    bad_budget=deepcopy(good);bad_budget['upper_units']['rho']='0'
    if int(good['upper_units']['rho'])<=0:raise ArithmeticError
    # Transport is recomputed per variant and never enters the scientific decision.
    cases=[
       ('clean',a,a,good,'match','replayed','pass'),
       ('changed_return_original_witness',b,a,good,'disagree','reject','fail'),
       ('stale_proof_matching_observer',b,b,good,'match','reject','fail'),
       ('updated_id_stale_contents',b,b,edited,'match','reject','fail'),
       ('zero_rho',a,a,bad_budget,'match','reject','pass'),
       ('honest_but_wrong',b,b,changed,'match','replayed','fail'),
       ('missing_proof',a,a,None,'match','hold','pass'),
       ('missing_return',None,a,good,'missing','hold','hold'),
       ('nonfinite',struct.pack('<f',float('nan'))+a[4:],a,good,'disagree','reject','invalid'),
       ('truncated_return',a[:-1],a,good,'disagree','reject','invalid'),
       ('wrong_query',a,a,receipt[2],'match','reject','pass')]
    out={}
    for name,x,w,obj,identity,proof,numeric in cases:
        buf=json.dumps([x.hex() if x is not None else None,obj],sort_keys=True).encode()
        ans=check_case(1,x,w,obj)
        if ans!=dict(identity=identity,proof=proof,numeric=numeric):raise ArithmeticError(name)
        ans['transport_sha256']=sha256(buf).hexdigest()
        ans['accept']=identity=='match' and proof=='replayed' and numeric=='pass'
        out[name]=ans
    if [name for name,d in out.items() if d['accept']]!=['clean']:raise ArithmeticError
    dispatch=[('A',0,2),('B',0,1),('B',1,1)]
    children=[('A',0,0),('A',0,1),('B',0,0),('B',1,0)]
    tests=[('ordered',children,[],'complete'),('permuted',children[::-1],[],'complete'),
           ('wrong_retry',children[:3]+[('B',0,0)],[],'reject'),
           ('wrong_parent',children[:3]+[('C',1,0)],[],'reject'),
           ('absent',children[:-1],[],'reject'),('missing_terminal',children,None,'hold'),
           ('open_child',children,[('A',0,0)],'hold')]
    ledger={}
    for name,x,y,expected in tests:
        ledger[name]=roster(dispatch,x,y)
        if ledger[name]!=expected:raise ArithmeticError(name)
    return dict(synthetic=True,proof_cases=out,ledger=ledger)
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
