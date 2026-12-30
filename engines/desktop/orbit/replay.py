"""Orbit full or targeted CPU replay in a new private scratch directory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,need,get,sha,verify
R=ROOT/'records'
C=ROOT/'controls'
PINS=('3141da768defa683b6c5a8abe58e60e54a8f51a32e8a7a3a4ad9d30bc010c1e3','24c1d87c15838c3dbb48135228accc01f4fa4e024ffa484ab91f21daefe41ff9','18c4450827fd755d3fc9f33769dc277141f15dbe0b72a9f4a38406667383b696')
def match(a,b):
    idx=files(a)
    need(idx==files(b),('inventory',b.name))
    for k in idx:need((a/k).read_bytes()==(b/k).read_bytes(),(b.name,k))
    return len(idx)
def inputs():
    p=ROOT/'source'
    old=get(p/'Lantern-Desktop-Duet-v1.0.0-verification.json')['archive']
    need(old['sha256']=='0dd0db7223b8dccfe799fc3117259ba493f68b930ab5bbe2f1b5a59383a80c66'
        and old['manifest_sha256']==sha((p/'Duet-manifest.txt').read_bytes()),'prior receipt')
    folders=('orbit_panel','orbit_prior/deliver','orbit_split/deliver','orbit_checks/deliver',
        'snapshot37','snapshot38','portable','portable/orbit_split/deliver')
    seen={k:verify(ROOT/k) for k in folders}
    m=ROOT/'planar_budget'
    lines=(m/'SHA256SUMS').read_text().splitlines()
    keys={k:h for h,k in (line.split('  ',1)for line in lines)}
    need(len(keys)==len(lines) and set(keys)==(files(m)-{'SHA256SUMS'})|{'../demand6/charge_gate.py'},'tariff link')
    for k,h in keys.items():need(sha((m/k).read_bytes())==h,k)
    seen['planar_budget']=dict(files=len(keys),digest=sha((m/'SHA256SUMS').read_bytes()))
    need(seen['snapshot37']['digest']in (ROOT/'snapshot38/CHECKPOINT.md').read_text(),'chain')
    need(seen['portable']['digest']==get(C/'kit-receipt.json')['manifest_sha256'],'kit')
    for k in files(ROOT/'portable'):
        if k.startswith(('orbit9/','orbit_prior/','orbit_split/','plane_truth/','referee/','delivery9/','demand6/')):
            need((ROOT/'portable'/k).read_bytes()==(ROOT/k).read_bytes(),k)
    need((ROOT/'portable/smoke.py').read_bytes()==(ROOT/'delivery9/smoke.py').read_bytes(),'kit controls')
    return seen
def run(c,full):
    inv=inputs()
    tests={}
    def group(k,cmd):
        c.call(k,cmd)
        tests[k]=match(c.dir/'work'/k,R/k)
    need(c.call('freeze','orbit9/freeze.py check')==(' '.join(PINS)+'\n').encode(),'draw')
    def study():
        cmd=['orbit_panel/verify.py','--seed',PINS[0]]
        c.call('ref',cmd,expect=C/'ortruth.out')
        c.call('ext',cmd+['--extensions'],expect=C/'orextruth.out')
        group('ofresh','orbit9/panel.py logs/ref.out work/ofresh')
        group('oext','orbit9/panel.py logs/ext.out work/oext')
        c.call('margins','delivery9/margins.py work/ofresh work/oext',expect=C/'omargin.out')
        c.call('signs','delivery9/signcheck.py logs/ref.out logs/ext.out',expect=C/'osigns.out')
    def retro(i):group('oarc'+str(i),['orbit9/archive.py',str(i),'work/oarc'+str(i)])
    def audit():
        c.call('weights','orbit9/weights.py',expect=C/'weights.json')
        c.call('controls','orbit_prior/deliver/controls.py',expect='orbit_prior/deliver/controls.json')
        c.call('historical','orbit_prior/deliver/verify.py',expect='orbit_prior/deliver/verified.json')
        c.call('split','orbit_split/deliver/verify.py',expect='orbit_split/deliver/receipt.json')
        c.call('audit','orbit_checks/deliver/check.py',expect='orbit_checks/deliver/receipt.json')
        for k in ('assess','gate_budget','physical'):
            c.call(k,'planar_budget/'+k+'.py',expect='planar_budget/'+k+'.json')
        c.call('kit','portable/smoke.py',expect='portable/expected.json')
        c.call('join',['delivery9/tables.py',str(R),'work/table',str(C/'otime.out'),'ofresh','oext','oarc0','oarc1','oarc2'])
        match(c.dir/'work/table',ROOT/'tables')
    c.groups(([lambda:retro(0),lambda:retro(1),lambda:retro(2)]if full else [])+[study,audit])
    if full:need(set(tests)=={x.name for x in R.iterdir()},'record coverage')
    return dict(stored_decisions=62651,table_matches=len(files(ROOT/'tables')),artifacts=sum(tests.values()),
                verification_groups=tests,components=inv,
                scope_note='62,651 stream and signed query pairs. Full regenerates all. Targeted executes 1,152 fresh and extension calls, rechecks all prior targets, Split packets, sign controls and tables. Clocks remain historical.')
if __name__=='__main__':main(run)
