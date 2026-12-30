import sys, csv, math, statistics
from collections import defaultdict
D=defaultdict(list)
with open(sys.argv[1]) as f:
    for row in csv.DictReader(f):
        t=row['test']
        D[(t,row['heads'],row["codec"] if t.startswith("reader") else "both")].append((float(row["lut_us"]),float(row["vec_us"])))
if len(D)!=12 or sum(map(len,D.values()))!=3024:raise ValueError("incomplete")
print("warm_us heads codec pairs control_p50 control_p95 pilot_p50 pilot_p95 ratio_of_medians paired_wins")
for (test,g,c),v in sorted(D.items(),reverse=True):
    a,b=map(sorted,zip(*v))
    med=statistics.median
    i=math.ceil(0.95*len(a))-1
    print(test,g,c,len(v),*(f'{x:.3f}' for x in (med(a),a[i],med(b),b[i],med(a)/med(b))),sum(y<x for x,y in v))
