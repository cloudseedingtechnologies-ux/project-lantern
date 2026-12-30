"""Structured synthetic families. Analytic truth plus independent constructions."""
from math import isqrt
import time,resource,json
def ceilroot(x):return isqrt(x)+int(isqrt(x)**2!=x)
def ring_table(n):
    # Reference only. Fix first sign plus. For each count of plus signs and
    # end sign, keep maximum number of changes. Symmetry covers first minus.
    layer={(1,1):0};peak=1;steps=0
    for i in range(1,n):
        out={}
        for (k,prev),score in layer.items():
            for sign in (0,1):
                key=(k+sign,sign);out[key]=max(out.get(key,-1),score+(prev!=sign));steps+=1
        peak=max(peak,len(layer)+len(out));layer=out
    table={}
    for (k,end),z in layer.items():
        for t in (k,n-k):table[t]=max(table.get(t,-1),z+(end!=1))
    for i in range(n+1):
        if table[i]!=2*min(i,n-i):raise AssertionError(i)
    return dict(reference_peak=peak,reference_steps=steps)

def families():
    rows=[]
    for n in [32,64,128,256,512]:
        begin=time.process_time_ns();ref=ring_table(n)
        ref['reference_cpu_ns']=time.process_time_ns()-begin
        for kind in ['cycle','weak_chord','sparse_rank1','rank1','rank2','rank4','clusters','weak_walsh','mixed64']:
            begin=time.process_time_ns()
            # Every credit coefficient equals one. q=2k-n.
            if kind in ('cycle','weak_chord','sparse_rank1'):
                dim=max(64,n+(kind!='cycle'));steps=n+1
                def maximum(k):
                    # Each transition gives 64. The chord endpoints contribute
                    # 4 when equal, attainable by taking even positions for the
                    # minority. Both chord endpoints are even or both odd.
                    extra={'cycle':0,'weak_chord':4,'sparse_rank1':(2*k-n)**2}[kind]
                    return 128*min(k,n-k)+extra
                # Independently check attainability and upper against DP.
                threshold=0
                for k in range(n+1):
                    q=2*k-n
                    threshold=max(threshold,ceilroot(maximum(k))-q)
                    minority=min(k,n-k)
                    def sign(i):return (1 if k<=n//2 else -1)*(1 if i%2==1 and i//2<minority else -1)
                    actual=sum((4*(sign(i)-sign((i-1)%n)))**2 for i in range(n))
                    if kind=='weak_chord':actual+=(sign(0)+sign(n//2))**2
                    if kind=='sparse_rank1':actual+=q*q
                    if actual!=maximum(k):raise AssertionError((kind,n,k))
                def gap(D):return max(maximum(k)-(D+2*k-n)**2 for k in range(n+1))
                used=ref
            else:
                # Equality cases for nonnegative Gram matrices. Verify the
                # exact upper by constructing the attaining all-minus vector.
                if kind.startswith('rank'):
                    r=int(kind[-1]);dim=64
                    def u(i,j):return (1+i%3) if j==i%r else 0
                    target=sum(sum(1+i%3 for i in range(k,n,r))**2 for k in range(r))
                elif kind=='clusters':
                    dim=max(64,n//4)
                    def u(i,j):return int(j==i//4)
                    target=n*4
                elif kind=='weak_walsh':
                    dim=64
                    def u(i,j):return 8*(1-2*((i%32&j).bit_count()%2)) if j<32 else int(j==32)
                    target=2048*32*(n//32)**2+n*n
                else:
                    dim=64
                    def u(i,j):return 1-2*((i%64&j).bit_count()%2)
                    r=min(n,64);target=64*r*(n//r)**2
                actual=sum(sum(u(i,j) for i in range(n))**2 for j in range(dim))
                if target!=actual:raise AssertionError(kind)
                threshold=n+ceilroot(target)
                def gap(D):return target-(D-n)**2
                steps=1;used={}
            prev=gap(threshold-1);curr=gap(threshold)
            if prev<=0 or curr>0:raise AssertionError((kind,n))
            rows.append(dict(n=n,family=kind,dimension=dim,threshold=threshold,gap=curr,previous_gap=prev,
                analytic_states=1,analytic_counts=steps,gram=0,check_cpu_ns=time.process_time_ns()-begin,
                rss_kib=resource.getrusage(0).ru_maxrss,**used))
    return rows
def compact(rows):
    return [{k:v for k,v in r.items() if not k.endswith(('ns','kib'))} for r in rows]
if __name__=='__main__':
    rows=families()
    for k,v in [('structured.json',compact(rows)),('structured-time.json',rows)]:
        with open(k,'x') as f:json.dump(v,f,indent=2,sort_keys=True)

