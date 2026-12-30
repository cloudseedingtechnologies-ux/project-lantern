"""Unmetered rounder comparison on all 16,256 adjacent levels through magnitude one."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from candidate_probe import extract
from contacts import U
ordinary=extract('near/factor/kernels.py','ordinary')
factor=extract('near/factor/kernels.py','factor')

def run():
    assert __debug__
    # Adjacent spacings are 1 through word 255, then double at each binade.
    a=0
    counts={102:0,498:0}
    for w in range(0x3f80):
        b=a+(1<<max(0,w//128-1))
        for d in (-1,0,1):
            mag=w+int(d>0 or (d==0 and (w&1)))
            for s in (-1,1):
                expected=mag+32768*int(s<0 and mag>0)
                x=s*(((a+b)<<101)+d)
                result,words,_=ordinary((x,16<<102,0,0),12)
                assert result=='YES' and words==(expected,16,0,0)
                counts[102]+=1
                if b<=17:
                    y=s*((a+b)*(U//2)+d)
                    result,words,score=factor((y,0,0,0),14)
                    assert words==(expected,0,0,0)
                    assert score==100*(abs(y)-mag*U)**2-y*y
                    counts[498]+=1
        a=b
    assert a==1<<133 and counts=={102:97536,498:102}
    return dict(status='PASS',adjacent_pairs=0x3f80,calls=counts)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
