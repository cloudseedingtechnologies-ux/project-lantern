"""Compare the unshortened and shortened experiments without mixing versions."""
import sys,os,gzip,json,csv,statistics
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def records(path):
    d={}
    for v in map(json.loads,gzip.open(ROOT/path)):
        k=tuple(v['key'])
        need(k not in d,'duplicate')
        if k[0]!='permuted':d[k]=v
    return d
def analyze(label):
    early=label=='prior'
    short=records('cap/'+label+'/decisions.jsonl.gz')
    basis=records(('integration/run' if early else 'cap/wider')+'/decisions.jsonl.gz')
    left=records('cap/'+label+'_scores/scores.jsonl.gz')
    right=records('integration/score/rows.jsonl.gz' if early else 'cap/wider_scores/scores.jsonl.gz')
    need(short.keys()==basis.keys()==left.keys()==right.keys(),'bad pairing')
    diff=[];count=Counter()
    for k,row in short.items():
        old=basis[k]
        need(all(row[j]==old[j] for j in ('seal','id','old_hex')),'bad join')
        need(left[k]['truth']==right[k]['truth'],'inconsistent reference')
        if row['hex']==old['hex']:
            d='same'
        elif row['hex'] is None:d='withheld'
        elif old['hex'] is None:d='gain'
        elif left[k]['upper_ppq']<right[k]['lower_ppq']:d='smaller'
        elif left[k]['lower_ppq']>right[k]['upper_ppq']:d='larger'
        else:d='overlap'
        count[d]+=1
        if d!='same' or row['terms']!=old['terms']:
            diff.append(dict(key=k,at_cap=row['terms'],wider=old['terms'],change=d,
                   cap_upper=left[k]['upper_ppq'],wider_upper=right[k]['upper_ppq']))
    audit=json.loads((ROOT/'capcheck'/(label+'.json')).read_bytes())['counts']
    need(audit['peak']<=128 and audit['terms']==sum((2 if k[0]=='original' else 1)*v['terms'] for k,v in short.items()),'proof join')
    return dict(key_count=len(short),outcomes=dict(count),
      shortened_last=sum(r['terms'] for r in short.values()),
      shortened_attempted=sum(r['attempted'] for r in left.values()),
      shortened_delivered=sum(r['terms'] for r in short.values() if r['hex'] is not None),
      wider_final=sum(r['terms'] for r in basis.values()),
      wider_attempted=sum(r['attempted'] for r in basis.values()),
      peak_union=audit['max_different_columns_in_retry'],details=diff)
if __name__=='__main__':
    print(json.dumps({label:analyze(label) for label in ('prior','further')},indent=2,sort_keys=True))
