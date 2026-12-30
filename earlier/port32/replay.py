"""Offline recovery and numerical replay of the four-coordinate scalar experiment."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,verify,need,sha,get
P='near/paired/'
CASES={'trial':('adTrial','legtrial','jtrial',256),'mix':('adMix','lega','ja',2944),
       'controls':('adControls','legctrl','jctrl',608),'grid':('adGrid','leggrid','jgrid',2048)}
EXTRA={'Witness':('trim/development.py',128),'Low':('trim/low.py',128),
       'Marked':('trim/transfer.py',256),'Higher':('trim_s/freeze.py Higher',64),
       'Again':('trim_s/freeze.py Again',256),'Apex':('reserve/stress.py',64)}
for tag,(_,n) in EXTRA.items():
    CASES[tag]=('ad'+tag,'leg'+tag,'j'+tag,n)
def compare(x,y):
    names=files(y)
    need(files(x)==names,('inventory',x.name))
    for item in names:need((x/item).read_bytes()==(y/item).read_bytes(),('mismatch',x.name,item))
    return len(names)
def run(c,full):
    s=c.dir
    old=c.call('intake','study/intake.py')
    refs=[json.loads(r) for r in old.splitlines()]+c.unpack()
    c.call('frozen','study/freeze.py check')
    lk=c.call('current',P+'agreement.py check')
    need(lk.split()==[b'b12249ec53cabdc985b04317ae33b67865cea917f9883ecf9a72c660dad4fe2b',
         b'b897541bdab3f28f4affc8445984ed4c09b71fde1f2919fc9647efac727c5de6'],'pin')
    for sub in ('beam_audit','port_audit','lens_audit','finite_audit','scalar_trial'):
        for m in (s/'near'/sub).glob('SHA256SUMS*'):
            for row in m.read_text().splitlines():
                h,rel=row.split('  ',1)
                z=(m.parent/rel).resolve()
                need(z.is_relative_to(s/'near')and sha(z.read_bytes())==h,rel)
    for module,pr in [('trim/transfer','d882dba616b1b14744d8bd1eff6a9d85446c2c5581de213288a7d1b5a17f0060'),
                      ('trim_s/freeze','c008e232e964dd67d96f6b2e1d1dab922ae544caacde00947c63b9f17f7e4182'),
                      ('reserve/stress','650711e86382a0bccce6d39f5424def2e2f69c9206632c4ab26153d4bd3d2d2d')]:
        need(c.call(module.split('/')[0]+'_lock','near/'+module+'.py check').split()[0].decode()==pr,module)
    def fixed(label,cmd,ref):
        expected=(ROOT/'controls'/ref).read_bytes()
        data=c.call(label,cmd)
        need(data==expected,'disagreement '+label)
        return json.loads(data)
    seals={}
    def rerun(label,cmd):
        c.call(label,cmd)
        seals[label]=compare(s/'work'/label,ROOT/'records'/label)
    def score(tag):
        src,old,new,count=CASES[tag]
        paths='work/'+src+' work/'+old
        rerun(old,P+'legacy.py '+paths)
        rerun(new,P+'joint.py '+paths+' work/'+new)
        x=get(s/'work'/new/'receipt.json')
        need(x['status']=='PASS' and x['counts']['queries']==count and x['counts']['grades']==18*count,'events '+new)
        if tag in ('trial','mix','controls'):
            fixed('paired_'+tag,'near/mirror/check.py check work/'+src+' work/'+new,'mirror-'+tag+'.json')
        suffix='ctrl'if tag=='controls'else tag
        t='t'+suffix
        r='r'+suffix
        rerun(t,'near/trim/grade.py work/'+src+' work/'+new+' work/'+t)
        rerun(r,'near/reserve/grade_last.py work/'+src+' work/'+t+' work/'+r)
    def checks():
        for label,cmd in [('trim_independent','trim_safety/check.py'),
                          ('trim_s_independent','trim_s_review/check.py --full'),
                          ('contacts','marked_probe/replay.py'+(' --full'if full else''))]:
            need(json.loads(c.call(label,'near/'+cmd).splitlines()[-1])['status']=='PASS',label)
    def deeper():
        for tag in (EXTRA if full else ['Apex','Higher']):
            src=CASES[tag][0]
            rerun(src,'near/'+EXTRA[tag][0]+' work/'+src)
            score(tag)
        review=json.loads(c.call('reserve_check','near/reserve_review/check.py --full work/adApex/streams.xz work/adHigher/streams.xz'))
        need(review['status']=='PASS'and review['optional']=='replayed','raw controls')
    def challenge():
        score('trial')
        r=fixed('reference',P+'second.py work/adTrial work/jtrial','adsecond.out')
        need(r['status']=='PASS','independent verdicts')
        c.call('projection','near/port_audit/test_port.py')
        pair=c.call('pair','near/port_audit/nearest_pair.py')
        need(pair.splitlines()[1:]==(s/'near/port_audit/NEAREST.txt').read_bytes().splitlines()[1:],'host-neutral nearest pair')
        fixed('controls',P+'roster.py','adcontrol4.out')
        cost='near/price_audit/'
        need(c.call('records',cost+'run.py records').strip()==b'4608 bound events','identity')
        for cmd,name in [('recount','recount'),('setup_review','setup_check'),('bounded_rom','rom_check'),
                         ('replay new','query_new'),('replay comparator','query_comparator')]:
            post=None
            if name=='recount':post=lambda x:x
            c.call(name,cost+'run.py '+cmd,expect=cost+name+'.json',norm=post)
    def mix():
        rerun('adA',P+'export.py A work/adA')
        rerun('adD',P+'export.py D work/adD')
        rerun('adMix',P+'export.py join work/adMix work/adA work/adD')
        score('mix')
    def grid():
        rerun('adGrid','near/mirror/grid.py work/adTrial work/adGrid')
        score('grid')
    def synthetic():
        rerun('adControls',P+'regressions.py work/adControls')
        score('controls')
    def originals():
        need(b'PASS original Cobalt byte replay' in c.call('originals','near/upstream/replay24.py --cobalt'),'source replay')
        c.call('rows','near/upstream/rows24.py',expect='near/upstream/rows24.json')
        c.call('local','near/upstream/local_seal_audit.py',expect='near/upstream/local_seal.json')
    rerun('adTrial',P+'export.py challenge work/adTrial')
    c.groups([mix,grid,originals,deeper,synthetic,challenge,checks] if full else [deeper,checks,challenge])
    if full:need(set(seals)=={p.name for p in (ROOT/'records').iterdir()},'unreplayed')
    if (s/'summarize.py').exists():
        c.call('tables',['summarize.py',str(s/'work' if full else ROOT/'records'),str(ROOT/'controls'),'work/newtables'])
        compare(s/'work/newtables',ROOT/'tables')
    for p in ('near/upstream','input/old','input/cobalt','input/astra'):verify(s/p)
    return dict(inputs=refs,regenerated=seals,artifacts=sum(seals.values()),
        method_decisions=sum(23*v[3]for v in CASES.values()if v[2]in seals),timing='recorded rounds summarized only')
if __name__=='__main__':main(run)
