"""Optional exact key table, capped at 64 auxiliary bytes. Use on synthetic JSON only."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'limits')]
import lantern as L
import dictionary as D

def certify(doc,provided=None):
    rs,qs=L.inputs(doc)
    st,meta=L.seal(rs,L.coeffs(ROOT/'sources'))
    packet=D.seal(rs,st)
    initial=dict(schema='lantern-key-totals-1',input_sha256=L.phash(doc),state=meta,packet=packet.hex(),
                 extended_seal=L.phash([meta['seal'],'key-totals-64',packet.hex()]),contract=[10,200])
    if provided is not None:
        L.need(type(provided) is dict and set(provided)==set(initial)|{'primary','evidence','final'},'fields')
        L.need(L.canonical(initial)==L.canonical({k:provided[k] for k in initial}),'input or added record mismatch')
        L.need(type(provided['evidence']) is list,'evidence')
    prior,records=L.ask(st,meta,qs,provided['evidence'] if provided is not None else None)
    final=[]
    for q,r in zip(qs,prior,strict=True):
        method,words=D.answer(st,q,r,packet)
        L.need((words is None)==(method=='HOLD') and (r['hex'] is None or r['hex']==words),'decision')
        final.append(dict(key=q[0],method=method,hex=words))
    obj=dict(initial,primary=prior,evidence=records,final=final)
    if provided is not None:L.need(L.canonical(obj)==L.canonical(provided),'proof or words changed')
    return obj
def summary(obj):
    n=len(obj['primary'])
    before=sum(t['hex'] is None for t in obj['primary'])
    held=sum(t['hex'] is None for t in obj['final'])
    return dict(status='verified' if not held else 'contains HOLD',queries=n,primary_holds=before,
        recovered=before-held,holds=held,extra_bytes=len(obj['packet'])//2,normalized_sha256=L.phash(obj))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    if sys.argv[1:]==['demo']:
        for name in ('recovered','withheld'):
            path=ROOT/'integration'
            receipt=certify(L.parse(path/(name+'_input.json')),L.parse(path/(name+'_proof.json')))
            print(L.json.dumps(summary(receipt),sort_keys=True))
    else:
        if len(sys.argv)!=4 or sys.argv[1] not in ('check','propose'):
            raise SystemExit('rescue.py demo | propose INPUT NEW_PROOF | check INPUT PROOF')
        x,y=map(Path,sys.argv[2:])
        doc=L.parse(x)
        if sys.argv[1]=='propose':
            L.need(not y.exists() and not y.is_symlink(),'use a new file')
            obj=certify(doc)
            certify(doc,L.json.loads(L.canonical(obj)))
            L.dump(y,obj)
        print(L.json.dumps(summary(certify(doc,L.parse(y))),sort_keys=True))
