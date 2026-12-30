"""Finite correction certificate, dense and sparse power checks and optional scored replay."""
import argparse
import hashlib
import json
from types import FunctionType
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import assess
from common import design,initialize,walk,high,charged,gate,branch,need
from finite import full,known,Direct

def sha(b):
    return hashlib.sha256(b).hexdigest()


def qualify():
    layout=(HERE/'slots.bin').read_bytes()
    need(design()==layout,'offline slot design')
    table=initialize(layout)
    need(initialize(layout)==table,'public table')
    groups={}
    dense=[]
    singleton=patterns=0
    powers=0
    bad=0
    bound=0
    for i,inc in enumerate(branch._STEPS):
        key=i+1
        ref=full(inc)
        hits=0
        for t in range(2,257):
            p=(i*256+t-1)*4
            code=int.from_bytes(table.directory[p:p+4],'little',signed=True)
            slot=code&1023
            delta=code>>10
            if not slot:
                need(not delta,'padding')
                continue
            hits+=1
            need(groups.setdefault(slot,key*t)==key*t,'group mismatch')
            v=(slot-1)*84
            raw=table.anchors[v:v+84]
            h=int.from_bytes(raw[:43],'little')
            low=int.from_bytes(raw[43:],'little')
            need((h,low+delta)==ref[t],'exact correction')
            if delta:bad+=1
        need(table.hits[i]==hits,'same visits')
        estimate=6+255*(1+4+1)+(255-hits)*37+hits*5
        bound=max(bound,estimate)
        rows=[(u,(u+1,17-u,0,-8,123))for u in range(257)]
        for neg in (False,True):
            truth=ref[::-1] if neg else ref
            m=gate.Meter(10**6)
            reads=[]
            need(walk(inc,neg,rows,i,table,m,reads)==truth,'dense')
            need(m.credits==estimate and reads.count(84)==hits and reads.count(4)==255,'dense tariff')
            dense.append(m.credits)
            powers+=len(rows)
            need(high(inc,neg,rows,i,table,m,[])==known(truth,rows),'accumulation')
            for pos in rows:
                need(walk(inc,neg,[pos],i,table,Direct(),[])==[truth[pos[0]]],'singleton')
                singleton+=1
            for start,end,step in [(0,257,9),(1,225,4),(2,255,25),(0,129,7),(203,256,11)]:
                chosen=rows[start:end:step]
                m=gate.Meter(10**6)
                need(walk(inc,neg,chosen,i,table,m,[])==truth[start:end:step],'sparse')
                need(m.credits<=estimate,'sparse price')
                patterns+=1
    need(len(groups)==618 and len(set(groups.values()))==618,'complete assignment')
    need(bad>0,'missing negative controls')
    return table,dict(layout_sha256=sha(layout),generated_sha256=sha(table.directory+table.anchors),
                      hits=table.hits,nonzero_corrections=bad,peak_correction=table.max_correction,
                      public_bytes=table.size,startup=table.startup,setup_public_loads=table.setup_public_loads,
                      setup_multiplier=table.multiplier,setup_width=table.width,dense_costs=dense,
                      upper=bound,singletons=singleton,dense=powers,sparse=patterns)


def replay(table,records,ledger):
    # Supply the existing harness with a single held-in-memory, verified public table.
    ns=dict(vars(assess),POLICIES=['Common'],initialize=lambda key:table,charged=charged)
    ns['check']=FunctionType(assess.check.__code__,ns)
    return FunctionType(assess.replay.__code__,ns)(records,ledger)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('records',type=Path,nargs='?')
    p.add_argument('--ledger',type=Path)
    args=p.parse_args()
    table,data=qualify()
    if args.records:
        data['experiment']=replay(table,args.records,args.ledger)
    print(json.dumps(data,indent=2,sort_keys=True))
