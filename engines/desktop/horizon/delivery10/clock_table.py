"""Recompute timing summaries from matched layouts. No repeatability claim for time."""
import json,sys,statistics as st,hashlib
from pathlib import Path
from collections import Counter,defaultdict
def need(b,msg):
    if not b:raise ValueError(msg)
def summarize(path,source,reader):
    records=[json.loads(x)for x in path.read_text().splitlines()]
    end=records.pop()
    need(end['source']==source and end['reader']==reader,'pins')
    rounds=end['rounds']
    d=defaultdict(lambda:defaultdict(list))
    sequence=Counter()
    for r in records:
        d[r['method']][r['round']].append(r)
        sequence[r['method'],r['id'],r['position']]+=1
    need(len(d)==4 and set(sequence.values())=={rounds//4},'rotation')
    out={}
    for method,v in d.items():
        need(len(v)==rounds,'incomplete')
        m=defaultdict(list)
        for r,rows in sorted(v.items()):
            need(len(rows)==len({z['id']for z in rows})==24,'design')
            cpu=queries=wall=0
            for x in rows:
                c=x['cpu_ns'];w=x['wall_ns']
                need(len(c)==len(w)==65 and min(c+w)>0,'calls')
                cpu+=sum(c);queries+=sum(c[1:]);wall+=sum(w)
            for k,i in zip(['cpu','query','setup','wall'],[cpu,queries,cpu-queries,wall]):m[k].append(i)
        out[method]=dict(ns=m,medians={k:st.median(i)for k,i in m.items()})
    return dict(meta=end,summary=out,log=hashlib.sha256(path.read_bytes()).hexdigest())
def main(a,b,*logs):
    digest=lambda p:hashlib.sha256((p/'receipt.json').read_bytes()).hexdigest()
    print(json.dumps([summarize(p,digest(a),digest(b))for p in logs],sort_keys=True,indent=2))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
