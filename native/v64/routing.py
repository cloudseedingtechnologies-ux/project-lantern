"""Retrospective format choice. Cases 6..17 derive from 379, cases 0..5 from 384."""
import collections as c,numpy as np,csv
r=c.defaultdict(lambda:c.defaultdict(list))
for x in csv.DictReader(open('transport.csv')):
 r[(x['kind'],int(x['n']),int(x['g']),int(x['crc']))][int(x['idx']),int(x['mode'])].append(float(x['total_us']))
with open('routing.csv','w') as f:
 o=csv.writer(f);o.writerow('kind n g crc calibration_ratio pick384 paired_median_holdout test_sum_median_speedup groups_won'.split())
 stats=[]
 for key,b in sorted(r.items()):
  pack={i:np.array([b[i,0],b[i,1]]) for i in set(i for i,m in b)}
  ids=sorted(pack)
  cal=np.array([pack[i] for i in ids if i>=12]);test=np.array([pack[i] for i in ids if i<12])
  if cal.shape!=(6,2,16) or test.shape!=(3,2,16):raise ValueError()
  score=np.median(cal[:,0]/cal[:,1],axis=1)
  ratio=np.median(score)
  take=int(ratio>1.05 and (score>1).sum()>=4)
  med=np.median(test,axis=2)
  actual=np.median(test[:,0]/test[:,1])
  o.writerow([*key,round(ratio,4),take,round(actual,4),round(med[:,0].sum()/med[:,take].sum(),4),sum(med[:,0]>med[:,1])])
  stats.append((take,med[:,0].sum(),med[:,take].sum(),med[:,1].sum()))
 print('retrospective picked packed / total cells',sum(t[0] for t in stats),len(stats))
 print('equal-cell pooled sum of case medians, raw / chosen / always packed',np.sum(stats,axis=0)[1:])
