"""CPU capture from a fixed new source. The compiler sees the pinned full wire reader.
All numerical branches run on all inputs. No fixture names or grades enter the engine.
"""
from pathlib import Path
import sys,hashlib,json,zlib,struct,subprocess,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import packwire
def check(ok,reason):
    if not ok:raise ValueError(reason)
def digest(data):return hashlib.sha256(data).hexdigest()
def dump(d):return (json.dumps(d,sort_keys=True,indent=2)+'\n').encode()
def write(p,b):
    with p.open('xb') as f:f.write(b)
def extra_streams(samples):
    framed=[];stored=[]
    for raw in samples:
        frame=packwire.frame(raw)
        framed.append(raw[:128]+struct.pack('<I',len(frame))+frame)
        stored.append(raw)
    count=struct.pack('<I',len(stored))
    return count+b''.join(stored),count+b''.join(framed)
def variants(rows):
    # Two guard inputs. Split one otherwise exact tie by a single BF16
    # quantum on a low coordinate, well below ordinary dot-product resolution.
    tests=[]
    for i in (1,4):
        raw=bytearray(rows[i])
        words=struct.unpack('<16960H',raw)
        j=next(k for k in range(132) if words[64*(k+1)+31]==0 and words[64*(133+k)]==((127+(95 if i==1 else 90))<<7))
        struct.pack_into('<H',raw,2*(64*(j+1)+31),1)
        tests.append(bytes(raw))
    return tests
def setup(parent,inputs):
    sys.path.insert(1,str(parent))
    import stress,stream
    rows=[s[1] for s in stress.samples()]
    stored,framed=extra_streams(rows)
    split=variants(rows)
    check(digest(stored)=='b3dcbc954d4535418ba2a826b568cd75db174e5e95e3f936dd3ab0741d5ff1df','frozen inputs')
    return dict(grid=stream.wire_input(inputs),stored=stored,framed=framed,split=struct.pack('<I',len(split))+b''.join(split))
def source(parent):
    return {n:digest(path.read_bytes()) for n,path in [('engine.cpp',HERE/'engine.cpp'),('wire.hpp',parent/'wire.hpp'),
              ('native.py',HERE/'native.py'),('packwire.py',HERE/'packwire.py'),('stress.py',parent/'stress.py'),('stream.py',parent/'stream.py')]}
def run(parent,inputs,out,save):
    data=setup(parent,inputs)
    oldmain=zlib.decompress((parent/'results/capture.zlib').read_bytes())
    builds={'O3':['-O3'],'O0':['-O0'],'ubsan':['-O1','-fsanitize=undefined','-fno-sanitize-recover=undefined']}
    std=['-std=c++23','-Wall','-Wextra','-Werror','-fno-fast-math','-ffp-contract=off']
    cmd=lambda a:subprocess.check_output(a,text=True).splitlines()[0]
    version=cmd(['g++','--version'])
    receipt=dict(source=source(parent),stdin={k:digest(v) for k,v in data.items()},toolchain=version,flags=std,options=builds,
            scales=[0,4,5],frame=packwire.PROFILE,parent_grid_sha256=digest(oldmain),builds={})
    check(receipt['parent_grid_sha256']=='bdf1f809135509efdba78fa204d121864ceb9ff1d8e0a412b4fb96f3dcb30231','baseline grid')
    out.mkdir(mode=0o700)
    write(out/'preflight.json',dump(receipt))
    if save:save.mkdir(mode=0o700,exist_ok=True)
    else:
        saved=json.loads((HERE/'results/build.json').read_bytes())
        for k in ('source','stdin','flags','options','frame','scales','parent_grid_sha256'):check(saved[k]==receipt[k],k)
    observed={}
    for build,options in builds.items():
        exe=out/build
        subprocess.run(['g++',*std,*options,'-I',str(parent),str(HERE/'engine.cpp'),'-lgmpxx','-lgmp','-o',str(exe)],check=True)
        runs={}
        for kind,payload in data.items():
            for extra in ([0,5] if kind in ('grid','split') else [0,4,5]):
                args=[str(exe)]+(['--stored-tests'] if kind in ('stored','split') else [])+(['--extra='+str(extra)] if extra else [])
                packet=subprocess.check_output(args,input=payload,env={'LC_ALL':'C'},cwd=out,timeout=180)
                key=kind+'-'+str(extra)
                runs[key]=dict(bytes=len(packet),sha256=digest(packet))
                if kind=='grid':
                    check(packet==oldmain,'changed on rc1 grid: '+build+' '+key)
                else:
                    slot='split' if kind=='split' else 'fine' if extra==5 else 'strict'
                    check(observed.setdefault(slot,packet)==packet,'profile or input disagreement: '+key)
                if not save:check(runs[key]==saved['builds'][build]['runs'][key],'new output: '+key)
        receipt['builds'][build]={'exe':digest(exe.read_bytes()),'runs':runs}
        check(source(parent)==receipt['source'],'source changed')
        print(build,'complete, 3708 main calls identical in each profile, both routes matched',flush=True)
    for k,b in observed.items():
        if save:write(save/(k+'.zlib'),zlib.compress(b,9))
        else:check(b==zlib.decompress((HERE/'results'/(k+'.zlib')).read_bytes()),'rebuild '+k)
    if save:
        write(save/'build.json',dump(receipt))
        write(save/'preflight.json',(out/'preflight.json').read_bytes())
    write(out/'build.json',dump(receipt))
if __name__=='__main__':
    p,i,o=map(lambda x:Path(x).resolve(),sys.argv[1:4])
    run(p,i,o,HERE/'results' if sys.argv[4:]==['--record'] else None)
