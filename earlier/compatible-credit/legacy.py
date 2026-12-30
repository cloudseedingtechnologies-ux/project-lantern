"""Run the original pinned v1.2 screen in an ephemeral extraction.
Counters are passive and include simultaneous prior and pending dictionaries."""
from pathlib import Path
import tempfile,runpy
from collections import Counter
from contextlib import contextmanager
B=runpy.run_path(str(Path(__file__).with_name('baseline.py')))
@contextmanager
def pinned():
    with tempfile.TemporaryDirectory(prefix='six-legacy-') as td:
        for k,v in B['verify']().items():(Path(td)/k).write_bytes(v)
        ss=runpy.run_path(str(Path(td)/'screen.py'))
        M=ss['M'];Q=ss['Q'];st=Counter()
        # Instrument in-memory copies only. Keep legacy outputs fixed.
        old=M['updates'];g=M['gram'];co=Q['compress'];dot=M['dot']
        import sys
        def count(x,y):st['gram']+=1;return dot(x,y)
        M['scores'].__globals__['dot']=count
        Q['projected'].__globals__['dot']=count
        def upd(out,k,x,cap):
            ctx=sys._getframe(1).f_locals
            prior=ctx.get('cur',ctx.get('layer',{}))
            st['steps']+=1;st['generated']+=int(k not in out)
            old(out,k,x,cap)
            st['peak']=max(st['peak'],len(prior)+len(out)+st['saved'])
            st['retained']=max(st['retained'],len(prior))
        M['updates']=upd;M['scores'].__globals__['updates']=upd
        def compress(layer,cap,info):
            prev=sys._getframe(1).f_locals['cur']
            out=co(layer,cap,info)
            if out is not layer:st['peak']=max(st['peak'],len(prev)+len(layer)+len(out))
            st['charges']=info['norm_terms'];return out
        Q['projected'].__globals__['compress']=compress
        def observe(p,D,b):
            st.clear()
            ok,reason,z,steps=ss['screen'](p['v'],D,p['U'],p['c'],b,2)
            # Peak is the counted record high water or lower bound (surviving
            # scalar dictionaries and Python temporaries can add to it).
            st['failed_cap']=int(reason in ('credit_cap','budget'))
            return z,dict(st)
        yield observe
