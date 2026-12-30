"""Private read-only checks for the design and optional scored physical streams."""
from pathlib import Path
from hashlib import sha256
import json,sys,subprocess,argparse
H=Path(__file__).resolve().parent
def need(v,why):
    if not v:raise ValueError(why)
def inventory():
    selected=set()
    for row in (H/'SHA256SUMS').read_text().splitlines():
        d,p=row.split('  ',1)
        need(p not in selected and Path(p).name==p and p!='SHA256SUMS','entry')
        selected.add(p)
        f=H/p
        need(f.is_file()and not f.is_symlink()and sha256(f.read_bytes()).hexdigest()==d,p)
    need(selected=={p.name for p in H.iterdir()if p.name!='SHA256SUMS'},'coverage')
    return len(selected)
def run(name,*args):
    return subprocess.check_output([sys.executable,'-IBS',str(H/name),*args],cwd=H)
def main():
    need(__debug__ and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.isolated,'use -IBS')
    p=argparse.ArgumentParser()
    p.add_argument('--parents',action='store_true',help='also check derivation against preserved parent sources')
    p.add_argument('--streams',type=Path,help='optional external directory of streams.xz plus streams.json')
    a=p.parse_args()
    comparisons={}
    n=inventory()
    pairs=[('witness.py','pilot.json'),('all_choices.py','all_choices.log')]
    if a.parents:pairs.append(('attempts.py','attempts.log'))
    for prog,name in pairs:
        record=run(prog)
        need(record==(H/name).read_bytes(),name)
        comparisons[name]=sha256(record).hexdigest()
    if a.parents:
        pin=run('prepare.py').split()[0].decode()
        need(pin==sha256((H/'data.json').read_bytes()).hexdigest(),'rebuild')
        comparisons['data.json']=pin
    reported=None
    if a.streams:
        record=run('witness.py',str(a.streams.resolve()))
        info=json.loads(record)
        need(info['status']=='PASS','raw')
        reported=dict(stress=info['contacts'],identical_4_packets=info['identical_full_packets'],raw_receipt_sha256=sha256(record).hexdigest())
    need(inventory()==n,'changed')
    print(json.dumps(dict(status='PASS',inventory=n,regenerated=comparisons,scored_physical=reported),sort_keys=True))
if __name__=='__main__':main()
