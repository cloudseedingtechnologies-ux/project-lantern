"""Run once, in a fresh unscored copy. Uses exclusive creation."""
from pathlib import Path
import hashlib,os,json
R=Path(__file__).resolve().parent
def h(x):return hashlib.sha256(x).hexdigest()
def put(n,x):
    b=(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
    with (R/n).open('xb')as f:f.write(b)
    print(n,h(b))
pins={str(p.relative_to(R)):h(p.read_bytes())for p in sorted(R.rglob('*'))if p.is_file()}
if pins['size_tree.py']!='305523307824a184959c954c43fcc75aded5b66c5fd7027ceba8c70046a9b42c':raise ValueError()
put('freeze.json',pins)
put('draw.json',dict(freeze=h((R/'freeze.json').read_bytes()),seed=os.urandom(32).hex()))
