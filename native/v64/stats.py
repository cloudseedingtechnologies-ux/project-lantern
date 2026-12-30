import numpy as np,csv
for fn in ['file','cpu']:
 rows=list(csv.DictReader(open(fn+'.csv')))
 for kind in sorted({r.get('io','ram') for r in rows}):
  for g in ['1','3']:
   buckets={}
   for r in rows:
    if r.get('io','ram')!=kind or r['g']!=g:continue
    k=(r.get('pair',r.get('block')),r.get('case',r.get('sample')))
    buckets.setdefault(k,{})[r['mode']]=float(r['us' if fn=='cpu' else 'total_us'])
   modes=['raw','fused','staged','checked'] if fn=='cpu' else ['0','1']
   a=np.array([[r[m] for m in modes] for r in buckets.values()])
   print(kind,g,len(a),'medians',np.round(np.median(a,0),3),'p95',np.percentile(a,95,axis=0).round(3),'paired median raw/fused',round(float(np.median(a[:,0]/a[:,1])),3),'wins',sum(a[:,0]>a[:,1]))
