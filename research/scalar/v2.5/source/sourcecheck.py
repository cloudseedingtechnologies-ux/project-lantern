"""Read the pinned M5 ZIP as data, with no extraction. Counts are per input."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

def check(ok):
    if not ok:
        raise ValueError("receipt consistency failure")

def tie_key(p):
    lane=p%32
    return ((p%128)//32, int(format(lane,'05b')[::-1],2),p//128)

def check_ties():
    # Emulate order of leaves reaching lane 0 under right-shuffle offsets.
    order=[[i] for i in range(32)]
    for off in [16,8,4,2,1]:
        order=[order[i]+(order[i+off] if i+off<32 else []) for i in range(32)]
    check(order[0]==sorted(range(32),key=tie_key))
    print("Equal positive costs at pages 1 and 16, winner",min((1,16),key=tie_key))

def g1():
    for idx,y,z in [(3,F(0),F(0)),(10,F(1,260<<54),F(63,2**68)),
                    (13,F(1024,132),F(31,4)),(19,F(256,2564),F(51,512))]:
        check(100*(y-z)**2<=y*y)
        check(z.denominator.bit_count()==1 and z.numerator.bit_length()<=8 and (not z or F(1,2**126)<=z<2**127))
        print("G1",idx,"target",y,"BF16 example",z,"relative error",abs(z-y)/y if y else 'undefined (exact zero)')

def main(path):
    b=Path(path).read_bytes()
    check(sha256(b).hexdigest()=='c9193329f2eac9b3558b2b01c096363135356f5204bc6f0f710c0dd1ace0dad2')
    check_ties()
    g1()
    with ZipFile(BytesIO(b)) as z:
        rows=list(map(json.loads,z.read('perhead_Qwen2_5_7B_T131076.jsonl').splitlines()))
        data=json.loads(z.read('v72_11_5way_Qwen2_5_7B_T131076_batched.json'))['files']
    check(len(rows)==140 and len(data)==5)
    for layer,d in zip((0,7,14,21,27),data):
        seen=Counter()
        picks=[]
        untouched=0
        for group in range(4):
            heads=[r for r in rows if r['layer']==layer and r['kv_group']==group]
            check([r['head'] for r in heads]==list(range(7*group,7*(group+1))))
            masks=[int.from_bytes(bytes.fromhex(r['gpu_active_page_mask_hex']),'little') for r in heads]
            check(all(m.bit_length()<=1023 for m in masks))
            picks.extend(m.bit_count() for m in masks)
            n=[sum((m>>p)&1 for m in masks) for p in range(1023)]
            seen.update(n)
            if all(r['gpu_certified'] and r['gpu_tier'] in (0,1) for r in heads):
                untouched+=n.count(0)
        active=4092-seen[0]
        tranches=sum((n+3)//4*c for n,c in seen.items())
        check(untouched==d['v11_exact_untouched_kv_pages'] and d['B_seq']==8 and d['file'].endswith(f'L{layer:02d}.rkv'))
        print(f'L{layer:02d} nominal_group_pages={active} four_head_tranches={tranches} untouched={untouched} max_picks={max(picks)} total_picks={sum(picks)}')
        if layer==7:
            print("L07 B=8 payload bytes, dense KV",8*4*131076*128*2*2,"K8",4092*8*4096*4,"Stage1 KV",tranches*8*128*128*2*2)

if __name__=='__main__':
    main(sys.argv[1])
