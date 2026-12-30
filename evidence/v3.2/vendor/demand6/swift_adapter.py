"""Isolate unmodified historical scalar kernels from the unrelated study drivers.
Only the named functions run. Byte-for-byte source copies are in legacy/.
"""
import ast,operator,types,math,struct
from pathlib import Path
import arithmetic
HOME=Path(__file__).resolve().parent
def need(v,s):
    if not v:raise ValueError(s)
def parse(file):
    return ast.parse((HOME/'legacy'/(file+'.py')).read_bytes())
def subset(file,names,scope):
    p=parse(file)
    p.body=[n for n in p.body if isinstance(n,ast.FunctionDef)and n.name in names]
    assert len(p.body)==len(names)
    exec(compile(p,file+'.py','exec'),scope)

def prepare():
    packed=types.SimpleNamespace(ROW=struct.Struct('<5h'))
    meter=types.ModuleType('historical')
    S=vars(meter)
    S.update(ast=ast,operator=operator,types=types,math=math,Path=Path,need=need,__file__=str(HOME/'legacy/meter.py'))
    p=parse('meter')
    p.body=[n for n in p.body if not isinstance(n,(ast.Import,ast.ImportFrom))]
    exec(compile(p,'meter.py','exec'),S)
    S['old']=meter.Meter.op
    subset('regulated',{'arity'},S)
    meter.Meter.op=meter.arity
    mod=types.ModuleType('prior')
    A=vars(mod)
    A.update(need=need,meter=meter,ast=ast,struct=struct,packed=packed)
    subset('rom',{'enc','dec'},A)
    subset('device',{'raw_bins','list_code','decode_list','compile_one'},A)
    A['CODE']=mod.compile_one(Path(arithmetic.__file__))
    t=parse('swift')
    t.body=[n for n in t.body if not(isinstance(n,ast.ImportFrom)and n.module in ('finite','device'))]
    exec(compile(t,'swift.py','exec'),A)
    return mod
swift=prepare()

def direct(tree,rom,q):
    """Uninstrumented timing counterpart. No change to the measured old receipt."""
    n=int.from_bytes(tree[:2],'little')
    mask=tree[2]
    centers=[0]*4
    if mask!=15:
        pages=(3+14*n+511)//512
        rows=list(swift.decode_list(tree[3:512*pages],n))
        if q<0:rows.reverse()
        m=abs(q)
        cache={}
        last=rows[0][0]
        active=[i+1 for i in range(4)if not mask>>i&1]
        s=[0]*5
        w=1<<480
        for k,v in rows:
            gap=abs(k-last)
            while gap>0:
                d=min(gap,64)
                if d not in cache:
                    p=((m-1)*64+d-1)*61
                    cache[d]=int.from_bytes(rom[p:p+61],'little')
                w=(w*cache[d])>>480
                gap-=d
            for i in [0]+active:s[i]+=v[i]*w
            last=k
        for i in active:centers[i-1]=(s[i]<<456)//s[0]
    words,ok,terms=arithmetic.positive(centers,330,2,mask)
    if ok:return 'YES',tuple(words)
    if arithmetic.negative(terms,330,2):return 'IMPOSSIBLE',()
    return 'HOLD',()
