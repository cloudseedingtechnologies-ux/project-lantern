"""Duet full or targeted CPU replay in a new private scratch directory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,need,get,sha,verify
R=ROOT/'records'
C=ROOT/'controls'
PINS=('ae42dd5857fa5ca97204f59772bb621ecad23aaaee6b11d9599508c52deb301a','efa347748a7f1fffeb5dab0202838f8a33b7091845acbcddc84081fa0e93cdc8','1bffb0f6aba4d16568b85782024c6041f2f67723eba20df9c3e65ef1480cd47a')
def match(a,b):
    idx=files(a)
    need(idx==files(b),('inventory',b.name))
    for k in idx:need((a/k).read_bytes()==(b/k).read_bytes(),(b.name,k))
    return len(idx)
def inputs():
    p=ROOT/'source8'
    stem='Lantern-Desktop-Strand-v1.0.0'
    receipt=get(p/(stem+'-verification.json'))
    old=receipt['archive']
    need(old['sha256']=='a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb'and old['manifest_sha256']==sha((p/'Strand.SHA256SUMS').read_bytes())and
        sha((p/(stem+'.zip.sha256')).read_bytes())==receipt['sidecar_sha256'],'prior transport')
    h={s[66:]:s[:64]for s in (p/'Strand.SHA256SUMS').read_text().splitlines()}
    for k in ('ARGUMENT.md','EVIDENCE.md','README.md','headline.json'):
        need(sha((p/k).read_bytes())==h['tables/'+k if k=='headline.json'else k],k)
    names=files(ROOT/'prior')
    for k in names:need(sha((ROOT/'prior'/k).read_bytes())==h['records/'+k],k)
    need(len(names)==17,'previous inputs')
    for k in ('demand_panel','demand_ref','fold_panel','strand_panel','duet_panel','eager6','pair_audit','duet_audit','continuation','portable'):
        verify(ROOT/k)
    for k in files(ROOT/'portable'):
        if k.startswith(('demand6/','duet8/','strand7/','fold7/','samples/','delivery8/')):
            need((ROOT/'portable'/k).read_bytes()==(ROOT/k).read_bytes(),k)
    return len(names)
def run(c,full):
    inv=inputs()
    tests={}
    def group(k,cmd):
        c.call(k,cmd)
        tests[k]=match(c.dir/'work'/k,R/k)
    need(c.call('freeze','duet8/pin8.py check')==(' '.join(PINS)+'\n').encode(),'draw')
    def study():
        cmd=['duet_panel/verify.py','--seed',PINS[0]]
        c.call('design',cmd,expect=C/'dgroups.json')
        c.call('outcomes',cmd+['--targets'],expect=C/'dtruth.json')
        group('dnew','duet8/intake.py work/dnew')
        group('dscore','duet8/grade.py work/dnew work/dscore 0 1 logs/outcomes.out')
        group('dparent','demand6/run.py work/dnew work/dparent 0 1')
        group('dbasegrid','strand7/gridcontrol.py work/dnew work/dparent work/dbasegrid')
        group('dbaselocal','strand7/grade.py work/dnew work/dparent work/dbaselocal')
    def retro(i):group('dold'+str(i),['duet8/grade.py',str(ROOT/'prior'),'work/dold'+str(i),str(i),'2'])
    def audit():
        c.call('audit','duet_audit/check.py',expect='duet_audit/receipt.json')
        c.call('aliases','delivery8/binding.py',expect=C/'binding8.json')
        c.call('pairs','pair_audit/check.py',expect='pair_audit/receipt.json')
        c.call('kit','portable/smoke.py',expect='portable/expected.json')
        c.call('early',['delivery8/early.py',str(ROOT)],expect=C/'early.json')
        c.call('fused',['delivery8/fused.py',str(ROOT)],expect=C/'fused.json')
        c.call('join',['summary.py',str(ROOT),'work/table'])
        match(c.dir/'work/table',ROOT/'tables')
    c.groups(([lambda:retro(0),lambda:retro(1)]if full else [])+[study,audit])
    if full:need(set(tests)=={x.name for x in R.iterdir()},'record coverage')
    return dict(stored_decisions=56800,table_matches=len(files(ROOT/'tables')),artifacts=sum(tests.values()),
                verification_groups=tests,prior_bound_files=inv,
                scope_note='Number of distinct stream-and-tick settings in the ledger. Full regenerates all. Targeted executes the fresh 1536 and checks all joins. Clocks remain historical.')
if __name__=='__main__':main(run)
