"""Predict source digests from original CUDA and pinned notebook text. Never run either."""
from hashlib import sha256
from pathlib import Path
import sys
import json


def pinned(path, expected):
    buf=Path(path).read_bytes()
    if sha256(buf).hexdigest()!=expected:
        raise ValueError("unexpected file digest")
    return buf.decode('utf-8')


def change(buf,old,new,number=1):
    if buf.count(old)!=number:
        raise ValueError("wrong number of locations")
    return buf.replace(old,new)


def predict(cu,nb):
    s=pinned(cu,"18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9")
    raw=pinned(nb,"f23c6dd02f941adba39e3d5b5339d8c81963668d4fb9858b0dee6f521a0c95bf")
    program=''.join(json.loads(raw)['cells'][2]['source'])
    tile=program.split('t2_2d = r"""',1)[1].split('"""',1)[0]
    start=s.index("__global__ __launch_bounds__(128, 4) void v711_tier2_splitk_tile_kernel(")
    end=s.index("// "+"="*76+"\n// V72.11 KERNEL T2B:")
    s=s[:start]+tile+s[end:]
    s=change(s,'dim3(t2_blocks)','dim3(H_q, k_split)',2)
    s=change(s,'const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));\n','',2)
    s=change(s,'"desktop_mean_res_cancel_2m54",T,Q,K,V,true','"desktop_mean_res_cancel_2m54",T,Q,K,V,false')
    reduce_tag=' void v711_tier2_splitk_reduce_kernel('
    for tag,old,new in [('loop_fold',None,None),('pass_1','128, 4','128, 2'),('pass_2','128, 2','128')]:
        if old:
            s=change(s,f'__launch_bounds__({old})'+reduce_tag,f'__launch_bounds__({new})'+reduce_tag)
        print(tag,len(s.encode('utf-8')),sha256(s.encode('utf-8')).hexdigest())


if __name__=='__main__':
    predict(*sys.argv[1:])
