"""Fixed-format candidate capture. This module does not read any labels."""
from pathlib import Path
import struct,csv,hashlib,subprocess,sys,json,io,zlib
MODES=('FP64','FP32','BF16')
HERE=Path(__file__).resolve().parent
INPUTS={'inputs.dat':'28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167',
 'wire.bin':'68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd',
 'fixtures.csv':'73257108f5f9b2982a3610de533549f0c2cba72197508128d7622fe48060d6a0'}
def check(ok,name):
    if not ok:raise ValueError(name)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(a):return json.dumps(a,sort_keys=True,separators=(',',':')).encode()
def read(path,expected):
    b=path.read_bytes()
    check(sha(b)==expected,path.name)
    return b
def samples(directory):
    files={n:read(Path(directory)/n,d) for n,d in INPUTS.items()}
    buf=files['inputs.dat'];wire=files['wire.bin']
    check(buf[:4]==struct.pack('<I',618),'count')
    off=0
    meta=list(csv.DictReader(io.StringIO(files['fixtures.csv'].decode())))
    check(len(meta)==618,'roster length')
    for i,d in enumerate(meta):
        a=4+i*33920;raw=buf[a:a+33920]
        check(int(d['index'])==i and int(d['wire_offset'])==off,'order')
        n=int(d['wire_bytes']);b=wire[off:off+n];off+=n
        q=b''.join(bytes(2)+raw[j:j+2] for j in range(0,128,2))
        check(sha(q)==d['query_sha256'] and sha(raw)==d['stored_sha256'] and sha(b)==d['wire_sha256'],'physical identity')
        yield i,d,raw,b
    check(off==len(wire),'extra packets')
def wire_input(path):
    out=bytearray(struct.pack('<I',618))
    for _,_,raw,b in samples(path):
        out.extend(raw[:128]+struct.pack('<I',len(b))+b)
    return bytes(out)
def parse(f,i,stored):
    obs=f.readline().split()
    check(obs==[b'I',str(i).encode(),stored.hex().encode()],'decoded words')
    p=f.readline();head,count,*args=p.decode('ascii').split()
    n=int(count);check(head=='P' and 0<n<=132 and len(args)==3*n+132,'proof length')
    table=[tuple(int(x,16) for x in args[j:j+3]) for j in range(0,n*3,3)]
    ids=list(map(int,args[3*n:]))
    check(set(ids)==set(range(n)) and [g for g,a,b in table]==sorted(set(g for g,a,b in table)),'proof classes')
    return [table[j] for j in ids],sha(p)
def parse_row(line,b):
    items=line.decode('ascii').split()
    check(len(items)==8 and items[:3]==['R',str(b//2),str(1-b%2)] and items[3] in ('0','1'),'setting')
    check(all((s!='-')==(items[3]=='1') for s in items[5:]),'vectors on refusal or absent')
    def unpack(s):return '' if s=='-' else s
    return dict(mode=MODES[b//2],fallback=b%2==0,ok=items[3]=='1',budget=items[4],y=unpack(items[5]),z=unpack(items[6]),native=unpack(items[7]))
def driver(folder,out):
    out=Path(out).resolve();out.mkdir(mode=0o700)
    data=wire_input(folder)
    source={n:sha((HERE/n).read_bytes())for n in ['engine.cpp','wire.hpp','stream.py','test_wire.cpp']}
    receipt=dict(sources=source,inputs=INPUTS,stdin_sha256=sha(data),runs={},build=subprocess.check_output(['g++','--version']).decode().splitlines()[0])
    (out/'before.json').write_bytes(canonical(receipt))
    prior=None
    for tag,flags in [('O3',['-O3']),('O0',['-O0']),('ubsan',['-O1','-fsanitize=undefined','-fno-sanitize-recover=undefined'])]:
        exe=out/tag
        options=['-std=c++23','-Wall','-Wextra','-Werror','-ffp-contract=off','-fno-fast-math',*flags]
        subprocess.run(['g++',*options,'engine.cpp','-lgmpxx','-lgmp','-o',str(exe)],cwd=HERE,check=True)
        result=subprocess.check_output([str(exe)],input=data,cwd=out,env={'LC_ALL':'C'},timeout=180)
        if prior is None:
            prior=result
            (out/'capture.zlib').write_bytes(zlib.compress(result,6))
        if prior!=result:
            (out/(tag+'.difference')).write_bytes(result)
            raise ValueError('capture mismatch')
        check(source=={n:sha((HERE/n).read_bytes())for n in source},'source changed')
        receipt['runs'][tag]=dict(options=options,executable=sha(exe.read_bytes()),capture=sha(result),size=len(result))
        print(tag,len(result),sha(result),sum(s.startswith(b'R ') and s.split()[3]==b'1' for s in result.splitlines()),flush=True)
    test=out/'test_wire'
    subprocess.run(['g++',*options,'test_wire.cpp','-o',str(test)],cwd=HERE,check=True)
    receipt['wire_tests']=subprocess.check_output([str(test),str(Path(folder).resolve())],text=True).strip()
    defs=subprocess.check_output(['g++','-E','-dM','-x','c++','-'],input='#include <gmp.h>\n',text=True)
    receipt['gmp_header_version']=sorted(t for t in defs.splitlines() if t.startswith('#define __GNU_MP_VERSION'))
    print(receipt['wire_tests'])
    (out/'build.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':driver(*sys.argv[1:])
