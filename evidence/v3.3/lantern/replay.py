"""Reproduce all deterministic claims. No writes or external dependencies."""
from pathlib import Path
import sys,hashlib,json,subprocess
R=Path(__file__).resolve().parent
def need(v,k):
    if not v:raise ValueError(k)
def h(path):return hashlib.sha256((R/path).read_bytes()).hexdigest()
need(h('draw.json')=='688311691fb4f908dd2a16fda1bbae6b5b6af1da9f3ec24ea26909381a2b3abd','draw')
need(h('freeze.json')=='eb2f441fcbf5dbbdb79991888ca1310c7f14612193f07f52cd401eb7cddbf2ce','freeze')
for k,v in json.loads((R/'freeze.json').read_bytes()).items():need(h(k)==v,k)
for script,report in [('fresh/judge.py','fresh/summary.json'),('meter32.py',None),('check/check.py','check/result.json'),
                      ('study32.py',None),('inspect32.py','independent.json'),('size_tree.py','fold.json'),
                      ('paired.py','paired.csv'),('overlap.py','post.json'),('binding.py','binding.json')]:
    b=subprocess.check_output([sys.executable,'-IBS',str(R/script)]+(['draw.json']if script.startswith('fresh/')else []),cwd=R)
    if report:need(b==(R/report).read_bytes(),script)
    print('PASS',script,flush=True)
post=json.loads((R/'post.json').read_bytes())
for k,v in json.loads((R/'overlap.json').read_bytes()).items():need(post[k]==v,k)
print('PASS EE3.3 scalar panel',flush=True)
