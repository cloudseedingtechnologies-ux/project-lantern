"""Third-draw intervention. Keep the same guard, use more low bits when |T|<=2^34."""
import sys
from types import ModuleType,FunctionType
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import split210 as base
# Offline specialization. Exactly the same arithmetic with different constants.
def specialize():
    q=ModuleType('tiny22')
    for k in ('CUT','GATE','square','p','wide','require'):setattr(q,k,getattr(base,k))
    q.K,q.G,q.B=22,2448,280
    q.weights=FunctionType(base.weights.__code__,vars(q))
    # The translation exponent must change with G as well. Both G are even.
    q.split=FunctionType(base.split.__code__,vars(q))
    return q
tiny=specialize()
def route(t):
    return tiny if 0<abs(t)<=1<<34 else base
