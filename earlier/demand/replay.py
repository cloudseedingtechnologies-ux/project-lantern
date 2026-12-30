"""Offline replay of the Demand study. No source writes and no implicit downloads."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,need,get,sha,verify
R=ROOT/'records'
C=ROOT/'controls'
LOCK='791d08eee5c5c693ee1ae68364179229b7db9d4b77b298030bace425b96d3a12'
DRAW='5eb970648e55d6a62bef6a84c2545af5f04a7ac0a58ab56d9666402040ea1a09'
def match(a,b):
    need(files(a)==files(b),('inventory',b.name))
    for k in files(a):need((a/k).read_bytes()==(b/k).read_bytes(),('mismatch',b.name,k))
    return len(files(b))
def run(c,full):
    tests={}
    seed=get(ROOT/'demand6/draw.json')['seed']
    expected=(seed+' '+LOCK+' '+DRAW+'\n').encode()
    need(c.call('freeze','demand6/pin.py check')==expected,'pin')
    for d in ('demand_ref','eager6','demand_panel','mass_peer','demand_ceiling','bounded','newton','parcel_check','sharper'):
        verify(ROOT/d)
    if (ROOT/'continuation').exists():verify(ROOT/'continuation')
    for k in files(ROOT/'portable'):
        if k.startswith(('demand6/','parcels/')):
            need((ROOT/k).read_bytes()==(ROOT/'portable'/k).read_bytes(),'kit clone')
    def same(name,where=None):
        tests[name]=match(c.dir/'work'/(where or name),R/name)
    def old(part):
        name=('aB','bB')[part]
        c.call('legacy_'+str(part),['demand6/run.py',str(R/'old'),'work/'+name,str(part),'2'])
        same(name)
    def challenge():
        c.call('draw_ref',['demand_panel/verify.py','--seed',seed],expect=C/'verifyNew6.out')
        c.call('obstruction',['demand_panel/obstruction.py','--seed',seed],expect=C/'oppose6.out')
        c.call('challenge','demand6/inputs.py new work/new')
        same('new')
        c.call('fresh',['demand6/run.py','work/new','work/scoreB','0','1','logs/draw_ref.out'])
        same('scoreB')
    def contact():
        c.call('mass22','mass6/make.py work/mass22')
        same('mass22')
        c.call('wires','mass_peer/proof.py --save work/peers',expect='mass_peer/certificate.json')
        same('peers')
        c.call('contacts','contacts.py work/contacts')
        same('contacts')
        c.call('mom_post',['moments.py',str(ROOT),'work/momPost','post'])
        same('momPost')
    def diagnostics():
        c.call('floors','test_ref.py',cwd='demand_ref',expect='first.json')
        c.call('ceiling','demand_ceiling/ceilings.py',expect='demand_ceiling/receipt.json')
        c.call('general_bound','mass_peer/check.py')
        c.call('equal_support','bounded/check.py')
        c.call('sharper','sharper/check.py')
        c.call('newton','newton/check.py',expect='newton/receipt.json')
        c.call('packing_controls','parcel_check/audit.py',expect='parcel_check/receipt.json')
        c.call('demo','portable/demo.py --self-test',expect='portable/expected.json')
        c.call('high_pair','qstride/development/ceiling_spot.py',expect='qstride/development/ceiling_spot.log')
    def audit():
        c.call('summary',['summary.py',str(ROOT),'work/tables'])
        match(c.dir/'work/tables',ROOT/'tables')
        c.call('read_packets',['parcel_check/decode.py',str(R),'packNew','packPost','packOld'],expect='parcel_check/saved.json')
    def stride():
        c.call('restarts',['qstride/check.py',str(R)]+(['--full'] if full else []),expect=C/('private-full.json'if full else'private-targeted.json'))
    def moments():
        c.call('moments',['moments.py',str(ROOT),'work/moments'])
        same('moments')
    def packet(src,name):
        c.call(name,['parcels/grade.py',str(R),src,'work/'+name])
        same(name)
    steps=[challenge,diagnostics,audit,contact,stride,lambda:packet('post','packPost')]
    if full:
        steps=[lambda:old(0),lambda:old(1),lambda:packet('old','packOld')]+steps+[moments,lambda:packet('new','packNew')]
    c.groups(steps)
    if full:need(set(tests)|{'old'}=={f.name for f in R.iterdir()},'record directories')
    return dict(status_checked='raw, packets, joins, admissible prices and signed targets',verification_groups=tests,
        artifacts=sum(tests.values()),table_matches=len(files(ROOT/'tables')),stored_decisions=15200*5,
        note='The old input folder is hashed and read. Reconstructing it from separate archives is optional. Timings are observations.')
if __name__=='__main__':main(run)
