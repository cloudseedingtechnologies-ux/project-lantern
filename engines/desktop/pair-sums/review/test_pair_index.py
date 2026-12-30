"""Standalone numerical controls for pair_index, with optional NumPy benchmarks."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import json, math, itertools, random, time, sys, hashlib, statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pair_index import canonical,indexed,try_pair,finish,map_histogram


def need(cond,msg):
    if not cond:raise ValueError(msg)


def stream(seed):
    """Independent reconstruction of the signed paired stream from seed."""
    rng=random.Random(seed)
    rows=[]
    for i in range(512):
        a=tuple(rng.randrange(-8,9) for _ in range(3))
        b=[0]*61
        if i<61:
            b[i]=rng.choice([-4,4])
        elif i<64:
            a=tuple(8 if k==i-61 else 0 for k in range(3))
        else:
            for _ in range(rng.randrange(1,5)):
                # Augmented subscript assignment evaluates the index first.
                idx=rng.randrange(61)
                b[idx]+=rng.choice([-1,1])
        v=tuple(rng.randrange(-16,17) for _ in range(64))
        if i%2:
            v=[-x for x in rows[-1][2]]
            if i>=64:
                a=tuple(max(-8,min(8,t+rng.choice((-1,0,0,1)))) for t in rows[-1][0])
                v[i%64]=min(16,v[i%64]+1)
        rows.append((a,tuple(b),tuple(v)))
    if seed==23399:
        alt=random.Random(2339902)
        rows=[(a,b,tuple(alt.choice((-16,-12,-8,-4,4,8,12,16)) for _ in v))
              for a,b,v in rows]
    return rows


def literal(vals):
    """All pairs, two signed distances, exact Python integers."""
    def one(sign):
        work=sorted((sum((x+sign*y)**2 for x,y in zip(vals[i],vals[j])),i,j)
                    for i,j in itertools.combinations(range(len(vals)),2))
        available=set(range(len(vals)))
        chosen=[]
        score=0
        for d,i,j in work:
            if i in available and j in available:
                available.difference_update((i,j));chosen.append((i,j));score+=d
        return score,tuple(chosen)
    anti=one(1);sim=one(-1)
    return anti[1] if anti[0]<=sim[0] else sim[1]


def numpy_full(vals,shared=False):
    """Complete reference as two integer Grams or one exact-in-domain double Gram."""
    import numpy as np
    n=len(vals)
    V=np.asarray(vals,dtype=float if shared else np.int64)
    ii,jj=np.triu_indices(n,1)
    def build():
        mag=np.sum(V*V,axis=1)
        return mag[:,None]+mag[None,:],2*(V@V.T)
    data=build() if shared else None
    def match(sign):
        D,G=data if shared else build()
        d=(D+sign*G)[ii,jj]
        live=[True]*n
        picks=[]
        total=0
        for k in np.argsort(d,kind='mergesort'):
            a=int(ii[k]);b=int(jj[k])
            if live[a] and live[b]:
                total+=int(d[k]);picks.append((a,b))
                live[a]=live[b]=False
                if len(picks)==n//2:break
        return total,tuple(picks)
    left=match(1);right=match(-1)
    return left[1] if left[0]<=right[0] else right[1]


def numpy_radius(vals):
    """Optimized competitor with a dense double Gram and the same radius shortcut."""
    import numpy as np
    V=np.asarray(vals,dtype=float)
    mag=np.sum(V*V,axis=1)
    d=mag[:,None]+mag[None,:]+2*(V@V.T)
    ii,jj=np.nonzero(np.triu(d<=1,k=1))
    edges=[(int(d[i,j]),int(i),int(j)) for i,j in zip(ii,jj)]
    return finish(vals,edges,len(d)*(len(d)-1)//2)[0]


def shuffled(rows,seed):
    seq=list(rows)
    random.Random(seed).shuffle(seq)
    return seq


def controls():
    tested=accepts=0
    for n in (2,4,6):
        for scalars in itertools.combinations_with_replacement(range(-3,4),n):
            vals=[(t,)+(0,)*63 for t in scalars]
            candidate,r=indexed(vals)
            tested+=1
            if candidate is not None:
                need(r['antipodal_cost']<=r['similarity_floor'],'proof')
                need(candidate==literal(vals),'edge tie')
                accepts+=1
    sample=stream(23301)
    for invalid in (sample[:-1],sample[:-1]+sample[:1],[(a,b,v[:63]) for a,b,v in sample]):
        try:try_pair(invalid)
        except ValueError:pass
        else:raise ValueError('invalid shape accepted')
    collide=[(i,)+(0,)*63 for i in range(-16,16)]
    fallback=indexed(collide)[1]['reason']
    need(fallback=='index_budget','candidate ceiling')
    need(indexed([(-2,)+(0,)*63,(-2,)+(0,)*63,(1,)+(0,)*63,(1,)+(0,)*63])[1]['reason']=='unproved_trace_choice','trace choice')
    return dict(tiny_multisets=tested,certified=accepts,invalid_rejected=3,
                collision_control=fallback,duplicate_values_control='unproved_trace_choice')


SEEDS=[*range(23301,23305),*range(24501,24509),24516,23399]
# From expA_order_independent_ablation.json, full and signed control streams.
EXPECTED={23301:(110642907,3891),23302:(115274520,3892),
          23303:(109363616,3891),23304:(112071697,3891),23399:(93298488,49598760)}


def split_limits(vals,pairs):
    # All entries of G,D,T before powering are exact int64 here.
    import numpy as np
    a=np.asarray(vals,dtype=np.int64)
    U=a.sum(axis=0)
    G=len(vals)*(a.T@a)-np.outer(U,U)
    i,j=zip(*pairs)
    w=a[list(i)]-a[list(j)]
    D=len(vals)*(w.T@w)
    def cap(H):
        v=H.astype(object)
        for _ in range(3):v=v@v
        k=int(np.abs(v).sum(axis=1).max())
        for _ in range(3):
            u=math.isqrt(k)
            k=u+int(u*u<k)
        return min(int(H.trace()),k)
    return cap(D),cap(2*G-D)


def duplicate_key_probe(rows):
    keys={}
    for i,(a,b,v) in enumerate(rows):keys.setdefault((a,b),[]).append(i)
    dup=[ids for ids in keys.values() if len(ids)>1]
    need(dup==[[228,235]],'collision fixture changed')
    # Prove the width mismatch before either expression can be used by a fit.
    import numpy as np
    rejected=False
    try:np.empty((1,len(rows)),dtype=float)*np.ones(len(keys),dtype=float)
    except ValueError:rejected=True
    need(rejected,'expected histogram/physical width mismatch')
    return dict(seed=24516,zero_based_collision=dup[0],physical_width=len(rows),hist_width=len(keys),
                naive_broadcast_failed=rejected,additional_seed_scan='first collision searching 24509 through 24516',
                remedy='physical pairs mapped to key indices, one term per physical pair')



def check():
    import numpy
    result=dict(controls=controls(),streams=[],duplicate_probe=duplicate_key_probe(stream(24516)),
        correction='Supersedes an earlier exploratory generator which drew the increment before the index. Corrected seed 24502 has 512 distinct keys.')
    for seed in SEEDS:
        rows=stream(seed)
        order,vals=canonical(rows,map_duplicates=True)
        reference=numpy_full(vals)
        need(reference==numpy_full(vals,True),'shared Gram')
        if seed==23301: need(reference==literal(vals),'literal 512')
        if seed in EXPECTED:
            actual=split_limits(vals,reference)
            need(actual==EXPECTED[seed],'published split limits')
        else:actual=None
        candidate,info=indexed(vals)
        need(numpy_radius(vals)==candidate,'dense-radius')
        if seed==23399:need(candidate is None,'signed negative')
        else:need(candidate==reference,'512 greedy')
        hist,allpairs,diagnostic=map_histogram(rows)
        need(diagnostic==info,'shortcut route')
        if len(hist)<len(rows):
            try: try_pair(rows)
            except ValueError:pass
            else:raise ArithmeticError('naive path did not reject duplicates')
        if allpairs is not None:
            # Deliberately supply unequal residuals across keys. Compare against
            # physical expansion before and after compressing repeated keys.
            keys=[(rows[i][0],rows[i][1]) for i in order]
            residual={entry:37*i-5 for i,entry in enumerate(hist)}
            via_rows=sum((residual[keys[i]]-residual[keys[j]])**2 for i,j in reference)
            via_hist=sum((residual[hist[i]]-residual[hist[j]])**2 for i,j in allpairs)
            need(via_rows==via_hist,'compressed energy mismatch')
        for perm in [seed+100,seed+123,seed+4811,seed+17763]:
            altered=shuffled(rows,perm)
            if len(hist)==len(rows):
                perm_pairs,record=try_pair(altered)
            else:
                perm_order,perm_vals=canonical(altered,map_duplicates=True)
                perm_pos,record=indexed(perm_vals)
                perm_pairs=[(perm_order[i],perm_order[j]) for i,j in perm_pos] if perm_pos else None
            need(map_histogram(altered)==(hist,allpairs,diagnostic),'mapping changed')
            need(info==record,'permutation metadata')
            if candidate is None:
                need(perm_pairs is None,'ordinary path');continue
            need([(altered[i],altered[j]) for i,j in perm_pairs]==
                 [(rows[order[i]],rows[order[j]]) for i,j in reference],'paired identities')
        result['streams'].append(dict(seed=seed,distinct_keys=len(hist),matches_full=(candidate==reference) if candidate else None,
            compared_permutations=4,split_limits_matched_to_archived=actual,
            input_rows_compact_json_sha256=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest(),
            canonical_matching_sha256=hashlib.sha256(json.dumps(reference,separators=(',',':')).encode()).hexdigest(),**info))
    return result


def timings(repeats=7):
    import numpy
    times={}
    labels=('int64_double_build','shared_gram','gram_radius','half_index')
    for seed in [23301,23302,23303,23304,23399]:
        rows=shuffled(stream(seed),seed+100)
        valid=numpy_full(canonical(rows)[1],True)
        samples={k:[] for k in labels}
        fallback_counts={k:0 for k in labels}
        for rep in range(repeats+1):
            shift=rep%len(labels)
            for label in labels[shift:]+labels[:shift]:
                start=time.perf_counter_ns()
                _,vals=canonical(rows)
                if label=='int64_double_build':ans=numpy_full(vals)
                elif label=='shared_gram':ans=numpy_full(vals,True)
                elif label=='gram_radius':ans=numpy_radius(vals)
                else:ans=indexed(vals)[0]
                if ans is None:
                    if rep:fallback_counts[label]+=1
                    ans=numpy_full(vals,True)
                elapsed=time.perf_counter_ns()-start
                need(ans==valid,'benchmark result')
                if rep:samples[label].append(elapsed)
        times[seed]={name:dict(nanoseconds=data,median_ms=round(statistics.median(data)/1e6,4),
                           minimum_ms=round(min(data)/1e6,4),maximum_ms=round(max(data)/1e6,4),
                           fallback_calls=fallback_counts[name]) for name,data in samples.items()}
    return dict(preprocessing_only=True,input='512 bounded integer rows, shuffled by seed+100',timings=times,
                repeats=repeats,discarded_warmups=1,python=sys.version.split()[0],numpy=numpy.__version__,threads=1)

if __name__=='__main__':
    arg=sys.argv[1:]
    if arg not in ([],['--benchmark']):raise SystemExit('usage: test_pair_index.py [--benchmark]')
    print(json.dumps(timings() if arg else check(),indent=2,sort_keys=True))
