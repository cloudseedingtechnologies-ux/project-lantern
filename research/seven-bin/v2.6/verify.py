"""Recheck the release or replay selected cohorts. Every launch uses fresh private space."""
import json,os,hashlib,sys,subprocess,lzma,tempfile,concurrent.futures
from pathlib import Path
from argparse import ArgumentParser
root=Path(__file__).resolve().parent
def need(b,e):
    if not b:raise RuntimeError(e)
def digest(b):return hashlib.sha256(b).hexdigest()
def check_manifest(f):
    for line in Path(f).read_text().splitlines():
        sha,p=line.split('  ',1)
        need(Path(p).is_file() and digest(Path(p).read_bytes())==sha,p)
def main():
    a=ArgumentParser()
    a.add_argument('mode',choices=('quick','paired','all','original','transfer'),default='quick',nargs='?')
    a.add_argument('--jobs',type=int,default=1)
    args=a.parse_args()
    os.chdir(root);os.umask(0o077)
    need(1<=args.jobs<=8,'workers')
    temp=Path(tempfile.mkdtemp()).resolve()
    print('Fresh replay',temp,flush=True)
    for f in ['PRECOMMIT','POLICY','EXTENSION','TRANSFER']+(['SHA256SUMS'] if Path('SHA256SUMS').is_file() else []):
        check_manifest(f)
    def invoke(cmd,dest=None):
        data=subprocess.check_output([sys.executable,'-IBS']+cmd,text=False)
        if dest:
            need(data==Path(dest).read_bytes(),dest)
        return data
    for src,dst in (('anchors.py','evidence/rom.json'),('extension.py','evidence/composed_rom.json'),
        ('ref/test_judge.py','ref/SELFTEST.json'),('boundary.py','evidence/boundary.json'),
        ('sharp.py','evidence/sharp.json'),('checks/images.py','checks/images.json'),
        ('join.py','Lantern_v2_6_Results.csv')):
        invoke([src],dst);print('PASS',dst,flush=True)
    for f in ('checks/reread.py','checks/dense_controls.py'):
        print(invoke([f]).decode().strip(),flush=True)
    inv=json.loads(Path('evidence/ledgers.json').read_bytes())
    selected={'quick':[],'paired':['b12.csv','r12.csv','t12.csv','tight.csv'],
              'original':[i for i in inv if i[0] in 'br'],'transfer':[i for i in inv if i.startswith('t') and i!='tight.csv'],'all':list(inv)}[args.mode]
    def replay(n):
        dest=temp/n
        if n=='tight.csv':cmd=['tighten_job.py',str(dest)]
        elif n[0]=='b':cmd=['experiment.py',n[1:-4],str(dest)]
        else:cmd=['transfer_job.py',n[1:-4],str(dest),'plus' if n[0]=='r' else 'transfer']
        result=invoke(cmd)
        (temp/(n+'.log')).write_bytes(result)
        need(digest(dest.read_bytes())==inv[n]['sha256'] and dest.read_bytes()==lzma.decompress(
            (Path('evidence/ledger')/(n+'.xz')).read_bytes()),n)
        return n
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for n in pool.map(replay,selected):print('PASS',n,flush=True)
    print('OK',args.mode,len(selected),'ledgers regenerated')
if __name__=='__main__':main()
