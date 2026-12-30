"""Offline raw-only review of two optional adversarial pairs, supplied in order."""
from pathlib import Path
from collections import Counter
import json,sys,lzma
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from proof_cases import KINDS,check_box,check_real,slim,end_of,serialize,rom,ref,QUERIES,sha,hold

PINS=(
 ('adApex','58b25c5c5b4244e6ae926b2c61e5451e77129390627ac060336a953f669b0563'),
 ('adHigher','03403e54da911fe0949aeb01b9363a635c6ad2e0a141ee5b92cf8c4e0c748ad9'))


def closest(x):
    a,b=0,0x7f7f
    while a+1<b:
        j=(a+b)//2
        if check_real.bf(j)<=abs(x):a=j
        else:b=j
    z=min((a,b),key=lambda u:(abs(check_real.bf(u)-abs(x)),u%2))
    return z+(32768 if x<0 and z else 0)


def oracle(truth):
    nearest=tuple(closest(check_real.Fraction(lo+hi,2)) for lo,hi in truth)
    check_real.nearest(truth,nearest)
    l,h=check_real.margin(truth,nearest)
    hold(l>=0 or h<0,'inconclusive physical margin')
    return nearest,'YES' if l>=0 else 'IMPOSSIBLE',[l*(1<<480)//1,-(-h*(1<<480)//1)]


def choose(offset,sequence):
    for i in range(offset,len(sequence)):
        w,v=sequence[i]
        if v!='HOLD':break
    return i,w,v


def row(data,counts):
    _,prior=slim(data)
    base=ref._s.layout(data,prior,rom('Extra338'))
    boxes={}
    packets={}
    for k in KINDS:
        packet=serialize(data,prior,k)
        hold(ref.original(packet,k)==prior,'inverse')
        boxes[k]=ref.layout(data,packet,rom(k),k)
        packets[k]=sha(packet)
    out=[]
    for q in QUERIES:
        truth=check_real.target(data,q)
        start=ref._s.guard(base[q])
        prev=[check_box(box,truth) for box in base[q]]
        i,w,v=choose(start,prev)
        nearest,label,margin=oracle(truth)
        hold(v in ('HOLD',label),'parent physical truth')
        counts['Trim32S'].update(calls=1,attempts=i-start+1,boxes=len(prev))
        counts['Trim32S'][v]+=1
        rec=dict(q=q,start=start,previous=[[b[1],x,t]for b,(x,t)in zip(base[q],prev,strict=True)],
                 chosen=[i,w,v],physical=[nearest,label],margin_480=margin if v=='HOLD' or abs(q)==1 else None)
        for k in KINDS:
            z=boxes[k][q]
            c=counts[k]
            hold(base[q]==z[:len(prev)] and len(prev)<=len(z)<=len(prev)+1,'prefix')
            sequence=[check_box(b,truth) for b in z]
            j,u,a=choose(start,sequence)
            hold(a in ('HOLD',label),'physical truth')
            if v!='HOLD':hold((i,w,v)==(j,u,a),'prior outcome')
            c.update(calls=1,attempts=j-start+1,boxes=len(z),retried=int(j>=len(prev)),
                     loss=int(v!='HOLD' and a!=v),gain=int(v=='HOLD' and a!='HOLD'))
            c[a]+=1
            rec[k]=dict(chosen=[j,u,a],extra=[z[-1][1],*sequence[-1]] if len(z)>len(prev) else None)
        out.append(rec)
    return dict(raw=sha(data),previous=sha(prior),end=end_of(prior),packets=packets,rows=out)


def main(paths):
    hold(len(paths)==2,'supply Apex and Higher streams.xz in order')
    files={}
    counts={k:Counter()for k in ('Trim32S',*KINDS)}
    for path,(name,pin) in zip(paths,PINS,strict=True):
        blob=Path(path).read_bytes()
        hold(sha(blob)==pin,'compressed pin '+name)
        data=lzma.decompress(blob)
        hold(len(data)==40960,'raw length')
        pair=[row(data[offset:offset+20480],counts) for offset in (0,20480)]
        files[name]=dict(compressed=pin,unpacked=sha(data),pair=pair)
    hold(len({r['raw']for f in files.values()for r in f['pair']})==4,'duplicates')
    return dict(counts=counts,streams=files,verified=True)


if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),sort_keys=True,separators=(',',':')))
