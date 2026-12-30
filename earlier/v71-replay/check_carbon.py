"""Exact uniform-attention checks for the supplied W141 batch interface.
Python 3.10+ with the standard library, Linux x86-64. Invokes the specified local binary.
"""
from fractions import Fraction
from pathlib import Path
import csv, struct, subprocess, sys, tempfile

def build():
    rows=[]
    for s in (Fraction(1),Fraction(1,2**65)):
        for swap in (False,True):
            first=[2**65,544,-2**65]
            if swap: first[1],first[2]=first[2],first[1]
            v=[s*x for x in first]
            # All three terms are represented exactly in the input BF16 format.
            for x in v:
                raw=struct.pack('<f',float(x))
                if raw[:2]!=b'\0\0' or Fraction(struct.unpack('<f',raw)[0])!=x:
                    raise ValueError('not exact BF16')
            for gram in (0,2):
                for quant in (0,1,2):
                    rows.append((s,swap,v,gram,quant))
    return rows

def pack(case):
    s,swap,v,gram,quant=case
    header=struct.pack('<18i6d',544,4,4,1,4,gram,1,1,gram!=0,1,1,quant,0,0,0,0,0,0,
                       .10,1.,4.,0.,1.5,.035)
    return (header + bytes(544*64*4) + b''.join(struct.pack('<f',float(x))*64 for x in v)
            + bytes(541*64*4) + bytes(64*4))

def main(exe):
    cases=build()
    out=csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['scale','order','trailer_B','format','ok','value_per_coord','exact_real','rel_error','within_10pct','final_bits'])
    with tempfile.TemporaryDirectory() as td:
        inp,dest=Path(td)/'in.bin',Path(td)/'out.bin'
        inp.write_bytes(struct.pack('<2I',0x57313431,len(cases))+b''.join(map(pack,cases)))
        subprocess.run([exe,'--eval-batch-bin',inp,dest],check=True)
        with dest.open('rb') as fd:
            if struct.unpack('<2I',fd.read(8))!=(0x5637314F,len(cases)): raise RuntimeError('wrong header')
            fmt=struct.Struct('<20i8Q4i64d')
            for s,swap,v,gram,quant in cases:
                a=fmt.unpack(fd.read(fmt.size))
                if a[0] not in (0,1) or a[18:20]!=(4,1): raise ValueError('bad reply')
                ok=bool(a[0])
                ref=sum(v)/544
                if ref!=s or len(set(a[32:]))!=1: raise ValueError('unexpected vector')
                z=Fraction(a[32]) if ok else None
                err=abs((z-ref)/ref) if ok else None
                out.writerow([s,'control' if swap else 'cancellation',174 if gram else 0,
                              ('FP64','FP32','BF16')[quant],int(ok),z,ref,err,
                              int(err<=Fraction(1,10)) if ok else None,
                              '/'.join(map(str,a[28:32])) if ok else None])
            if fd.read(1): raise ValueError('extra bytes')
if __name__=='__main__':
    main(str(Path(sys.argv[1]).resolve(strict=True)))
