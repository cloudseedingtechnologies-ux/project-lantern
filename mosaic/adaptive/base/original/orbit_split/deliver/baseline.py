"""Offline harness for the unmodified Split program from Lantern Desktop Carry 1.0.0.

Call initialize() once to materialize public tables. prepare and prepare_wire
construct fresh states. ask returns a metered decision. ask_plain is only for
timing. Never use this bridge to authenticate an untrusted packet.
"""
import builtins
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType, FunctionType, SimpleNamespace

_HOME = Path(__file__).resolve().parent
_SRC = _HOME/'original'
_PINS = "536b9e112f7358ace805081dcc3132c4442fab66eb3370d9de9f4f658894516a"

def _need(ok, reason):
    if not ok:
        raise ValueError(reason)

def _sha(buf):
    return sha256(buf).hexdigest()

def _private():
    """Prevent legacy imports named cache, store and builder from shadowing other readers."""
    pinfile = (_HOME/'sources.json').read_bytes()
    _need(_sha(pinfile)==_PINS, 'source list')
    pins = json.loads(pinfile)['originals']
    for k,h in pins.items():
        _need(_sha((_SRC/k).read_bytes())==h, 'original source '+k)
    paths = {Path(k).stem:k for k in pins if k.split('/')[0] in
             ('band','direction','halo','plus','quartz','ridge','split')}
    modules = {'sys':SimpleNamespace(path=list(sys.path), byteorder=sys.byteorder)}
    def load(name, globals=None, locals=None, fromlist=(), level=0):
        if not level and name in modules:
            return modules[name]
        if not level and name in paths:
            file=_SRC/paths[name]
            mod=ModuleType(name)
            mod.__file__=str(file)
            mod.__builtins__=dict(vars(builtins), __import__=load)
            modules[name]=mod
            exec(compile(file.read_bytes(), str(file), 'exec'), mod.__dict__)
            return mod
        return builtins.__import__(name, globals, locals, fromlist, level)
    return load('prepare522'), load('visit522')

_build, _visit = _private()
_State=namedtuple('_State', ('packet','meta','rom'))

def initialize():
    """Original lru-cached table construction. No log formatting or timing here."""
    return _build.make()

def pack(rows):
    """Reproduce the original planar packet for input identity checks."""
    _need(type(rows) in (tuple,list) and len(rows)==2048,'row count')
    out=bytearray()
    for r in rows:
        _need(type(r) is tuple and len(r)==6 and all(type(t) is int and -128<=t<=128 for t in r),'row')
        code=sum((t+128)<<(9*i) for i,t in enumerate(r))
        out.extend(code.to_bytes(7,'little'))
    return bytes(out).ljust(20480, b'\0')

def unpack(raw):
    """Canonical 7-byte records plus 6,144 bytes of reserved zeros."""
    _need(type(raw) is bytes and len(raw)==20480 and not any(raw[14336:]),'wire length or padding')
    rows=[]
    for i in range(0,14336,7):
        u=int.from_bytes(raw[i:i+7],'little')
        r=tuple(((u>>t)&511)-128 for t in range(0,54,9))
        _need((u>>54)==0 and max(r)<=128,'wire tick')
        rows.append(r)
    return tuple(rows)

def prepare(rows):
    """Build every address from rows alone. The caller retains this private trusted state."""
    rom=initialize()
    data, meta=_build.build(rows,rom)
    return _State(data,meta,rom)

def prepare_wire(raw):
    return prepare(unpack(raw))

def describe(state):
    """Produce report data separately from seal timing. Counts are the original logical estimates."""
    z=state.meta
    prior=z['original']
    width=z['width']
    per=128//width
    tails=z['tails']
    return dict(setup=z['estimate'], payload=len(state.packet), packet=_sha(state.packet),
                raw_reads=prior['logical_raw_bytes']+z['extra_raw_bytes'],
                public_reads=prior['rom_bytes']+z['extra_rom_bytes'],
                route=z['route'], tails=tails, bits=z['bits'],
                logical_payload=544*11+12*4+4*width*tails, pages_used=12+(tails+per-1)//per)

def ask(state,a,b,cap=24576):
    """Original charged query and original decisions. No result words on hold or impossibility."""
    v=_visit.read(state.packet,state.rom,(a,b),cap)
    trace=v['trace']
    _need(not v['opens'] and (v['outcome']=='YES' and len(v['words'])==4 or
          v['outcome'] in ('IMPOSSIBLE','HOLD') and not v['words']), 'outcome')
    return dict(a=a, b=b, decision=v['outcome'], words=list(v['words']), credits=v['credits'],
                visits=len(v['visits']), public_reads=v['rom_bytes'], attempts=v['attempts'],
                route=trace[0]['action'] if trace else v['reason'], bits=trace[0]['fraction'] if trace else 0)

def _untimed_kernel():
    """Run the same archived reader body with uninstrumented archived numerical functions."""
    installed=_build.h.M
    class Plain:
        def __init__(self, cap, buf):
            self.fn=SimpleNamespace()
            self.t=None
            self.cost=0
            self.denied=None
        def tick(self, k):
            pass
        def op(self, name, *xs):
            return installed.OPS[name](*xs)
    def original(k):
        f=_SRC/k
        return compile(f.read_bytes(),str(f),'exec')
    m=SimpleNamespace(Meter=Plain,Halt=installed.Halt)
    env=dict(_visit.read.__globals__, h=SimpleNamespace(M=m,atlas=_build.h.atlas),
             visit=SimpleNamespace(KERNEL=original('halo/arithmetic.py')),
             K=original('split/limbs.py'))
    fn=_visit.read
    return FunctionType(fn.__code__,env,fn.__name__,fn.__defaults__)

_unpriced=_untimed_kernel()

def ask_plain(state,a,b):
    """For warm timing only. This receives no budget and cannot validate accounting."""
    result=_unpriced(state.packet,state.rom,(a,b))
    return result['outcome'], tuple(result['words'])

def run(rows, queries):
    state=prepare(rows)
    return dict(**describe(state), calls=[ask(state,a,b) for a,b in queries])

def run_wire(raw, queries):
    return run(unpack(raw), queries)
