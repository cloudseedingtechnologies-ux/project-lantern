from collections import defaultdict
import csv
a=defaultdict(list)
for line in open('expanded.log'):
 s=line.split()
 a[int(s[0]),s[1][:4],int(s[3]),s[4],s[-1]].append(list(map(int,s[5:10])))
if len(a)!=96 or any(len(x)!=6 for x in a.values()):raise ValueError()
with open('table.csv','w') as f:
 w=csv.writer(f)
 w.writerow('stored_bits model key_bits tolerance ratio modeled_bytes dense_bytes group_pass heads head_pass savings_pct'.split())
 for key in sorted(a):
  col=list(map(sum,zip(*a[key])))
  w.writerow([*key,*col,round(100*(1-col[0]/col[1]),3)])
