"""Scoped execution of the sealed kernels and gate with the original meter and arity correction."""
import ast,sys,types
from hashlib import sha256
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
for line in (HERE/'inputs.sha256').read_text().splitlines():
    pin,key=line.split('  ',1)
    if sha256((ROOT/key).read_bytes()).hexdigest()!=pin:raise ValueError(key)
sys.path.insert(0,str(ROOT/'input/old'))
import meter

def extract(key,name,**scope):
    p=ROOT/key
    t=ast.parse(p.read_text())
    t.body=[f for f in t.body if isinstance(f,ast.FunctionDef) and f.name==name]
    if len(t.body)!=1:raise ValueError(name)
    exec(compile(t,str(p),'exec'),scope)
    return scope[name]

arity=extract('input/old/regulated.py','arity',old=meter.Meter.op)
compile_one=extract('study/device.py','compile_one',meter=meter,ast=ast)
stats=Counter()
sequence=[]
class Probe(meter.Meter):
    def tick(self,key):
        super().tick(key)
        sequence.append(key)
    def op(self,key,*xs):
        y=arity(self,key,*xs)
        stats['result']=max(stats['result'],y.bit_length())
        if key=='Mult':
            bits=max(x.bit_length() for x in xs)
            if bits>511:raise OverflowError('multiplier')
            stats['operand']=max(stats['operand'],bits)
            stats['product']=max(stats['product'],y.bit_length())
        return y

gate=extract('near/factor/factor.py','gate',
    meter=types.SimpleNamespace(Meter=Probe,Halt=meter.Halt),
    SHORT=compile_one(ROOT/'near/factor/kernels.py'),
    CODE=compile_one(ROOT/'halo/arithmetic.py'))
