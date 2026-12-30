"""Select a single receiver at preparation. Replay or repropose the whole portfolio."""
import sys,os,gzip,collections,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lantern import *
from stress_inputs import third
def index(k):
    base=ROOT/k
    states={}
    for s in map(json.loads,(base/'states.jsonl').read_bytes().splitlines()):
        key=tuple(s['key']);need(key not in states,'duplicate stream')
        states[key]=s
    rows=collections.defaultdict(list)
    for r in map(json.loads,(base/'decisions.jsonl').read_bytes().splitlines()):
        rows[tuple(r['key'][:3])].append(r)
    w={}
    for tr in map(json.loads,gzip.decompress((base/'witness.jsonl.gz').read_bytes()).splitlines()):
        need(tr[0] not in w,'duplicate trace')
        w[tr[0]]=tr
    need(set(rows)==set(states),'state coverage')
    return states,rows,w
def portfolio():
    yield 'first',corpus('all',ROOT/'receipts/extension.json'),('confirm/seen',)
    yield 'challenge',scenarios(),('confirm/new','weighted/repair4')
    yield 'unequal',third(),('weighted/test4',)
def run(src,out,fresh=False):
    poly=coeffs(src)
    out.mkdir(mode=0o700)
    summaries=[];decisions=[];traces=[];tally={};timers=[]
    for tag,series,books in portfolio():
        inputs={k:index(k) for k in books}
        hist=Counter()
        for key,rs,qs in series:
            # Independent of labels, identifiers, and candidate verdicts.
            origin=time.process_time_ns()
            st,meta=seal(rs,poly)
            prep=time.process_time_ns()-origin
            if fresh:
                start=time.process_time_ns()
                actual,trace=ask(st,meta,qs)
                query_time=time.process_time_ns()-start
            who=[z for z,(heads,_,_) in inputs.items() if key in heads and heads[key]['seal']==meta['seal']]
            need(len(who)==1,'no unique source for '+str((tag,key,meta['arm'])))
            name=who[0];states,rows,w=inputs[name]
            need(states[key]==dict(key=list(key),**meta),'state alignment')
            expected=rows[key];need(len(expected)==72,'density')
            evidence=[w[r['id']] for r in expected if r['id'] in w]
            if not fresh:
                start=time.process_time_ns()
                actual,trace=ask(st,meta,qs,evidence)
                query_time=time.process_time_ns()-start
            need(jlines(actual)==jlines(expected) and jlines(trace)==jlines(evidence),'selected replay drift '+str((tag,key)))
            hist[meta['arm']]+=1
            timers.append(dict(panel=tag,key=key,prep=prep,queries=query_time))
            summaries.append(dict(panel=tag,source=name,key=key,**meta))
            for row in actual:
                decisions.append(dict(panel=tag,source=name,arm=meta['arm'],**row))
            traces.extend(trace)
        tally[tag]=dict(hist)
        print(tag,len(decisions),dict(hist),flush=True)
    need(len(decisions)==12096==len({tuple(t['key']) for t in decisions}),'portfolio count')
    s=jlines(summaries);d=jlines(decisions);w=jlines(traces)
    save(out/'decisions.jsonl.gz',gzip.compress(d,mtime=0))
    save(out/'states.jsonl',s)
    save(out/'traces.jsonl.gz',gzip.compress(w,mtime=0))
    dump(out/'timing.json',timers)
    dump(out/'lock.json',dict(states=sha(s),decisions=sha(d),evidence=sha(w),
        n=len(decisions),physical_presentations=len(summaries),by_stream=tally))
if __name__=='__main__':
    import argparse
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--propose',action='store_true')
    args=p.parse_args()
    run(args.source,args.out,args.propose)
