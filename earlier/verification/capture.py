"""Capture returned bytes directly from the archived CPU-only cancellation drivers.
Usage: python3 -IBS capture.py PATH_TO_VERIFIED_LANTERN_AUDIT NEW_DEST NEW_WORK
Never modifies supplied code. Requires same C++ prerequisites as original arithmetic test.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,sys,subprocess,os
def need(x,msg):
 if not x: raise ValueError(msg)
src,dest,work=[Path(x).resolve() for x in sys.argv[1:]]
p=src/'originals/Lantern_V71_Independent_Replay.zip'
need(sha256(p.read_bytes()).hexdigest()=='2769b22e13613b105b07c9de361e47f35fbceffc126128f0aaae3bfd50e433cc','replay pin')
need(sys.byteorder=='little','requires little endian')
dest.mkdir();work.mkdir()
with ZipFile(p) as z:z.extractall(work)
base=work/'Lantern_V71_Independent_Replay'
subprocess.run(['sha256sum','--strict','--check','--quiet','SHA256SUMS'],cwd=base,check=True)
src403,=(base/'carbon').glob('403*.cpp')
subprocess.run(['g++','-std=c++23','-march=x86-64','-O3','-ffp-contract=off','-Wall','-Wextra','-Werror',str(src403),'-o',str(work/'carbon-test')],cwd=work,check=True)
hook="""
import hashlib,json
capture_dir=Path(sys.argv[2])
def savecase(key,data,z):
    rows=capture_dir/'capture.jsonl'
    inp=hashlib.sha256(data).hexdigest()
    source=capture_dir/(inp+'.kvq')
    if not source.exists():source.write_bytes(data)
    if source.read_bytes()!=data:raise ValueError('input')
    row={'key':key,'kvq':inp,'response':None if z is None else z.hex()}
    with rows.open('a') as stream:print(json.dumps(row,sort_keys=True),file=stream)
"""
for family in ('carbon','cobalt'):
 code=(base/('check_'+family+'.py')).read_text()
 start=code.index("if __name__")
 code=code[:start]+hook+code[start:]
 if family=='carbon':
  code=code.replace('a=fmt.unpack(fd.read(fmt.size))','reply=fd.read(fmt.size);a=fmt.unpack(reply)')
  mark='                ref=sum(v)/544'
  # 18 int32 + six double header bytes, then K,V,Q. Re-encode input from
  # the same exact args, compare later against independently created tensors.
  addition="""                savecase(['carbon',str(s),int(swap),gram,quant],pack((s,swap,v,gram,quant))[120:],reply[-512:] if ok else None)
"""
  arg=work/'carbon-test'
 else:
  mark='                                equal=ok and len(set(y))==1'
  addition="""                                savecase(['dense' if is_dense else 'cobalt',str(scale),int(swap),hot,scalar],bytes(K)+bytes(v)+bytes(Q),bytes(y) if ok else None)
"""
  arg=base/'cobalt'
 need(code.count(mark)==1,'instrumentation position')
 probe=work/(family+'_probe.py');probe.write_text(code.replace(mark,addition+mark))
 output=subprocess.check_output([sys.executable,'-IBS',str(probe),str(arg),str(dest)],cwd=work,env=dict(os.environ,TMPDIR=str(work),HOME=str(work)))
 need(output==(src/('evidence/'+family+'.csv')).read_bytes(),'divergent archived output')
 print(family,'CSV matched',len(output.splitlines())-1)
print('capture.jsonl',sha256((dest/'capture.jsonl').read_bytes()).hexdigest())
