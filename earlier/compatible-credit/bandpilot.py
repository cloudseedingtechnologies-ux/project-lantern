import json,runpy,time
m=runpy.run_path('bands.py');p={x['id']:x for x in map(json.loads,open('original.jsonl'))}
for kind in 'base global two four eight adaptive exact filtered gauge discrete rank1 rank2 rank4'.split():
    t=time.process_time()
    out=[]
    for r in map(json.loads,open('six.jsonl')):
        score,stats=m['evaluate'](p[r['id']],r['D'],256,kind)
        out.append(str(score))
        if score<r['exact']:raise AssertionError((kind,r,score,stats))
    print(kind,out,round(time.process_time()-t,3),flush=True)
