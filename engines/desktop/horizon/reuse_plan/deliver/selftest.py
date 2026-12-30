"""Selector edge cases and conservative early rejection proof checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from selector import PROBE,admit,early,counted,prefix
def fail(fn,*args):
    try:fn(*args)
    except ValueError:return 1
    raise AssertionError('accepted invalid datum')
def controls():
    assert admit(100,4,100,544)
    assert not admit(280,4,280,544)
    assert not admit(559,4,1,1)
    assert not admit(382,4,382,1)
    assert admit(381,4,381,1)
    assert admit(130,1,130,544,544*129)
    assert not admit(130,1,130,544,544*129-1)
    neg=sum(fail(admit,100,1,100,h)for h in (0,545,True,None,1.0,-1))
    neg+=fail(prefix,b'')
    for bias in (257,511):
        neg+=fail(prefix,bias.to_bytes(7,'little')*PROBE)
        neg+=fail(prefix,(bias<<9).to_bytes(7,'little')*PROBE)
    assert neg==11
    for dx,dy in ((1,1),(1,257),(257,1),(256,257),(257,256),(257,257),(64,64)):
        rows=[(i%dx-128,(i//dx)%dy-128,0,0,0,0)for i in range(PROBE)]
        raw=b''.join(((a+128)+((b+128)<<9)).to_bytes(7,'little')for a,b,*_ in rows)
        m,g=counted(rows)
        assert prefix(raw)==(len(g),m)
    a=b=0
    for h in range(1,545):
        for m in (1,2,12,47,129,245,257):
            for j in {m, min(PROBE,m+1),min(PROBE,m+121),PROBE}:
                if not early(j,m,h):continue
                a+=1
                for q in {m,257,(m+257)//2}:
                    for n in {j+q-m,min(j+q-m+53,2048),2048}:
                        b+=1
                        assert not admit(n,q,1,h)
    print('PASS',neg,'invalid controls,',a,'rejection examples,',b,'ineligible completions')
if __name__=='__main__':
    if not __debug__:raise ValueError('disable optimization')
    controls()
