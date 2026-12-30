import runpy,json,hashlib,tempfile,pathlib
r=json.load(open('390.json'))
v=runpy.run_path('389.py')
s=json.load(open('self.json'))
print(s.keys())
if hashlib.sha256(open('self.json','rb').read()).hexdigest() not in str(r):raise ValueError('selftest')
with tempfile.TemporaryDirectory(dir='.') as d:
 x=v['run_live_cleanroom_replays'](pathlib.Path('blank').resolve(),pathlib.Path(d))
 if x!=r['live_cleanroom_cpp23_replays']:raise ValueError('replay')
 print('live match',list(x))
