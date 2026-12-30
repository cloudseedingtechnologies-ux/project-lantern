"""Measure eligibility and incremental preparation, including all ineligible streams."""
from pathlib import Path
import sys,time,os,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import anchors as A
from anchors import E,K,R,need
ROOT=E.ROOT
sys.path.insert(0,str(ROOT/'integration'))
from assemble import portfolio
def run(outfile,timing=None):
    poly=R.coeffs(ROOT/'sources')
    meta={tuple(x['key']):x for x in map(json.loads,(ROOT/'integration/run/states.jsonl').read_bytes().splitlines())}
    records=[];times=[];sums=Counter()
    for name,streams,_ in portfolio():
        for key,rs,qs in streams:
            t0=time.process_time_ns()
            st,s=R.seal(rs,poly)
            t1=time.process_time_ns()
            need(meta.pop(key)['seal']==s['seal'],'base state')
            direct=E.seal(rs,st)
            t2=time.process_time_ns()
            perkey=K.seal(rs,st)
            t3=time.process_time_ns()
            axis=A.seal(rs,st)
            t4=time.process_time_ns()
            packets=[direct,perkey,axis]
            count=len(A.fixed(st))
            for k,p in zip(('endpoint','perkey','axis'),packets):
                sums[k]+=int(p!=b'\x00')
            records.append(dict(key=key,arm=s['arm'],axis_slots=count,packets=[p.hex() for p in packets]))
            times.append(dict(key=key,base=t1-t0,endpoint=t2-t1,perkey=t3-t2,axis=t4-t3))
    need(not meta,'stream set')
    report=dict(streams=len(records),eligible=dict(sums),axis_reads=sum(t['axis_slots'] for t in records),
                max_axis=max(t['axis_slots'] for t in records),raw=records)
    R.dump(outfile,report)
    if timing:R.dump(timing,dict(process_ns=times,python=sys.version.split()[0],setup='one sequential pass, includes extra canonical sorts'))
    print(len(records),sums,report['axis_reads'],report['max_axis'])
if __name__=='__main__':
    os.umask(0o077);run(*map(Path,sys.argv[1:]))
