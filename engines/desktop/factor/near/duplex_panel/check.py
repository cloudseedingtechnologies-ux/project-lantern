"""Recheck the private input design. Optional argument is the directory with both raw files."""
from pathlib import Path
from hashlib import sha256
import json,sys,subprocess
H=Path(__file__).resolve().parent
def need(t,m):
    if not t:raise ValueError(m)
def inventory():
    entries=set()
    for row in (H/'SHA256SUMS').read_text().splitlines():
        d,k=row.split('  ',1)
        p=H/k
        need(k not in entries and k==p.name and not p.is_symlink()and p.is_file()and sha256(p.read_bytes()).hexdigest()==d,k)
        entries.add(k)
    need(entries=={p.name for p in H.iterdir()if p.name!='SHA256SUMS'},'inventory')
    return len(entries)
def run(f,*args):
    return subprocess.check_output([sys.executable,'-IBS',str(H/f),*args],cwd=H)
def main():
    count=inventory()
    need(run('pack.py').strip().decode()==sha256((H/'data.json').read_bytes()).hexdigest(),'book')
    for key in ('all','witness'):need(run(key+'.py')==(H/(key+'.log')).read_bytes(),key)
    raw=None
    if len(sys.argv)>1:
        b=run('witness.py',str(Path(sys.argv[1]).resolve()))
        x=json.loads(b)
        need(x['status']=='PASS','raw')
        raw=dict(sha256=sha256(b).hexdigest(),measure=x['measure'],equal_packets=x['equal_packets'])
    need(count==inventory(),'source')
    return dict(status='PASS',inventory=count,raw=raw)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
