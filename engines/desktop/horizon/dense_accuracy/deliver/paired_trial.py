"""PairedSign as a replacement for the extra Horner layer on the same fixtures."""
from pathlib import Path
import sys,json
from types import SimpleNamespace,FunctionType
sys.path.insert(0,str(Path(__file__).resolve().parent))
import challenge,paired_sign,extra,controls,wide,facet_horner
def trial(d,mid,skew):
    f=challenge.trial
    z=FunctionType(f.__code__,dict(f.__globals__,facet_horner=paired_sign))(d,mid,skew)
    for name in ('packets','summary','events'):
        z[name]['PairedSign']=z[name].pop('Horner')
    return z
def main():
    if sys.argv[1]=='controls':
        ctor={'Wide':wide.make,'Horner':facet_horner.prepare,'PairedSign':paired_sign.prepare}
        print(json.dumps(controls.run(ctor[sys.argv[2]]),sort_keys=True,indent=2))
    elif sys.argv[1]=='challenge':
        z=[trial(d,d<70,6)for d in (59,60,83,84)]
        print(json.dumps(z,sort_keys=True,indent=2))
    else:extra.run('PairedSign',paired_sign.prepare)
if __name__=='__main__':main()
