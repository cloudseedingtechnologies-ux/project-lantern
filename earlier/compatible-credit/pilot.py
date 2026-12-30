from pathlib import Path
import runpy,json,collections
m=runpy.run_path('graph.py')
profiles={x['id']:x for x in map(json.loads,open('original.jsonl'))}
rows=list(map(json.loads,open('original-labels.jsonl')))
for method in [dict(branch=False,force=False),dict(branch=False),dict(packing=False),{}]:
 for B in ([16,256] if method.get('branch',True) else [256]):
    a=collections.Counter()
    for r in rows:
        upper,stat=m['search'](profiles[r['id']],r['D'],B,**method)
        if upper<r['exact']:raise AssertionError((r,upper,stat))
        a['maxnodes']=max(a['maxnodes'],stat['generated']);a['peak']=max(a['peak'],stat['peak'])
        a['accepted']+=upper<=0;a['nodes']+=stat['generated']
        if method=={} and B==256 and r['prev']>0>=r['exact']:print(r['id'],r['exact'],upper,stat)
    print(method,B,dict(a))
