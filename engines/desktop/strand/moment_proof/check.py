"""Run the exact proof scripts, verify the packet inventory and reject mutations."""
from pathlib import Path
import hashlib
import os
import sys
import json
import subprocess
import struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
import proof
import upper

def check(b,msg):
    if not b:
        raise ValueError(msg)
ROOT=Path(__file__).resolve().parent
def sha(b):
    return hashlib.sha256(b).hexdigest()

def validate_material():
    m=ROOT/'SHA256SUMS'
    lines=m.read_text().splitlines()
    jobs=[]
    for line in lines:
        h,path=line.split('  ')
        f=ROOT/path
        check(f.resolve().is_relative_to(ROOT)and not f.is_symlink()and sha(f.read_bytes())==h,'file integrity')
        jobs.append(path)
    check(len(set(jobs))==len(lines)and set(jobs)=={f.name for f in ROOT.iterdir()if f!=m},'inventory')
    return sha(m.read_bytes())

def main():
    key=validate_material()
    calls={}
    for stem, receipt in [('proof','certificate.json'),('upper','upper.json')]:
        a=subprocess.run([sys.executable,'-IBS',str(ROOT/(stem+'.py'))],
                         stdout=subprocess.PIPE,check=True).stdout
        check(a==(ROOT/receipt).read_bytes(),'receipt')
        calls[stem]=sha(a)

    rejected=[]
    def deny(name,fn,*args):
        try:
            fn(*args)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError('failed negative control '+name)
    candidate=json.loads((ROOT/'witnesses.json').read_bytes())[-1]
    a,b=proof.material(candidate)
    order=candidate['order']
    deny('altered nonzero row',proof.verify,a[:2]+struct.pack('<h',19)+a[4:],b,order)
    deny('identical distributions',proof.verify,a,a,order)
    deny('reversed claims',proof.verify,b,a,order)
    deny('overstated moment order',proof.verify,a,b,order+1)
    deny('truncated stream',proof.keys,a[:-1])
    deny('invalid key',proof.keys,struct.pack('<h',129)+a[2:])
    trip=upper.PHI[1]
    deny('invalid dual equations',upper.prove_form,trip,'constant',[[0]*257],1)
    deny('excess dual norm',upper.prove_form,trip,'constant',[[-1]+[0]*256],1)
    deny('asymmetric terminal divisor',upper.branch,[1,3,2],3,1,10)
    deny('missed feasible endpoint',upper.branch,[1,2,1],3,1,10)
    check(key==validate_material(),'changed files')
    print(json.dumps(dict(status='PASS',receipts=calls,manifest=key,rejected=rejected),sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    main()
