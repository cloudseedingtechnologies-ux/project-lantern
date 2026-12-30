import numpy as np,csv,collections
data=collections.defaultdict(lambda:collections.defaultdict(dict))
for r in csv.DictReader(open('transport.csv')):
 key=(r['kind'],int(r['n']),int(r['g']),int(r['crc']))
 data[key][r['round'],r['idx']][r['mode']]=[float(r[m]) for m in ['io_us','total_us','compute_us','validation_us']]
with open('transport_summary.csv','w') as f:
 w=csv.writer(f)
 w.writerow('io n g crc pairs wins raw_us packed_us p95raw p95packed ratio io_ratio cpu_ratio'.split())
 for k in sorted(data):
  a=np.array([[p['0'],p['1']] for p in data[k].values()])
  if len(a)!=144:raise ValueError()
  m=np.median(a,axis=0);p=np.percentile(a,95,axis=0);r=np.median(a[:,0,:]/a[:,1,:],axis=0)
  row=[*k,len(a),int(sum(a[:,0,1]>a[:,1,1])),*np.round([*m[:,1],*p[:,1],r[1],r[0],r[2]],3)]
  w.writerow(row);print(*row)
