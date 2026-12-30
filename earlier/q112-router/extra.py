"""Additional post-matrix checks. Nine nonzero V entries. One maximum, separated logit levels."""
from pathlib import Path
from cases import *
from reference import bounds,check_verdict
def inputs(n,p,power):
    data=bytearray(struct.pack('<2I14i',0x57313431,1,n,4,p,1,4,0,1,1,1,1,1,0,0,0)+bytes(p*4)+struct.pack('<6d',.1,1.,4.,0.,1.5,.035))
    need(n-p*128>=13,'need 9 hot tail rows')
    k=bytearray((struct.pack('<f',-2.**(-power))+bytes(252))*n)
    v=bytearray(256*n)
    for i in range(9):
        struct.pack_into('<f',k,256*(n-9+i),-i/16)
        struct.pack_into('<f',v,256*(n-9+i),(-1)**i*math.comb(8,i)/128)
    return b''.join([data,k,v,struct.pack('<f',1),bytes(252)])
EXTRA=[(32804,256,9),(32804,256,10),(35000,273,4)]
def test(exe,out):
    import tempfile
    out=Path(out)
    out.mkdir(exist_ok=False,parents=True)
    with tempfile.TemporaryDirectory() as td:
        req=Path(td)/'in'
        for n,p,b in EXTRA:
            raw=inputs(n,p,b)
            req.write_bytes(raw)
            dst=out/('extra_%d_%d.bin'%(n,b))
            subprocess.run([str(Path(exe).resolve()),'--eval-batch-v72',str(req),str(dst)],check=True)
def report(folder):
    folder=Path(folder)
    items=[]
    for n,p,b in EXTRA:
        binary=inputs(n,p,b)
        ref=next(bounds(binary))
        lo,hi=ref['target'];m0,m1=ref['mass']
        need(lo>0,'reference sign')
        capture=(folder/('extra_%d_%d.bin'%(n,b))).read_bytes()
        row=parse(capture,dict(p=p,gaps=[0]))['heads'][0]
        items.append(dict(n=n,p=p,background='-1/'+str(1<<b),mass=float((m0+m1)/2),target=float((lo+hi)/2),
            y_lo=str(lo),y_hi=str(hi),captured=row,verdict=check_verdict(row['z'],lo,hi),
            input_sha256=sha(binary),output_sha256=sha(capture)))
    return items
if __name__=='__main__':
    import sys
    test(sys.argv[1],sys.argv[2])
    results=report(sys.argv[2])
    for r in results:print(r['n'],r['background'],r['mass'],r['target'],r['captured']['status'],r['captured']['z'],r['verdict'])
    (Path(sys.argv[2])/'extra.json').write_text(json.dumps(results,indent=2)+'\n')
