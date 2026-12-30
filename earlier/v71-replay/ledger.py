"""Refresh Carbon W141 ledger independently using actual evaluation through 403. No import of receipt or old verifier."""
import ast,base64,lzma,subprocess,struct,hashlib,sys,json,tempfile
from pathlib import Path
import numpy as np
def pin(p,sha):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise RuntimeError(str(p))
    return p
def sets(archive,held):
    arch=[]
    with np.load(pin(archive,"d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647"),allow_pickle=False) as s:
        bf=lambda a:(a.astype('<u4')<<16).view('<f4')
        for i in range(18):
            arch.append((str(s[f'l{i}']),bf(s[f'k{i}']),bf(s[f'v{i}']),s[f'q{i}'].astype('<f4')))
    tree=ast.parse(pin(held,'325163b158856961d62cab0d0f1860569626ad348eda6899da43ee6c169bdd07').read_bytes())
    key=next(k for k in tree.body if isinstance(k,ast.Assign) and getattr(k.targets[0],'id','')=='EMBEDDED_UNSEEN_FIXTURES_B85')
    raw=lzma.decompress(base64.b85decode(ast.literal_eval(key.value).strip()))
    other=[]
    n=int.from_bytes(raw[:4],'little')
    off=4
    for _ in range(n):
        l=int.from_bytes(raw[off:off+2],'little'); off+=2
        name=raw[off:off+l].decode(); off+=l
        _,h,p,t=struct.unpack_from('<4i',raw,off);off+=16
        k,v=bf(np.frombuffer(raw,'<u2',2*t*64,off).reshape(2,t,64));off+=4*t*64
        q=np.frombuffer(raw,'<f4',h*64,off).reshape(h,64);off+=h*64*4
        other.append((name,k,v,q))
    if off!=len(raw) or len(other)!=4:raise RuntimeError
    return arch,other
def run(exe,groups,arm=6,sc=0,hints=None):
    jobs=[(g,t) for g in groups for t in (.05,.1,.15)]
    pol=10 if arm in (1,8) else 4
    gram=[0,0,0,0,0,1,1,2,2][arm]
    flags=[pol,gram,int(arm>=2),int(arm>=3),int(bool(gram)),int(arm in (4,6,7,8)),int(arm>=2),0,0,int(hints is not None)]
    out=[]
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'input.bin'; dest=Path(td)/'result.bin'
        with f.open('xb') as fd:
            fd.write(struct.pack('<2I',0x57313431,len(jobs)))
            for j,((name,k,v,q),tau) in enumerate(jobs):
                hint=hints[j] if hints is not None else [0]*4
                fd.write(struct.pack('<18i6d',len(k),4,4,len(q),*flags,*hint,tau,1.,4.,0.,1.5,.035))
                for a in (k,np.ldexp(v,sc),q):fd.write(a.astype('<f4').tobytes())
        subprocess.run([exe,'--eval-batch-bin',f,dest],check=True)
        with dest.open('rb') as fd:
            if struct.unpack('<2I',fd.read(8))!=(0x5637314F,len(jobs)):raise RuntimeError
            for j,((name,k,v,q),tau) in enumerate(jobs):
                row=struct.unpack('<20i8Q4i',fd.read(160))
                if row[0]!=1 or row[19]!=len(q) or row[18]!=4:raise ValueError((name,tau,row))
                z=np.frombuffer(fd.read(8*64*len(q)),'<f8').reshape(len(q),64)
                scores=q.astype(np.longdouble)@k.astype(np.longdouble).T
                w=np.exp(scores-scores.max(axis=1,keepdims=True))
                y=(w/w.sum(axis=1,keepdims=True))@np.ldexp(v.astype(np.longdouble),sc)
                errs=[float(np.sqrt(((a-b)**2).sum()/(b*b).sum())) for a,b in zip(z,y)]
                if not np.isfinite(errs).all():raise ValueError('non-finite')
                out.append(dict(label=name,tau=tau,levels=row[28:32],passes=row[5],rescue=row[6],paired=row[9],full=row[11],cold=row[12],dense=row[14],densecold=row[15],denseV=row[16],wire=row[25],calls=row[7],errors=errs))
            if fd.read(1):raise RuntimeError
    return out
def summary(rows):
    a={k:sum(x[k] for x in rows) for k in ['wire','paired','full','cold','dense','densecold','denseV','passes','rescue','calls']}
    a.update(n=len(rows),maxerr=max(max(x['errors']) for x in rows),violations=sum(max(x['errors'])>x['tau'] for x in rows))
    return a
if __name__=='__main__':
    exe,archive,held,target=sys.argv[1:5]
    arch,other=sets(Path(archive),Path(held))
    target=Path(target);target.mkdir(exist_ok=True)
    def save(key,rows):
        print(key,summary(rows),flush=True)
        (target/(key+'.json')).write_text(json.dumps(dict(summary=summary(rows),rows=rows),indent=2)+'\n')
    for arg in sys.argv[5:]:
        if arg=='hint':
            base=run(exe,arch[6::2],8)
            save('prev',base)
            save('next',run(exe,arch[7::2],8))
            save('hint',run(exe,arch[7::2],8,hints=[r['levels'] for r in base]))
        elif arg.startswith('sc'):
            save(arg,run(exe,arch,7,int(arg[2:])))
        else:
            for label,gr in [('unseen',other),('archive',arch)]:
                save(label+arg,run(exe,gr,int(arg)))
