"""One draw. Bind every issued reference to both ordered original encodings."""
import sys,runpy
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from freeze import check,GEN,ROOT,need
from assay import get,wire6,sha,score
def fresh(ext,doc):
    seed=check()
    need(doc['format']=='orbit-panel-v1'and doc['extensions']==ext and doc['generate_sha256']==GEN and doc['seed']==seed,'draw')
    src=runpy.run_path(str(ROOT/'orbit_panel/generate.py'))
    f=src['extensions' if ext else 'cases']
    raw=doc['rows']
    need(len(raw)==(4 if ext else 32)*32,'length')
    total=0
    for i,(name,family,rows,qs)in enumerate(f(bytes.fromhex(seed))):
        hh=sha(wire6(rows))
        j=len(set(v[:2]for v in rows))
        need(len(qs)==len(set(qs))==32 and (j>257)==ext,'domain')
        expected=raw[i*32:i*32+32]
        for e,(a,b)in zip(expected,qs,strict=True):
            need((name,family,hh,a,b,j)==tuple(e[k]for k in ('name','family','raw','a','b','j')),'identity')
        yield name,'extension'if ext else 'fresh',name,family,rows,qs,expected,None,None
        total+=32
    need(total==len(raw),'exhaustion')
if __name__=='__main__':
    refs=get(Path(sys.argv[1]))
    score(fresh(refs['extensions'],refs),Path(sys.argv[2]),True)
