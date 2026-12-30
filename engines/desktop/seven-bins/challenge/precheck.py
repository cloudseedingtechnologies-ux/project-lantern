"""Structural checks only. The fixed 0x5a pilot never qualifies a receiver."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind

def need(ok,reason):
    if not ok:
        raise ValueError(reason)

def decode(w):
    sign = -1 if w>32767 else 1
    x = w & 32767
    if x < 128:
        return sign*x
    scale = (x >> 7)-1
    return sign*((x&127)+128) << scale

def inspect():
    metrics={'checked_bins':0,'numerator_coordinates':0,'checked_tower_choices':0,'max_primitive_bits':0}
    for p,k in blind.ORDERS:
        for r in range(16):
            for d in range(2):
                for o in range(-1,7):
                    mult=[p]*7
                    if o>=0:
                        mult[o]-=1
                    t=(r*2+1)<<(149-k)
                    H=blind.contact(t,mult,d,0)
                    metrics['checked_tower_choices']+=1
                    metrics['max_primitive_bits']=max(metrics['max_primitive_bits'],max(abs(h).bit_length() for h in H))
    prior=blind.realize
    def checked(src,D,N,flip,balance=False):
        rows=prior(src,D,N,flip,balance)
        mass=[0]*7
        values=[[0]*64 for _ in range(7)]
        for a,s,v,c in rows:
            j=6-s if flip else s
            m=c*(2**(144+a))
            mass[j]+=m
            for k,w in enumerate(v):
                if w:
                    values[j][k]+=m*decode(w)
        need(D==mass and N==values,'physical encoding')
        metrics['checked_bins']+=7
        metrics['numerator_coordinates']+=7*64
        return rows
    try:
        blind.realize=checked
        metrics['pilot']=blind.validate(bytes([90])*32)
    finally:
        blind.realize=prior
    need(metrics['numerator_coordinates']==1280*7*64,'structured coverage')
    print(json.dumps(metrics,sort_keys=True,indent=2))

if __name__=='__main__':
    inspect()
