from pathlib import Path
import runpy,json,statistics,time,random
p=Path('../previous/compact');c=runpy.run_path(str(p/'replay.py'))
blobs=[(p/(panel+'.bin')).read_bytes() for panel in ('dev','new1','new2','new3')]
order=list(range(3072));random.Random(33).shuffle(order)
expected=[[c['get'](b,j)[0]for j in order] for b in blobs]
def main():
 import sys
 fs=[runpy.run_path(x)['get']for x in sys.argv[1:]]
 vals=[[]for g in fs]
 for n in range(3):
    for z,b in enumerate(blobs):
        for k0 in range(len(fs)):
            k=(k0+n+z)%len(fs);g=fs[k]
            t=time.process_time_ns();out=[g(b,a)for a in order];u=time.process_time_ns()
            if out!=expected[z]:raise Exception((sys.argv[k+1],z))
            vals[k].append((u-t)/1e6)
 for tag,a in zip(sys.argv[1:],vals):print(tag, statistics.median(a),sum(a)/len(a))
main()
