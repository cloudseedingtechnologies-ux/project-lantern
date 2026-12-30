"""Read-only replay. Check the enclosing manifest first."""
from pathlib import Path
import sys,subprocess,hashlib,json
D=Path(__file__).resolve().parent
for stem in ('shapes','exact','reserve','pressure','narrow','edges','mirror'):
    got=subprocess.check_output([sys.executable,'-IBS',str(D/(stem+'.py'))])
    want=(D/(stem+'.json')).read_bytes()
    if got!=want:raise ArithmeticError('changed '+stem)
    print('PASS',stem,hashlib.sha256(got).hexdigest(),flush=True)
