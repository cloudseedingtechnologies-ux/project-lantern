"""Independent small diagnostic of nested pointwise envelopes.
Materialize 64 prefix records in this diagnostic only. Reuse untouched cells."""
import itertools,runpy,csv,json,io
from pathlib import Path
def run():
    L=runpy.run_path('legacy.py');G=runpy.run_path('graph.py')
    files=L['B']['verify']()
    import tempfile
    with tempfile.TemporaryDirectory(prefix='cc-regression-') as td:
        for name,data in files.items():(Path(td)/name).write_bytes(data)
        old=runpy.run_path(str(Path(td)/'merge.py'))
        v,U,c=old['T']['make']('hub',8,38)
        rev=[old['query'](old['projected'](v,U,c,b)[0],30,c) for b in (15,16)]
        if rev!=[-3,9]:raise AssertionError(rev)
    rows=[];reports=[];cost=0
    labels={r['id']:r for r in map(json.loads,open('original-truth.jsonl')) if r['row']%3==2}
    profiles=[p for p in map(json.loads,open('original.jsonl')) if p['n'] in [8,12]]
    profiles.append(dict(v=v,U=U,c=c,n=8,id='reversal'))
    labels['reversal']=dict(D=30,exact=-19)
    norm=lambda v:sum(x*x for x in v)
    dot=G['dot']
    def delta(x,y):return 2*sum(abs(a-b) for a,b in zip(x,y))
    for p in profiles:
        D=labels[p['id']]['D'];truth=labels[p['id']]['exact'];v=p['v'];U=p['U'];c=p['c']
        k=6;rem=p['n']-k
        states=[]
        for sig in itertools.product((-1,1),repeat=k):
            vec=[a+dot(b,sig) for a,b in zip(v,zip(*U[:k]))]
            states.append((dot(c[:k],sig),norm(vec),tuple(dot(u,vec) for u in U[k:])))
        parts={}
        for ix,(s,_,_) in enumerate(states):parts.setdefault(s,[]).append(ix)
        def suffix():
            for eta in itertools.product((-1,1),repeat=rem):
                yield eta,dot(eta,c[k:]),norm([dot(b,eta) for b in zip(*U[k:])])
        def cell(ids,parent=None):
            nonlocal cost
            s=states[ids[0]][0];cost+=len(ids)
            center=tuple((min(t)+max(t))//2 for t in zip(*(states[i][2] for i in ids)))
            candidates=[center]
            if parent is not None:candidates.append(parent[2])
            valid=[]
            for w in candidates:
                charge=max(states[i][1]+delta(w,states[i][2]) for i in ids)
                if parent and charge+delta(w,parent[2])>parent[1]:continue
                bound=max(charge+2*dot(w,e)+sq-(D+s+r)**2 for e,r,sq in suffix())
                valid.append((bound,charge,w,ids,charge-max(states[i][1] for i in ids)))
            return min(valid)
        leaves=[cell(ids) for ids in parts.values()]
        init=max(z[0] for z in leaves);old_bound=init
        split=0;reeval=0;checks=0
        while True:
            bound=max(z[0] for z in leaves)
            if not truth<=bound<=old_bound:raise AssertionError(p['id'])
            rows.append([p['id'],len(leaves),bound,truth,split,reeval])
            old_bound=bound
            expandable=[z for z in leaves if len(z[3])>1]
            if not expandable:break
            current=max(expandable,key=lambda z:(z[0],z[4]))
            ids=sorted(current[3],key=lambda i:states[i][2])
            leaves.remove(current)
            for part in [ids[:len(ids)//2],ids[len(ids)//2:]]:
                child=cell(part,current)
                for e,_,_ in suffix():
                    checks+=1
                    if child[1]+2*dot(e,child[2])>current[1]+2*dot(e,current[2]):raise ValueError(child)
                leaves.append(child);reeval+=1
            split+=1
        if old_bound!=truth:raise AssertionError((p['id'],old_bound,truth))
        reports.append(dict(id=p['id'],initial=init,final=old_bound,splits=split,pointwise=checks))
    # Unconstrained recentering: symmetric cross to positive-quadrant pair.
    # eta=(1,1), parent p=4,w=0, child p=4,w=(1,1).
    extra=dict(original_reversal=rev,incumbent=[rev[0],min(rev)],cross_example=[4,8],
        prefix_rows_scanned=cost,pointwise=sum(r['pointwise'] for r in reports),profiles=reports)
    fp=io.StringIO();w=csv.writer(fp,lineterminator='\n')
    w.writerow(['id','leaves','upper','truth','splits','new_child_bounds']);w.writerows(rows)
    return {'nested.csv':fp.getvalue(),'monotone.json':json.dumps(extra,sort_keys=True,indent=2)+'\n'}
if __name__=='__main__':
    for k,x in run().items():
        with open(k,'x') as f:f.write(x)
