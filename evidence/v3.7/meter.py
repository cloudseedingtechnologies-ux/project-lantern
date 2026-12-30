"""Shared CPU lookup only. No deadlines can be inferred from these samples."""
import sys,time,gc,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
samples=[]
for p in (1,2,3):
    b,g,h,v=panel(p)
    order=[x for t,x in traces.gen(p,'jitter')][:3072]
    rows=[v[i] for i in order]
    for rep in range(8):
        for small in ((True,False) if (p+rep)%2 else (False,True)):
            gc.collect()
            k=time.process_time_ns();mem,get=setup(b,g,h,small)
            setup_ns=time.process_time_ns()-k
            out=[None]*3072
            w=time.perf_counter_ns();k=time.process_time_ns()
            for i,x in enumerate(order):out[i]=get(mem,x)
            t=time.process_time_ns()-k
            wall=time.perf_counter_ns()-w
            need(out==rows,'result')
            samples.append(dict(python=platform.python_version(),panel=p,rep=rep,
                method='select' if small else 'full',count=len(out),cpu_ns=t,wall_ns=wall,setup_ns=setup_ns,
                signed=H(b''.join(struct.pack('>Q',W._slot(*z))for z in out)).hex()))
sys.stdout.buffer.write(__import__('common').A['table'](samples))
