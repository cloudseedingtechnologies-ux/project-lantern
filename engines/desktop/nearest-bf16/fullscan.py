"""Offline entry point for the full-information scan. No SciPy or NumPy.
python3 -IBS fullscan.py BASE resident INPUT.json NEW_RESULT.json
python3 -IBS fullscan.py BASE check INPUT.json RESULT.json
Instead of resident, use weighted, ordinary, or direct. See README.md for the access model.
"""
import json,os,sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import need,put
import reuse

def answer(doc,method,tables):
    need(method in reuse.METHODS,'unrecognized scan')
    L=reuse.L
    rows,qs=L.inputs(doc)
    st=reuse.state(rows,method,tables)
    result=[]
    for key,old,prior,out in st.ask(qs):
        tag='HOLD' if out is None else 'kept' if out==old else 'replaced'
        need(tag=='HOLD' or (tag=='kept' and prior=='PASS') or
             (tag=='replaced' and prior=='MISS'),'action mismatch')
        result.append(dict(slot=key[3],original=prior,old_hex=old,action=tag,hex=out))
    need(len(result)==len(qs),'coverage')
    return dict(protocol='Lantern-full-scan-1',synthetic=True,method=method,
        input_sha256=L.phash(doc),pairs=st.p,rows=len(rows),results=result)
def check(doc,supplied,tables):
    L=reuse.L
    need(type(supplied)==dict,'result layout')
    got=answer(doc,supplied.get('method'),tables)
    need(L.canonical(got)==L.canonical(supplied),'changed answer or input')
    if got['method']!='direct':
        # Verify the full-information contraction without using the compressed representation.
        direct=answer(doc,'direct',tables)
        need(got['results']==direct['results'],'direct mismatch')
    return dict(input_sha256=got['input_sha256'],pairs=got['pairs'],method=got['method'],
                actions=Counter(r['action'] for r in got['results']))
def main(base,op,source,dest):
    poly=reuse.init(base);L=reuse.L
    tables=reuse.F.Tables(poly)
    doc=L.parse(source)
    if op!='check':
        need(not dest.resolve().is_relative_to(base),'base must stay unchanged')
        put(dest,answer(doc,op,tables))
    result=check(doc,L.parse(dest),tables)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit(__doc__)
    os.umask(0o077)
    main(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))
