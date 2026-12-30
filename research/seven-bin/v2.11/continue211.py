"""Follow-up replay. Use a second empty destination."""
import sys,subprocess,lzma
from pathlib import Path
base=Path(__file__).resolve().parent
def run(out,quick):
    out.mkdir(mode=0o700)
    def step(script,*args):
        subprocess.run([sys.executable,'-IBS',str(base/script),*map(str,args)],cwd=base,check=True)
    def same(file,data):
        if (out/file).read_bytes()!=data:raise ArithmeticError(file)
    def unpack(n):return lzma.decompress((base/'evidence'/(n+'.xz')).read_bytes())
    if quick:
        (out/'second.jsonl').write_bytes(unpack('second.jsonl'))
        (out/'CAPTURE2').write_bytes((base/'evidence/CAPTURE2').read_bytes())
    else:
        step('probe.py',out/'probe.csv')
        same('probe.csv',unpack('probe.csv'))
        step('trial2.py','capture',out)
        same('second.jsonl',unpack('second.jsonl'))
    step('trial2.py','verify',out)
    same('Lantern_v2_11_Confirmation.csv',(base/'Lantern_v2_11_Confirmation.csv').read_bytes())
    print('verified follow-up', 'saved proposals' if quick else 'full regeneration')
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),'--quick'in sys.argv)
