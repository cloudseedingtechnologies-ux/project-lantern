"""Exact preprocessing shortcut for the V2.4 global matcher on unit-mass integer rows.

All candidates here depend on values at preprocessing time. Nothing reads labels.
None means fall back to an exhaustive matching strategy or an ordinary proof.
"""
from collections import Counter, defaultdict


def canonical(rows, *, map_duplicates=False):
    """Validate this support domain and return canonical positions plus values."""
    n=len(rows)
    if not n or n%2 or n>512:
        raise ValueError('expected an even number of rows in [2,512]')
    if not map_duplicates and len({(tuple(a),tuple(b)) for a,b,_ in rows})!=n:
        raise ValueError('repeated key needs row-index handling or ordinary proof')
    if any(len(v)!=64 or any(type(t) is not int or abs(t)>16 for t in v)
           for _,_,v in rows):
        raise ValueError('input outside signed bounded 64-D domain')
    order=sorted(range(n),key=lambda i:(tuple(rows[i][2]),tuple(rows[i][0]),tuple(rows[i][1])))
    return order,[tuple(rows[i][2]) for i in order]


def finish(values,edges,examined):
    """Independent certificate that the full matcher would choose this result."""
    n=len(values)
    used=set()
    pairs=[]
    cost=0
    for d,i,j in sorted(edges):
        if i in used or j in used: continue
        pairs.append((i,j))
        used.update((i,j))
        cost+=d
    floor=n//2-sum(v//2 for v in Counter(values).values())
    stats=dict(candidates=examined,edges=len(edges),matched=len(pairs),
               antipodal_cost=cost,similarity_floor=floor)
    if len(used)!=n:
        return None,dict(stats,reason='incomplete')
    if cost>floor:
        return None,dict(stats,reason='unproved_trace_choice')
    return tuple(pairs),dict(stats,reason='accepted')


def indexed(values,cap=None):
    """For canonical V, return greedy indices only on a proved complete match."""
    n=len(values)
    if cap is None: cap=8*n
    half=(defaultdict(list),defaultdict(list))
    edges=[]
    examined=0
    for j,v in enumerate(values):
        neg=tuple(-t for t in v)
        for i in set(half[0].get(neg[:32],())).union(half[1].get(neg[32:],())):
            examined+=1
            if examined>cap:
                return None,dict(reason='index_budget',candidates=examined)
            d=0
            for a,b in zip(values[i],v):
                x=a+b
                d+=x*x
                if d>1:break
            if d<=1: edges.append((d,i,j))
        half[0][v[:32]].append(j)
        half[1][v[32:]].append(j)
    return finish(values,edges,examined)


def try_pair(rows,cap=None):
    """Return a full list of original row indices or None. The second item explains why."""
    order,values=canonical(rows)
    pairs,info=indexed(values,cap)
    if pairs is None:return None,info
    return tuple((order[i],order[j]) for i,j in pairs),info


def map_histogram(rows,cap=None):
    """Unit-mass histogram reduction, in canonical insertion order.

    The returned pairs index the histogram keys, once per physical pair. Do
    not multiply these terms again by histogram multiplicities. Covariances
    are still computed over all physical rows, prior to compression.
    """
    order,values=canonical(rows,map_duplicates=True)
    hist={}
    physical_to_key=[]
    for i in order:
        a,b,_=rows[i]
        j=hist.setdefault((tuple(a),tuple(b)),len(hist))
        physical_to_key.append(j)
    pairs,info=indexed(values,cap)
    projected=(tuple((physical_to_key[i],physical_to_key[j]) for i,j in pairs)
               if pairs is not None else None)
    return tuple(hist),projected,info
