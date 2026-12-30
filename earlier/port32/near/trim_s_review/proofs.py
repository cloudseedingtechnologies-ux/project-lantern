"""Check nested intervals and both schedules against independent physical sums."""
from pathlib import Path
from collections import Counter
import sys,json,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slim_ref
from examples import ROM,slim,paired,check_real,low_marks,raw
from check_real import hold,sha,target,margin,nearest


def cases():
    yield from check_real.streams()
    rows=list(struct.iter_unpack('<5h',low_marks.data(copies=1)))
    for mask in (2,4,8,6,10,12):
        yield 'masked_'+str(mask),raw([(k,*(0 if mask>>i&1 else x for i,x in enumerate(v)))for k,*v in rows])


def select(votes):
    for i,(w,a) in enumerate(votes,1):
        if a!='HOLD':break
    return w,a,i


def check(data):
    prior,packet=slim(data)
    base=slim_ref._trim.layout(data,prior,ROM)
    boxes=slim_ref.layout(data,packet,ROM)
    hold(boxes==slim_ref.layout(data,packet,paired()),'ROM equivalence')
    hold(slim_ref.original(packet)==prior,'inverse')
    stats=Counter()
    for q,seq in boxes.items():
        stats['calls']+=1
        hold(seq[:len(base[q])]==base[q],'prefix')
        truth=target(data,q)
        for j,box in enumerate(seq):
            x,f,r,mask=box
            stats['boxes']+=1
            for i,(l,h) in enumerate(truth):
                if mask>>i&1:
                    hold(l<=0<=h and not x[i],'zero')
                    truth[i]=(0,0)
                else:
                    hold(x[i]-r<=l*(1<<f)<=h*(1<<f)<=x[i]+r,'true interval')
                stats['coordinates']+=1
                if j:
                    y,g,t,m=seq[j-1]
                    hold(f>g and m==mask and (y[i]-t)<<(f-g)<=x[i]-r<=x[i]+r<=(y[i]+t)<<(f-g),
                         'subset')
        votes=[slim_ref.vote(*box) for box in seq]
        full=select(votes)
        start=slim_ref.guard(seq)
        guarded=select(votes[start:])
        if start:
            stats['skippable']+=1
            hold(all(v[0]==votes[-1][0] for v in votes),'fixed nearest')
        elif len(votes)>1:
            stats['half']+=1
        stats['sequential_gates']+=full[-1]
        stats['guarded_gates']+=guarded[-1]
        hold(full[1]==guarded[1] and (full[1]!='YES' or full[0]==guarded[0]),'preservation')
        stats[full[1]]+=1
        w,a,_=guarded
        l,h=margin(truth,w)
        if a=='YES':hold(l>=0,'YES')
        if a=='IMPOSSIBLE':
            nearest(truth,w)
            hold(h<0,'NO')
    return dict(raw=sha(data),trim=sha(prior),s=sha(packet),d0=prior[2]>>4,d=packet[2]>>4,
                sparse=bool(packet[0]&128),counts=stats)


def main():
    rows={};total=Counter()
    for name,data in cases():
        rows[name]=check(data)
        total.update(rows[name]['counts'])
    hold(len(rows)==len(set(t['raw'] for t in rows.values())),'uniqueness')
    return dict(verified=True,sparse_streams=sum(x['sparse'] for x in rows.values()),counts=total,records=rows)


if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
