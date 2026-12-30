import runpy,json,time
from pathlib import Path
p=Path('../previous/compact')
c=runpy.run_path(str(p/'replay.py'))
g=runpy.run_path('rapid.py')['get']
for panel,info in json.loads((p/'results.json').read_text()).items():
 b=c['bind']((p/(panel+'.bin')).read_bytes(),bytes.fromhex(info['generation']),bytes.fromhex(info['sha256']))
 t=time.process_time_ns();x=[c['get'](b,i)[0] for i in range(3072)];t=time.process_time_ns()-t
 u=time.process_time_ns();y=[g(b,i)for i in range(3072)];u=time.process_time_ns()-u
 print(panel,t,u,t/u,x==y)
