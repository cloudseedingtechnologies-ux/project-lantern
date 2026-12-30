"""External-to-the-solver checker in original coordinates, no Gram, sign compression or dynamic program."""
import json,math,sys,time,resource,hashlib
from pathlib import Path

def read(path):
    with open(path) as f:
        for line in f:yield json.loads(line)
def dump(x):return json.dumps(x,separators=(',',':'),sort_keys=True)+'\n'
def oracle(data):
    n=data['n'];v=data['v'];U=data['U'];c=data['c']
    # Split direct vector sums. The smaller side is capped at 16 raw vectors.
    m=min(4,n//2); cut=n-m
    def enumerate_part(j,end,x,s,mask):
        if j==end:
            yield x,s,mask
        else:
            a=U[j]
            yield from enumerate_part(j+1,end,[y-z for y,z in zip(x,a)],s-c[j],mask)
            yield from enumerate_part(j+1,end,[y+z for y,z in zip(x,a)],s+c[j],mask+(1<<j))
    last=[(tuple((i,z) for i,z in enumerate(x) if z),sum(z*z for z in x),s,k)
        for x,s,k in enumerate_part(cut,n,[0]*len(v),0,0)]
    winners={};visits=0
    for x,S,k in enumerate_part(0,cut,v,0,0):
        sq=sum(a*a for a in x)
        for nz,y,s,l in last:
            value=sq+y+2*sum(x[i]*a for i,a in nz)
            key=s+S
            if key not in winners or value>winners[key][0]:winners[key]=value,k|l
            visits+=1
    if visits!=1<<n:raise ValueError(visits)
    T=max(math.isqrt(z)+int(math.isqrt(z)**2!=z)-s for s,(z,k) in winners.items())
    labels=[]
    for D in (T-1,T,T+max(1,T//8)):
        if D<sum(map(abs,c)):raise AssertionError('sign guard')
        score,mask=max((z-(D+s)**2,k) for s,(z,k) in winners.items())
        signs=[2*(mask>>i&1)-1 for i in range(n)]
        actual=sum((a+sum(z*r for z,r in zip(col,signs)))**2 for a,col in zip(v,zip(*U)))-(D+sum(z*r for z,r in zip(c,signs)))**2
        if score!=actual:raise ValueError(mask)
        labels.append((D,score,mask))
    return labels,len(winners)
def run(dataset):
    if dataset=='blind' and not Path('selection.sha256').exists():raise ValueError('seal policy first')
    if dataset=='blind':
        for line in Path('selection.sha256').read_text().splitlines():
            h,p=line.split('  ',1)
            if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h:raise ValueError(p)
    prev=list(read('original-labels.jsonl')) if dataset=='original' else None
    out=[];times=[];total=0
    for p in read(dataset+'.jsonl'):
        begin=time.process_time_ns()
        answers,classes=oracle(p)
        dt=time.process_time_ns()-begin;total+=dt
        times.append(dict(id=p['id'],cpu_ns=dt,vertices=1<<p['n'],classes=classes,rss_kib=resource.getrusage(0).ru_maxrss))
        for D,val,mask in answers:
            if prev is not None:
                row=prev[len(out)]
                if (row['id'],row['D'],row['exact'])!=(p['id'],D,val):raise ValueError((p['id'],row))
            out.append(dict(id=p['id'],row=len(out)+1,D=D,exact=val,mask=mask))
    print(dataset,len(out),sum(r['exact']<=0 for r in out),'safe',total/1e9,'cpu_s',sum(t['vertices'] for t in times),'vertices')
    return ''.join(map(dump,out)),''.join(map(dump,times))
if __name__=='__main__':
    d=sys.argv[1]
    for key,data in zip(['truth','oracle-time'],run(d)):
        with open(d+'-'+key+'.jsonl','x') as f:f.write(data)
