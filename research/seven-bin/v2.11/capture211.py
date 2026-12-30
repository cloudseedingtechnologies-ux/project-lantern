"""One candidate per arm. Replayable commitments to all proposals."""
from pathlib import Path
import sys,lzma,json,csv
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import reader211 as alg
from capture210 import p,require,sha,code,pack,unpack,Log,data,canonical,roms,oldids,measure
import zoomcap
import cofactor
def check(*more):
    for file in ('FREEZE','PLAN','LOCK','v210/SHA256SUMS',*more):
        f=base/file
        for line in f.read_text().splitlines():
            h,n=line.split('  ',1)
            require(sha((f.parent/n).read_bytes())==h,n)
    require(cofactor.__file__==str(base/'v210/cofactor.py') and alg.cofactor is cofactor.cofactor,'frozen')
def new(bank,t,rom):
    main=Log();extra=Log()
    mods=[alg,cofactor,sys.modules['reader210']]
    p.divmod=main
    for m in mods:m.divmod=extra
    try:w,*rest=alg.run(bank,t,rom)
    finally:
        del p.divmod
        for m in mods:del m.divmod
    require(len(main.events)==64 and not extra.events,'divisions')
    return [pack(w),*rest,main.record(),extra.record()]
def past():
    for i,path in enumerate(('run1','confirm','zoom3'),1):
        with lzma.open(base/'v210/evidence'/(path+'-input.jsonl.xz'),'rt')as f:
            for line in f:
                k,h,fam,label,t,r,_=json.loads(line)
                yield i,k,h,fam,label,t,r
def historical(out):
    check();rom=roms()['wide']
    with lzma.open(base/'v210/evidence/confirmation_details.csv.xz','rt')as src, (out/'old.csv').open('x')as dst:
        old=(row for row in csv.DictReader(src)if row['arm']=='zoom')
        w=csv.writer(dst,lineterminator='\n')
        w.writerow('draw id label tick truth previous dyadic cofactor tangent nearest_proved agrees square cf tan divs'.split())
        for (i,key,token,fam,label,t,r),m in zip(past(),old,strict=True):
            bank,d,n=data(r,t)
            require(sha(canonical(t,r))==key==m['id'] and sha(code([abs(t),d,n]))==token,'previous')
            z,v,nr,l,h,flip,pick,sq,active,cf,tan,x,b,main,extra=new(bank,t,rom)
            ok=z==m['nearest_hex'];y=int(m['feasible'])
            require((not nr or ok)and all(u=='HOLD' or nr and ((u=='YES')==y)for u in v),'old error')
            w.writerow([i,key,label,t,y,m['strict'],*v,nr,int(ok),sq,cf,tan,main[0]+extra[0]])
    print('historical completed',flush=True)
def capture(out):
    import cases211
    check('PRESEED','DRAW')
    require(Path(cases211.__file__)==base/'cases211.py','generator')
    seed=bytes.fromhex((base/'SEED').read_text().strip());rom=roms()['wide']
    history=oldids();prior=set()
    for i,k,h,*_ in past():history.add(k);prior.add(h)
    seen=set();banks=set()
    with (out/'input.jsonl').open('xb')as f,(out/'raw.jsonl').open('xb')as g:
        for fam,label,t,r in cases211.cases(seed):
            bank,d,n=data(r,t);key=sha(canonical(t,r));token=sha(code([abs(t),d,n]))
            seen.add(key);banks.add(token)
            f.write(code([key,token,fam,label,t,r,int(key in history),int(token in prior)])+b'\n')
            wide=measure('wide',bank,t,rom)
            zoom=zoomcap.zoom(bank,t,rom)
            result=new(bank,t,rom)
            g.write(code([key,wide,zoom,result])+b'\n')
    with (out/'RAW').open('x')as f:
        for n in ['input.jsonl','raw.jsonl']:print(sha((out/n).read_bytes()),' '+n,file=f)
    print(len(seen),len(banks),len(seen&history),len(banks&prior),flush=True)
if __name__=='__main__':
    (historical if sys.argv[1]=='past' else capture)(Path(sys.argv[2]).resolve())
