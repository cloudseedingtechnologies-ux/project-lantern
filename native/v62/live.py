import runpy,json,pathlib,tempfile,sys
v=runpy.run_path('384.py')
r=json.load(open('385.json'))
with tempfile.TemporaryDirectory(dir='.') as d:
 a=v['run_cleanroom_live_replays'](pathlib.Path(sys.argv[1]).resolve(),pathlib.Path(d))
 print('replay equals 385',a==r['cleanroom_live_binary_replay'])
 print([(k,a[k]) for k in a if not isinstance(a[k],(dict,list))])
 if a!=r['cleanroom_live_binary_replay']:raise ValueError('replay mismatch')
