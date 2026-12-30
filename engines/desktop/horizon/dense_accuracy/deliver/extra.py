"""Run a post-study variant through the unchanged independent physical checks."""
from pathlib import Path
import sys
from types import FunctionType,SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study,wide

def run(policy,prepare):
    def selected(raw,mode):
        study.check(mode=='Facet','alternate')
        return prepare(raw)
    f=study.panel
    g=FunctionType(f.__code__,dict(f.__globals__,facet=SimpleNamespace(prepare=selected,hy=study.facet.hy,pin=study.facet.pin)))
    main=study.main
    def panel(src,mode,emit):return g(src,mode,emit)
    print_method=print
    def capture(payload,**kw):
        receipt=study.json.loads(payload)
        receipt['mode']=policy
        print_method(study.json.dumps(receipt,sort_keys=True,indent=2),**kw)
    return FunctionType(main.__code__,dict(main.__globals__,panel=panel,print=capture))()

if __name__=='__main__':
    policy=sys.argv.pop(1)
    if policy=='Wide':run(policy,wide.make)
    elif policy=='Horner':
        import facet_horner
        run(policy,facet_horner.prepare)
    else:raise ValueError('policy')
