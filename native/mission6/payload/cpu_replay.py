"""Offline replay of Cobalt's Python suites. CPython 3.12. No CUDA execution."""
from pathlib import Path
from hashlib import sha256
import sys,json,tempfile,runpy
def need(ok,why):
    if not ok:raise ValueError(why)
def pin(p,h):
    need(sha256(p.read_bytes()).hexdigest()==h,p)
def main(root,base):
    v=root/'gpu_v72_12'
    src=v/'verify_v72_12_bounds_cpu.py'
    cu=v/'lantern_v72_12_d128_gpu.cu'
    original=v/'verify_v72_12_bounds_cpu_receipt.json'
    pin(src,'9ff3e0596400eb0d2a410bd26c3c0b8cf748d2907978cb14e03b9ada664c8ea3')
    pin(cu,'1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6')
    pin(base,'18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9')
    pin(original,'5135b05a6e50b2f6ce6812739a47800a87688a13a4629b929da10a04d54f2b68')
    def strip(d):
        d['pinned_cuda_source'].pop('path')
        d['frozen_v72_11_base'].pop('path')
        d['summary'].pop('elapsed_sec')
        d['suites'][5].pop('v72_12_cu_path')
        return d
    with tempfile.TemporaryDirectory()as tmp:
        out=Path(tmp)/'replay.json'
        entry=runpy.run_path(str(src))['main']
        entry.__globals__.update(OUT_DIR=Path(tmp),V712_CU=cu,FROZEN_V711_CU=base,RECEIPT_JSON=out)
        need(entry()==0,'replay')
        data=strip(json.loads(out.read_bytes()))
        need(data==strip(json.loads(original.read_bytes())),'receipt (non-path, non-time)')
        print('ALL NON-PATH AND NON-TIME FIELDS IDENTICAL')
        print('normalized',sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if __name__=='__main__':main(*[Path(p).resolve() for p in sys.argv[1:]])

