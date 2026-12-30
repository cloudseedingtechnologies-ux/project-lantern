"""Replay all deterministic evidence in a fresh isolated interpreter per receipt."""
from pathlib import Path
import hashlib,sys,subprocess
D=Path(__file__).resolve().parent
def main():
    for key in ('stripe_oracle','certify','online','duplex','controls','scratch','views','triage','contact_grid'):
        got=subprocess.check_output([sys.executable,'-IBS',str(D/(key+'.py'))])
        want=(D/(key+'.json')).read_bytes()
        if got!=want:raise ArithmeticError('mismatch '+key)
        print('PASS',key,hashlib.sha256(got).hexdigest(),flush=True)
if __name__=='__main__':main()
