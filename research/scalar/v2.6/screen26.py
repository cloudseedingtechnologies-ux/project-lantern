"""Add an optional, metered necessary condition to v2.6 joint. No new ROM."""
import ast,types,copy
import reader26 as r
from engine import meter,need
from ref26 import Ref
# The input box has one mass and four numerator intervals.
SOURCE="""
def screened(box):
    spread=False
    for l,h in box[1:]:
        w=h-l
        if w*9<abs(l+h):
            return original_gate(box)
        if w!=0:spread=True
    if spread:
        return (),False
    return original_gate(box)
"""
node=ast.parse(SOURCE)
node.body[0]=meter.Instrument().visit(node.body[0])
C=compile(ast.fix_missing_locations(node),'screen-ops','exec')
def prepare(met):
    f=r.function(met)
    f.original_gate=f.compact
    exec(C,f.__dict__)
    f.compact=f.screened
    return f
# Same reader, with only the gate binding changed. Never alter the other arms.
read=types.FunctionType(r.read_checked.__code__,dict(vars(r),function=prepare),'screen',r.read_checked.__defaults__)
def audit(z,ref,q,rom):
    # This code and reconstruction run AFTER the clock and meter have stopped.
    # Unproposed vectors are never used by the caller. Independently test the
    # squared bound, then audit hypothetical ordinary gate decisions as well.
    replay=copy.deepcopy(z);count=0
    for t in replay['trace']:
        if not t['words'] and t['box'][0][0]>0:
            vec=t['box'][1:]
            gap=sum((h-l)**2 for l,h in vec)
            total=2*sum(h*h+l*l for l,h in vec)
            need(not t['ok'] and 100*gap>total,'screen overreach')
            t['words'],ok=meter.Meter(24576,rom).fn.gate(t['box'])
            need(not ok,'gate disagrees with screen')
            count+=1
    return ref.check(q,replay),count

