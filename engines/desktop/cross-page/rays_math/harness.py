"""Public arithmetic only. The base wrapper supplies a synthetic mode-3 prefix.

This isolates all experiment entry points. Only the selected branch executes
against this prefix. Full Subspace routing is outside these local checks.
"""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
H=run_path(str(HOME/"stride_proof"/"harness.py"))
CLOSE=run_path(str(HERE/"close.py"))
T=H["oracle"]


def prefix(raw,mode):
    if mode!="Subspace" or len(raw)!=20480 or any(raw[14336:]):
        raise ValueError("synthetic prefix")
    return bytes([3])+bytes(15871),{}


H["loaded"]["run_all"]=SimpleNamespace(r=H["rx"],c=H["candidate"],s=None,need=H["need"],
        reader=H["plane"],clock=None,digest=H["digest"],build=prefix)
H["loaded"]["sealer"]=SimpleNamespace(a=H["alg"])
X=H["load"]("extension","rays/extension.py")
B=H["load"]("raybank","rays/bank.py")
known=dict(H["sources"])
for path in ("stride_proof/harness.py","rays/kernel.py","rays_math/harness.py",
             "rays_math/close.py","rays_math/explore.py","rays_math/explore.json"):
    known[path]=sha256((HOME/path).read_bytes()).hexdigest()
