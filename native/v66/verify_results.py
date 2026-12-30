"""Recompute V66 totals. Run in replay directory after tests or unpacked kit root."""
import csv,hashlib,json
from pathlib import Path
def need(b):
 if not b:raise ValueError("inconsistent evidence")
def rows(f):return list(csv.DictReader(open(f)))
def total(data,key='blocks'):return sum(int(r[key]) for r in data)
def unique(data,keys):
 d={tuple(r[k] for k in keys):r for r in data}
 need(len(d)==len(data));return d
r=rows('native.csv');d=rows('decisions.csv');p=rows('transport.csv');c=rows('storage/control.csv')
need(len(r)==108 and len(d)==216 and len(p)==1404 and len(c)==216)
b=unique([v for v in c if v['sector']=='2'],('label','tau'))
k=unique(r,('label','t','mode'))
reference=unique(d,('label','t','policy','cap'))
for (l,t,m),row in k.items():
 old=b[(l,str(int(t)/100))]
 py=reference[l,str(int(t)/100),'adjust','clip']
 need(row['heads'] in ('1','3') and int(t) in [5,10,15] and m in ('1','2'))
 need(all(row[i]==py[i] for i in 'abcd'))
 need(int(row['blocks'])==10+int(m)+sum(int(row[i]) for i in 'abcd'))
 need(float(row['maxerr'])<=int(t)/100 and all(0<=int(row[i])<=3 for i in 'abcd'))
need(len(set(v['label'] for v in r))==18)
primary=[i for i in r if i['mode']=='1'];alt=[i for i in r if i['mode']=='2']
need(total(primary,'heads')==108 and len(primary)==54)
ts={}
for t in ['5','10','15']:
 a=[v for v in primary if v['t']==t];need(len(a)==18)
 ts[t]={'blocks':total(a),'max_observed_rel_error_rounded':max(float(v['maxerr']) for v in a),'adjustments':total(a,'adjusts'),'refinements':total(a,'stages')}
counts=[32*len(primary),total(b.values()),total(primary),total(alt)]
need(counts==[1728,1055,831,885])
p=unique(p,('label','t','mode','prefetch'))
for (l,t,m,pf),v in p.items():
 need(0<=int(pf)<=12 and int(v['useful'])==int(k[l,t,m]['blocks'])<=int(v['charged'])<=22+int(m))
pr={}
for i in range(13):
 v=[row for (l,t,m,pf),row in p.items() if m=='1' and int(pf)==i]
 pr[i]=[total(v,'charged'),total(v,'requests')]
s=rows('shift.csv');need(len(s)==90 and total(s,'heads')==180 and all(x['status']=='0' and float(x['maxrelative'])<=.10 for x in s))
need(len(unique(s,('label','variant')))==90)
out={'scope':'18 archived groups across 3 tolerances, BF16 operands, CPU research','input_sha256':hashlib.sha256(Path('inputs.npz').read_bytes()).hexdigest(),'threshold_percent':ts,'cold_blocks_4096':dict(zip(['dense','prior_control','rans','palette'],counts)),'cold_reduction_vs_dense':1-counts[2]/counts[0],'cold_reduction_vs_control':1-counts[2]/counts[1],'plane_order_prefetch_blocks_and_requests':pr,'query_shifts_verified_heads':180,'query_shifts_max_relative_error_rounded':max(float(v['maxrelative']) for v in s)}
print(json.dumps(out,sort_keys=True,allow_nan=False,indent=2))
