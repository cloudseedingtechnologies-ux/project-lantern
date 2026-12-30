"""Optional synthetic-only 128-column receiver. Includes all tested fit records."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'live'))
import guarded as live
from guarded import L,need
def make(doc,ref=None):
    rs,qs=L.inputs(doc)
    st,m=L.seal(rs,L.coeffs(ROOT/'sources'))
    hdr=dict(version='Lantern-live-128-1',input_sha256=L.phash(doc),state=m,limit=128,contract=[10,200],synthetic=True)
    if ref is None:traces,_=live.generate(st,m,qs)
    else:
        need(type(ref) is dict and set(ref)==set(hdr)|{'proofs','answers','costs'},'proof fields')
        need(L.canonical(hdr)==L.canonical({k:ref[k] for k in hdr}),'input binding')
        traces=ref['proofs']
    out,s,cost=live.check(st,m,qs,traces)
    obj=dict(hdr,proofs=traces,answers=out,costs=cost)
    if ref is not None:need(L.canonical(obj)==L.canonical(ref),'altered result')
    return obj
def run():
    if sys.argv[1:]==['demo']:a,b=ROOT/'live/input.json',ROOT/'live/proof.json'
    else:
        if len(sys.argv)!=4 or sys.argv[1] not in ('check','propose'):
            raise SystemExit('compact128.py demo | check INPUT PROOF | propose INPUT NEW_PROOF')
        a,b=map(Path,sys.argv[2:])
    d=L.parse(a)
    if sys.argv[1]=='propose':
        need(not b.exists() and not b.is_symlink(),'fresh proof file')
        c=make(d);make(d,L.json.loads(L.canonical(c)));L.dump(b,c)
    t=make(d,L.parse(b));out=t['answers']
    result=dict(retained=sum(r['method']=='old' for r in out),withheld=sum(r['hex'] is None for r in out),
        replaced=sum(r['method'] not in ('HOLD','old') for r in out),
        max_selected=max(r['terms'] for r in out),attempted=sum(r['attempted'] for r in t['costs']),
        normalized_sha256=L.phash(t))
    print(L.json.dumps(result,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    run()
