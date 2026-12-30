"""Standard library offline checks. Optional full mode creates a fresh directory."""
import sys,platform,concurrent.futures,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from summary import *
from engine import Atlas,Simplex
def run(*args):
    return subprocess.run([sys.executable,'-IBS',*args],check=True,cwd=root,stdout=subprocess.PIPE).stdout
def main():
    need(len(sys.argv) in [1,2])
    evidence=root/'evidence'
    def file(f):return (evidence/f).read_bytes()
    for f in ['PRECOMMIT','POLICY','POLICY2','POLICY3','GRAMPIN','TIGHTPIN','PREFIXPIN','parent/SHA256SUMS']:
        for line in (root/f).read_text().splitlines():
            pin,t=line.split('  ',1)
            if t=='replay.py' and f in ['POLICY','POLICY2']:
                t='history/'+('replay_initial.py'if f=='POLICY'else 'replay_pre_zero.py')
            need(sha((root/Path(f).parent/t).read_bytes())==pin)
    need(Atlas().image==file('atlas.bin')and Simplex().image==file('simplex.bin'))
    need(bytes([28,12,58,25,32])+file('simplex.bin')[5:]==file('final.bin'))
    for x in ['checks/probes','checks/packed','checks/endpoint','contact']:
        need(run(x+'.py')==file(Path(x).name+'.json'))
    data={k:lzma.decompress(file(k+'.csv.xz')) for k in names}
    need(report(data,json.loads(file('contact.json')))==((root/'Lantern_v2_8_Results.csv').read_bytes(),file('metrics.json')))
    full=len(sys.argv)==2
    if full:
        out=Path(sys.argv[1]).resolve();out.mkdir()
        def replay(k):
            script={'gram':['extra.py'],'final':['audit.py'],'prefix':['confirm.py']}.get(k,['replay.py',k])
            dst=out/(k+'.csv')
            run(*script,dst)
            need(data[k]==dst.read_bytes())
            print('verified',k,file=sys.stderr,flush=True)
        with concurrent.futures.ThreadPoolExecutor(3)as ex:list(ex.map(replay,['main','final','prefix','probe','pair','gram','rotated']))
    print(js(dict(python=platform.python_version(),status='PASS',checks='pins, ROMs, controls, evidence joins',
        byte_replayed=names if full else [],summary=sha((root/'Lantern_v2_8_Results.csv').read_bytes()),epsilon='1/10',
        metrics=sha(file('metrics.json')),native_candidate=False)).decode(),end='')
if __name__=='__main__':main()
