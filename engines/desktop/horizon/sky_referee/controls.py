"""Small checks against explicit expected outcomes, with deliberate wrong claims."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v

def require_failure(code, action):
    try:
        action()
    except ValueError as exc:
        v.need(exc.args==(code,), ('wrong rejection',exc.args))
    else:
        raise ValueError(('silent acceptance',code))

x=[(10,10)]+[(0,0)]*3
near=[10,0,0,0]
d=(1,1)
def claim(w='000a 0000 0000 0000',y='YES',risk=0,mask=0):
    return dict(w=w,y=y,risk=risk,cert=int(y=='YES' and risk==0),miss=int(bool(mask)),sign=0,mismatch=mask)
def run(*args,**kw):
    return v.compare(claim(*args,**kw),x,d,near,True)

v.need(run()['exact_signed']==1,'exact')
v.need(run('0009 0000 0000 0000',risk=1,mask=1)['miss']==1,'10% inclusive')
v.need(v.pass10([(0,0)]*4,d,[0]*4),'zero')
v.need(not v.pass10([(0,0)]*4,d,[0,1,0,0]),'nonzero at zero')
v.need(v.nearest((-1,-1),(4,4),{},0)==(0x8000,False,False),'signed zero')
# An exact physical tie between 3f00 and 3f01, at 257/512.
v.need(v.nearest((257<<126,257<<126),(4,4),{0:[4,257]},0)==(0x3f00,True,False),'tie')
require_failure('false delivery',lambda:run('0008 0000 0000 0000',risk=1,mask=1))
require_failure('false impossibility',lambda:run('','IMPOSSIBLE'))
require_failure('unflagged disagreement',lambda:run('0009 0000 0000 0000',mask=1))
require_failure('words',lambda:run('000a 0000 0000'))
require_failure('nonfinite',lambda:run('7f80 0000 0000 0000'))
print('Six positive checks and five deliberate errors passed.')
