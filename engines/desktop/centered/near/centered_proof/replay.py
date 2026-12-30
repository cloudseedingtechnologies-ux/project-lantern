"""Regenerate the three result folders in this private directory and compare bytes."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys
import time

def main():
    os.umask(0o077)
    here=Path(__file__).resolve().parent
    details={'python':sys.version,'runs':[]}
    if hasattr(os,'sched_getaffinity'):
        details['cpu_affinity']=sorted(os.sched_getaffinity(0))
        details['nice']=os.getpriority(os.PRIO_PROCESS,0)
    with TemporaryDirectory(prefix='replay-',dir=here) as scratch:
        dst=Path(scratch)
        jobs=[('extension.py',['result_v1']),('quotient.py',['result_v1','result_v2']),
              ('direct.py',['result_v1','result_v2','direct_records'])]
        for name,args in jobs:
            now=time.monotonic()
            result=subprocess.run([sys.executable,'-IBS',str(here/name),*args],cwd=dst,
                                  check=True,capture_output=True)
            details['runs'].append(dict(script=name,elapsed_s=round(time.monotonic()-now,3),
                                        stdout_sha256=sha256(result.stdout).hexdigest()))
        matches={}
        for _,args in jobs:
            folder=Path(args[-1])
            before=sorted(p.name for p in (here/folder).iterdir())
            after=sorted(p.name for p in (dst/folder).iterdir())
            if before!=after:
                raise ArithmeticError('file inventory mismatch')
            for filename in before:
                path=folder/filename
                data=(dst/path).read_bytes()
                if (here/path).read_bytes()!=data:
                    raise ArithmeticError('nonidentical replay '+str(path))
                matches[str(path)]=sha256(data).hexdigest()
        details['byte_identical']=matches
    print(json.dumps(details,sort_keys=True))

if __name__=='__main__':
    main()
