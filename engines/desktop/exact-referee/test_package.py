"""Release checks. Run from a verified extraction using a fresh destination."""
from pathlib import Path
import hashlib,json,os,sys,subprocess
from collections import Counter
ROOT=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def inventory(p):return {f.relative_to(p).as_posix():sha(f.read_bytes()) for f in p.rglob('*') if f.is_file()}
def run(script,params,expected):
    r=subprocess.run([sys.executable,'-IBS',str(ROOT/script),*map(str,params)],capture_output=True)
    need(r.returncode==expected and not r.stderr,(script,r.returncode,r.stderr[:300]))
    return json.loads(r.stdout) if r.stdout else None
def main(d):
    os.umask(0o077)
    need(not d.exists() and not d.is_symlink() and not d.resolve().is_relative_to(ROOT),'new scratch outside package required')
    d.mkdir(mode=0o700)
    orig=inventory(ROOT)
    need(orig['expected/serial/serial.jsonl']=='77d8b4442c439f97d55fdd8cd3cc1e377e8875ab8bd5727c98e4ad46e04354f8','full serial pin')
    run('figure.py',[d/'report.svg'],0)
    need((d/'report.svg').read_bytes()==(ROOT/'Reporting-checks.svg').read_bytes(),'figure bytes')
    cases=ROOT/'expected/synthetic'
    counts=Counter()
    for item in json.loads((cases/'cases.json').read_bytes()):
        base=cases/'fixtures'/item['name']
        for mode,label in item['decisions'].items():
            expected=label['status']
            args=[str(base)+'.rkv',0,mode,str(base)+'.z64le','--rkv-sha256',item['rkv1_sha256'],'--z-sha256',item['proposed_output_sha256']]
            data=run('score.py',args,{'PASS':0,'FAIL':1}[expected])
            need(data['status']==expected and data['polynomial']==label and not data['method_conflict']
                 and data['request_binding_and_proof']=='HOLD' and data['stored_sha256']==item['stored_bf16_sha256']
                 and data['independently_supplied_input_pin_checked'] and data['independently_supplied_output_pin_checked'],'wrong score')
            counts[expected]+=1
    need(sum(counts.values())==63,'case coverage')
    for k in (1,5,7):
        bad=args[:];bad[k]=1 if k==1 else '0'*64
        need(run('score.py',bad,2)['status']=='INVALID','invalid association')
    # Preserve an interrupted output and refuse any attempt to reuse it.
    stopped=d/'incomplete';stopped.mkdir();(stopped/'partial.txt').write_bytes(b'preserve this marker\n')
    before=inventory(stopped)
    for p in (stopped,ROOT/'forbidden-nested-output'):
        r=subprocess.run([sys.executable,'-IBS',str(ROOT/'replay.py'),str(p),'--quick'],capture_output=True)
        need(r.returncode!=0 and b'use a new directory outside the package' in r.stderr,'overlap')
    need(before==inventory(stopped) and orig==inventory(ROOT),'source or interruption changed')
    report=dict(python=sys.version.split()[0],cli_votes=dict(counts),invalid_inputs_refused=3,
        existing_output_preserved=True,nested_output_rejected=True,svg_identical=True,
        serial_record_sha256=orig['expected/serial/serial.jsonl'],package_unchanged=True)
    with (d/'qa.json').open('xb') as f:f.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(report))
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('test_package.py NEW')
    main(Path(sys.argv[1]))
