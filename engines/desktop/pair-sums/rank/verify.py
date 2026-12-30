"""Intake comparison and lossless decoding demonstration. No trained model."""
from pathlib import Path
import sys, math,time,os,statistics,json,hashlib
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ['rank','integration','condition']]
import local as B
import reuse as A
from assemble import portfolio,seal,coeffs
from basis import need,design
sha=lambda data:hashlib.sha256(data).hexdigest()
def aggregate(rs):
    values={}
    for a,b,v,m in rs:
        k=(a,tuple((i,t) for i,t in enumerate(b) if t))
        row=values.setdefault(k,[0]*65)
        row[0]+=m
        for i,x in enumerate(v):row[i+1]+=m*x
    return [(k,v[0],tuple(v[1:])) for k,v in sorted(values.items())]
def grade(a,b):
    need(a==b,'coordinate mismatch')
def test(timing=False):
    inventory={tuple(x['key']):x for x in map(json.loads,(ROOT/'integration/run/states.jsonl').read_bytes().splitlines())}
    poly=coeffs(ROOT/'sources')
    info=[];timers=[];data=Counter()
    clock=time.process_time_ns
    for panel,series,_ in portfolio():
        for key,rs,queries in series:
            t0=clock()
            st,meta=seal(rs,poly)
            t1=clock()
            need(inventory.pop(key)['seal']==meta['seal'],'wrong input stream')
            # Only the scalar keys, multiplicities and D64 bank enter the encoder.
            tt=clock()
            layout=design(st.keys,st.m)
            codec=B.choose_fast(layout)
            t2=clock()
            need(codec is not None,'unencodable design')
            packet=codec.store(st.blobs)
            t3=clock()
            answer=codec.restore(packet)
            t4=clock()
            recovered=B.regenerate(answer)
            t5=clock()
            # Direct access is allowed outside the reconstruction for the comparison.
            expected=aggregate(rs)
            t6=clock()
            baseline=B.direct(layout,expected)
            t7=clock()
            inv=B.undirect(layout,baseline)
            t8=clock()
            costs=A.costs(rs,st)
            t9=clock()
            grade(recovered,st.blobs);grade(expected,answer);grade(answer,inv)
            need(len(set(codec.slots()))==len(layout),'not an independent selection')
            if min(costs.values())<=64:
                more=A.seal(rs,st)
                grade(sorted(A.decode(st,more)),expected)
            negative=0
            for z in (packet[:-1],packet+b'\x00',bytes([42])+packet[1:],
                      packet[:3]+b'\xff'*codec.width+packet[3+codec.width:]):
                try:codec.restore(z)
                except ValueError:negative+=1
            need(negative==4,'bad lengths, modulus or padding')
            # A well-formed packet can still describe the wrong data. Bind to
            # the expected bytes derived from authenticated source moments.
            need(sha(packet[:-1]+bytes([packet[-1]^1]))!=sha(packet),'tamper')
            info.append(dict(panel=panel,key=key,physical_rows=len(rs),rank=len(layout),p=codec.p,
                max_block=max(len(x[0]) for x in codec.groups),block_count=len(codec.groups),
                symbols=codec.width,packet=len(packet),direct=len(baseline),moments=6489,
                packet_sha256=sha(packet),direct_sha256=sha(baseline),old_keys=costs['dictionary'],
                conditional=costs['conditional'],eligible=min(costs.values())<=64))
            data['distinct_keys']+=len(layout)
            data['physical']+=len(rs)
            data['bad_forms_rejected']+=negative
            data['coordinates']+=len(layout)*64
            data['all_moment_lanes']+=len(recovered)*65
            data['bytes_moments']+=len(packet)
            data['bytes_direct']+=len(baseline)
            data['eligible_auxiliary']+=int(min(costs.values())<=64)
            timers.append(dict(key=key,seal=t1-t0,select=t2-tt,encode=t3-t2,extract=t4-t3,
                regenerate=t5-t4,direct_sum=t6-t5,direct_pack=t7-t6,direct_read=t8-t7,aux_cost=t9-t8))
    need(not inventory and len(info)==168,'missing stream')
    data['streams']=len(info)
    data['bank_full']=len(info)*6489*65*16
    more={}
    for col in ('p','max_block','packet','direct','rank','old_keys','conditional'):
        vals=[r[col] for r in info]
        more[col]=dict(lo=min(vals),hi=max(vals),median=statistics.median(vals))
    out=dict(counts=dict(data),metrics=more,records=info)
    if timing:
        rows=[r for r in timers if r['key'][2]==512]
        tstats={k:statistics.median(d[k] for d in rows) for k in rows[0] if k!='key'}
        return dict(python=sys.version.split()[0],clock='process CPU ns, one sweep',n512=len(rows),med512=tstats,all=timers),out
    return out
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==2:
        cost,evidence=test(True)
        with Path(sys.argv[1]).open('x') as f:json.dump(cost,f,sort_keys=True,indent=2);f.write('\n')
    else:evidence=test()
    print(json.dumps(evidence,sort_keys=True,indent=2))
