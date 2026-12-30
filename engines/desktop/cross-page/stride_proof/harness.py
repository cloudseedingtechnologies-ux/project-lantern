"""Isolated module imports for synthetic arithmetic controls.

Load the exact trusted numerical source files into private modules, avoiding
the experiment drivers and their import-time dependencies. The one study
attribute used by the receiver is its candidate module.
"""
import builtins
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import time
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
loaded = {}
sources = {}


def need(p,msg):
    if not p:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def isolated(name,*args,**kwargs):
    if name in loaded:
        return loaded[name]
    if name in ("ast","bisect","collections","fractions","functools","itertools","math",
                "operator","pathlib","struct","types"):
        return builtins.__import__(name,*args,**kwargs)
    raise ImportError("unexpected direct dependency "+str(name))


def load(name,rel):
    path=ROOT/rel
    text=path.read_bytes()
    sources[rel]=digest(text)
    module=ModuleType(name)
    module.__file__=str(path)
    module.__builtins__=dict(vars(builtins),__import__=isolated)
    exec(compile(text,str(path),"exec"),module.__dict__)
    loaded[name]=module
    return module


loaded["sys"]=SimpleNamespace(path=[])
packed=loaded["packed"]=SimpleNamespace(need=need)
meter=load("meter","input/old/meter.py")
loaded["sources"]=SimpleNamespace(need=need,digest=digest,meter=meter,packed=packed,
    clock=time.perf_counter_ns,HERE=ROOT/"study",a=None,c=None,numeric=None,dump=None,
    jwrite=None,save=None,rows=None,ind=None,words=None)
rom=load("rom","study/rom.py")
device=load("device","study/device.py")
arc=load("arc_math","study/arc_math.py")
bank=load("bank","plane/bank.py")
plane=load("reader","plane/reader.py")
weights=load("weights","oblique/weights.py")
factors=load("factors","oblique/factors.py")
seal=load("seal","oblique/seal.py")
candidate=load("candidate","oblique/candidate.py")
loaded["oblique"]=SimpleNamespace(study=SimpleNamespace(c=candidate),candidate=candidate)
alg=load("divide","stride/divide.py")
rx=load("receiver","stride/receiver.py")
for rel in ("stride/numeric.py","oblique/kernel.py","study/fast.py","input/old/numeric.py",
            "plane/project.py","plane_truth/oracle.py","referee/truth.py","plane_math/audit.py"):
    sources[rel]=digest((ROOT/rel).read_bytes())
oracle=run_path(str(ROOT/"plane_truth"/"oracle.py"))
gate=run_path(str(ROOT/"plane_math"/"audit.py"))["gate"]
