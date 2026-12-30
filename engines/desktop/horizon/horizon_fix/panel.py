"""Input adapter. The sealed programs receive only wires, declared lengths and signed requests."""
from pathlib import Path
import sys,runpy,struct,lzma,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import runpy
from types import SimpleNamespace
pin=SimpleNamespace(**runpy.run_path(str(D.parent/'horizon10/pin.py')))
from grade import old,need,grade,sha,fmt,get
from assay import wire6
def panel(name,seed):
    far=name=='main'
    key,count,h=('far_hold',24,64) if far else ('direction_draw',42,8)
    f=pin.R/key/'deliver'/'generate.py'
    module=runpy.run_path(str(f))
    seen=set()
    for uid,family,rows,qs in module['cases'](bytes.fromhex(seed)):
        raw=old.pack(rows)
        need(sha(raw)not in seen and len(qs)==len(set(qs))==h,'identity')
        seen.add(sha(raw))
        yield uid,name,uid,family,raw,[(a,b,None)for a,b in qs],None
    need(len(seen)==count,'panel length')
def compare(name,seed,out,ref,proof=None):
    doc=get(ref)
    need(doc['seed']==seed,'draw')
    far=name=='main'
    if far:
        w=get(proof)
        need(w['seed']==seed and w['generate_sha256']==doc['generate_sha256']==pin.FGEN,'generator')
        need(doc['format']=='far-hold-v1'and len(w['entries'])==24 and len(doc['rows'])==1536,'coverage')
    else:
        need(doc['algorithm']=='direction-panel-v1'and len(doc['records'])==42,'coverage')
    count=0
    with lzma.open(out/'ledger.jsonl.xz','rt')as log:
        for i,(uid,_,_,family,raw,qs,_)in enumerate(panel(name,seed)):
            sizes=len(set(x[:2]for x in old.unpack(raw)))
            if far:
                index=w['entries'][i]
                qh=sha(b''.join(struct.pack('<2b',a,b)for a,b,_ in qs))
                need(index==dict(name=uid,wire=sha(raw),queries=qh,raw=sha(wire6(old.unpack(raw)))),'wire')
            else:
                h=doc['records'][i]
                need((h['id'],h['family'],h['raw'],h['sites'])==(uid,family,sha(raw),sizes),'physical')
                marks={(x['a'],x['b']):x for x in h['annotated']}
            for a,b,_ in qs:
                k=json.loads(next(log))
                need(k['id']==uid and k['q']==[a,b],'address')
                if far:
                    v=doc['rows'][count]
                    need((v['a'],v['b'],v['j'],v['name'],v['family'],v['raw'],v['zero'],v['ties'])==
                        (a,b,sizes,uid,family,index['raw'],k['zeros'],k['ties']),'detail')
                else:
                    if (a,b)not in marks:continue
                    v=marks.pop((a,b))
                need((k['truth'],k['nearest'])==(v['verdict'],fmt(v['words'if far else'nearest'])),'signed truth')
                count+=1
            if not far:need(not marks,'targets')
        need(not log.read() and count==(1536 if far else 96),'extra evidence')
    print('PASS independent',name,count)
if __name__=='__main__':
    name=sys.argv[1]
    seed=pin.check()[('main','direction').index(name)]
    out=Path(sys.argv[2])
    grade(panel(name,seed),out)
    compare(name,seed,out,*map(Path,sys.argv[3:]))
