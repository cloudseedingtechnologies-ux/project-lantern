#!/usr/bin/env python3
"""Compare W142 V71 with an exact-real uniform-attention oracle, no perf timing.
Run from a writable scratch directory:
    python3 -IBS check_cobalt.py /path/to/v71_suite > cobalt.csv
Requires Linux x86-64 and g++ supporting C++23. All data are synthetic.
"""
from fractions import Fraction
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from subprocess import run
import ctypes as c
import sys
import csv

PINS = {
    'lantern_v71.cpp': '1f1b1d93ddd0fdfe23227923c44c6f71fd7c4c5eb4c5b1733ac5b5b5c85d737e',
    'lantern_v71_io.hpp': '53e61e144becbf8a0e4b8f5b198554611d17a842a95ebab524511ec0189333e4',
    'lantern_v71_core.hpp': '88c8ba41b862c7c78f50feec895947f73809ec9c77577b6d842c3bf6e2de5fd0',
}

def main():
    src=Path(sys.argv[1]).resolve(strict=True)
    with TemporaryDirectory(dir=Path.cwd()) as tmp:
        d=Path(tmp)
        for name,h in PINS.items():
            b=(src/name).read_bytes()
            if sha256(b).hexdigest()!=h:
                raise ValueError('Wrong source bytes for '+name)
            (d/name).write_bytes(b)
        run(['g++','-std=c++23','-O3','-march=x86-64','-ffp-contract=off',
             '-pthread','-DV71_SHARED_LIB_ONLY','-shared','-fPIC','lantern_v71.cpp',
             '-o','libtest.so'],cwd=d,check=True)
        lib=c.CDLL(str(d/'libtest.so'))
        I,F,D,V,U,S = c.c_int,c.c_float,c.c_double,c.c_void_p,c.c_uint32,c.c_char_p
        R=c.c_longlong
        def bind(name,result,*args):
            f=getattr(lib,'v71_'+name)
            f.argtypes=list(args)
            f.restype=result
            return f
        seal=bind('seal_packets',V,I,I,I,V,V,U)
        release=bind('release_packets',None,V)
        build=bind('open_disk_store',V,S,V,I,I,I,S,S,I,V,V,U,V)
        close=bind('close_disk_store',None,V)
        test=bind('timed_single_disk',R,V,V,I,V,D,U,I,I,I,I,V,V,V,V)
        dense=bind('timed_single_dense',R,V,V,I,V,U,I,I,I,V,V)
        out=csv.writer(sys.stdout,lineterminator='\n')
        out.writerow(['input_scale','order','hot_k','dispatch','path','success','all_equal','value_per_coord','oracle_per_coord','relative_L2_error','within_10pct','reported_B_hi','final_bits','extra_passes'])
        T,H,P=544,1,4
        K,Q=(F*(T*64))(),(F*64)()
        for scale in (1,Fraction(1,2**65)):
            for swap in (False,True):
                seq=[2**65,544,-2**65]
                if swap: seq[1],seq[2]=seq[2],seq[1]
                v=(F*(T*64))()
                for i,x in enumerate(seq):
                    for j in range(64): v[64*i+j]=float(x*scale)
                    if Fraction(v[64*i])!=x*scale: raise ArithmeticError('FP32 rounding')
                # Equal logits, all coordinates equal. Relative L2 = scalar relative error.
                oracle=sum(Fraction(v[64*i]) for i in range(T))/T
                if oracle!=scale: raise ArithmeticError('oracle')
                # Same sealer and policy flags as benchmark_v71.py. No O_DIRECT, no io_uring.
                pk=seal(T,4,P,K,v,37)
                if not pk: raise ValueError('seal failed')
                info=(I*6)()
                ds=build(bytes(d/'lantern'),pk,P,0,0,bytes(d/'kv'),bytes(d/'v'),T,K,v,32,info)
                release(pk)
                if not ds: raise ValueError('disk store failed')
                try:
                    for hot in (0,1):
                        for scalar in (0,64):
                            for is_dense in (False,True):
                                y=(D*64)()
                                meta,bits,bound=(I*10)(),(I*P)(),(D*H)()
                                if is_dense:
                                    rc=dense(None,ds,H,Q,32|scalar,hot,0,0,y,meta)
                                else:
                                    rc=test(None,ds,H,Q,0.10,319|scalar,0,hot,0,0,meta,bits,y,bound)
                                ok=rc>=0
                                equal=ok and len(set(y))==1
                                if ok and not equal: raise ArithmeticError('unexpected coordinate asymmetry')
                                err=abs(Fraction(y[0])-oracle)/abs(oracle) if ok else None
                                out.writerow([str(scale),'control' if swap else 'cancellation',hot,
                                    'force_scalar' if scalar else 'auto','dense' if is_dense else 'V71',
                                    int(ok),int(equal),y[0] if ok else '',str(oracle),str(err) if ok else '',
                                    int(err<=Fraction(1,10)) if ok else '',
                                    bound[0] if ok and not is_dense else '',
                                    '/'.join(map(str,bits)) if ok and not is_dense else '',
                                    meta[2] if ok and not is_dense else ''])
                finally:
                    close(ds)

if __name__=='__main__':
    main()
