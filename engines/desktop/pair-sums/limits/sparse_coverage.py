"""Cost of always preparing a small recovery record on the portfolio."""
import sys,os,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coverage import portfolio,R,ROOT,need
from collections import Counter
import sparse as S
def run(out,timing=None):
    states={tuple(x['key']):x for x in map(json.loads,(ROOT/'integration/run/states.jsonl').read_bytes().splitlines())}
    poly=R.coeffs(ROOT/'sources')
    receipts=[];times=[]
    for name,streams,_ in portfolio():
        for key,rs,qs in streams:
            t=time.process_time_ns()
            st,meta=R.seal(rs,poly)
            done=time.process_time_ns()
            need(meta['seal']==states.pop(key)['seal'],'base')
            packet=S.seal(rs,st)
            finish=time.process_time_ns()
            length=len(S.seal(rs,st,True))
            need((packet!=b'\x00')==(length<=64),'cap')
            receipts.append(dict(key=key,packet=packet.hex(),need=length))
            times.append(dict(key=key,seal=done-t,extra=finish-done))
    need(not states,'unused streams')
    summary=dict(streams=len(receipts),eligible=sum(t['packet']!='00' for t in receipts),
       smallest=min(t['need'] for t in receipts),largest=max(t['need'] for t in receipts))
    R.dump(out,dict(summary=summary,records=receipts))
    if timing:R.dump(timing,dict(ns=times,scope='single pass process time, second canonical sort included'))
    print(summary)
if __name__=='__main__':
    os.umask(0o077);run(*map(Path,sys.argv[1:]))
