"""Full offline numerical replay. Never draw a new seed."""
from pathlib import Path
import tempfile,os,sys,subprocess,csv
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from inputs26 import unpack,need,pin
def main():
    os.umask(0o077)
    def run(script,*args):subprocess.run([sys.executable,'-IBS',B/script,*args],cwd=B,check=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);d=unpack(root/'stage')
        for name,script in [('fresh','run26.py'),('balanced','balanced.py'),('history','history26.py')]:
            if name=='history'and '--panels' in sys.argv:continue
            o=root/name;run(script,d,o,*(['fresh']if name!='history' else []))
            for f in ('results.json','ledger.csv'):
                need(pin(o/f)==pin(B/name/f),name+'/'+f)
            def rows(f):
                with f.open() as a:return [r[:6]for r in csv.reader(a)]
            need(rows(o/'streams.csv')==rows(B/name/'streams.csv'),name+' stream bindings')
            print('PASS',name,'ledgers, summaries, stream identities',flush=True)
if __name__=='__main__':main()
