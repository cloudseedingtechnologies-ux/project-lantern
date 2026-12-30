"""Recompute input-only reference labels, preserving the original order.
python3 -IBS grade.py PATH_TO_EXTRACTED_v2.9 NEW.jsonl.xz
"""
import hashlib,json,lzma,os,sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from referee import make_bank,solve,need
FREEZE = 'b793543512314af964c0c79f60555c56b41bd051b217c1df3419d5a2462bf6b1'
INPUT = 'edcb52fcf2ddcbaf81a5a98a5703cae0108567abf5d05c8f85130b45c87a9a92'
def sha(b):return hashlib.sha256(b).hexdigest()
def compact(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode()
def pins():
    m=(HERE/'REFEREE.sha256').read_bytes()
    need(sha(m)==FREEZE,'referee freeze')
    for line in m.decode().splitlines():
        digest,path=line.split('  ')
        need(sha((HERE/path).read_bytes())==digest,path)
def inputs(root):
    source=root/'evidence/inputs.jsonl.xz'
    need(sha(source.read_bytes())==INPUT,'input pin')
    seen=set()
    with lzma.open(source,'rb') as f:
        for num,row in enumerate(f):
            key,group,serial,T,physical,_bankhash,_overlap=json.loads(row)
            need(key not in seen and sha(compact([T,sorted(physical)]))==key,'input identity')
            seen.add(key)
            bank=make_bank(physical)
            yield key,group,serial,T,bank,_bankhash
    need(len(seen)==2400,'coverage')
def run(root,dest):
    need(not dest.resolve().is_relative_to(root.resolve()),'preserve source')
    pins()
    h=hashlib.sha256()
    with dest.open('xb') as stream:
        with lzma.open(stream,'wb',preset=2) as f:
            for key,group,serial,T,bank,_ in inputs(root):
                r=solve(bank,T)
                proof=r.pop('proof')
                ties=proof['ties']
                entry=dict(key=key,group=group,serial=serial,proof_sha256=sha(compact(proof)),
                           ties=ties,rounded_at=proof['rounded_at'],attempts=proof['attempts'],**r)
                packet=compact(entry)+b'\n'
                h.update(packet)
                f.write(packet)
        stream.flush();os.fsync(stream.fileno())
    need(sha(lzma.decompress(dest.read_bytes()))==h.hexdigest(),'closed reference')
    print(h.hexdigest(),dest)
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    run(*map(Path,sys.argv[1:]))
