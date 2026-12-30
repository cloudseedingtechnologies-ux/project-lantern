"""Horizon CPU verification from a private extraction. Never change the study or any earlier replay."""
from pathlib import Path
import sys,shutil,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,need,get,sha,verify
sys.path.insert(0,str(ROOT/'delivery10'))
import suite as S
R=ROOT/'records'
C=ROOT/'controls'
def match(d,want):
    names=files(want)
    need(names==files(d),('inventory',d.name))
    for k in names:need((d/k).read_bytes()==(want/k).read_bytes(),('content',d.name,k))
    return len(names)
def inputs():
    matched={name:verify(ROOT/name,coverage=name!='homogeneous_audit') for name in S.PEERS}
    h=ROOT/'homogeneous_audit'
    need({s[66:] for s in (h/'SHA256SUMS').read_text().splitlines()}=={s for s in files(h)if not s.startswith('medium/')and s!='SHA256SUMS'},'base proof inventory')
    matched['meter_speed/deliver']=verify(ROOT/'meter_speed/deliver')
    matched['portable']=verify(ROOT/'portable')
    need(matched['portable']['digest']==get(C/'kit-receipt.json')['manifest_sha256'],'kit pin')
    for k in files(ROOT/'portable'):
        if k.startswith('samples/')or k in ('expected.json','SHA256SUMS','README.md'):continue
        rel='delivery10/'+k if '/' not in k else k
        need((ROOT/rel).read_bytes()==(ROOT/'portable'/k).read_bytes(),k)
    last=None
    for p in sorted(ROOT.glob('snapshot[0-9]*')):
        if last:need(last in (p/'CHECKPOINT.md').read_text(),'chain')
        row=matched[p.name]=verify(p)
        last=row['digest']
    need(last is not None,'snapshot')
    need(sha((ROOT/'prior10/orbit.manifest').read_bytes())==get(ROOT/'prior10/orbit.json')['archive']['manifest_sha256'],'prior')
    need(sha((ROOT/'harbor15/lock.json').read_bytes())==get(ROOT/'intake.json')['last_inventory'],'last inventory')
    return matched
def run(c,full):
    components=inputs()
    tests={};table_counts={}
    work=c.dir/'work';log=c.dir/'logs'
    data=get(ROOT/'intake.json')
    groups=[c.panel]if c.panel else S.P15
    need(set(groups)<=set(S.P15),'panel name')
    status=c.call('freeze','harbor15/lock15.py check')
    need(status.decode().strip()==data['final_draw'],'freeze')
    def cp(k):
        if not (work/k).exists():shutil.copytree(R/k,work/k)
    def ctl(k,cmd):
        c.call(k,cmd,expect=C/(k+'.out'))
    def packet(k,cmd):
        c.call(k,cmd)
        tests[k]=match(work/k,R/k)
    def one(k):
        regen=full or bool(c.panel)
        for d,cmd in S.stages(k).items():
            if regen or d in ('tdvalley','havalley','tdbreakwater','habreakwater'):packet(d,cmd)
            else:cp(d)
    def tables(k):
        c.call(k,S.tables()[k])
        table_counts[k]=match(work/k,ROOT/'tables'/k)
    def job(f,*args):
        return lambda:f(*args)
    # Always check the original draw chain and the kit. No execution of failed historical scripts.
    c.call('smoke','portable/smoke.py',expect='portable/expected.json')
    intro=S.sources()
    def desired(k):
        if c.panel:return k in ({'main':['hreference','hwire'],'angles':['hannotated']}.get(c.panel,['pre'+c.panel]))
        return full or k in ('prevalley','prebreakwater')
    c.groups([job(ctl,k,v) for k,v in intro.items()if desired(k)])
    if c.panel:
        one(c.panel)
        c.call('physical',S.ref(c.panel))
        c.call('claims','after13/contact_check.py work '+c.panel)
    else:
        # Long historical shards launch first. No shared computation or thread-sensitive outputs.
        c.groups([job(one,k) for k in groups])
        for n in ('mtreserve','mtradial','hmain','hangles'):
            shutil.copytree(ROOT/'originals'/n,work/n)
        for k in ('clocks12','clocks13','rapidtime'):
            shutil.copyfile(C/(k+'.out'),log/(k+'.out'))
        target={'rtvalley','rtbreakwater','newcert','hide','valign','clock13report','prefixes'}
        jobs=[job(ctl,k,cmd)for k,cmd in S.controls().items()if full or k in target]
        jobs += [job(tables,k)for k in S.tables()if full or k in ('tab15','board')]
        if full:
            for n,cmd,wd,expected in S.claims():jobs.append(job(c.call,n,cmd,wd,expected))
            jobs.extend([job(c.call,'sky_controls','sky_referee/controls.py'),
                         job(c.call,'beam_peer','beam_pressure/deliver/verify.py')])
            for i,code in enumerate('abcdef'):
                cmd=S.controls()['turbo13'+code].replace('turbocheck.py','sprintcheck.py')
                jobs.append(job(ctl,'sprint'+str(i),cmd))
        jobs.extend([job(ctl,'balign','after13/valign.py work/fbreakwater logs/prebreakwater.out'),
                     job(ctl,'pairs15','harbor15/pairs.py work/fbreakwater'),
                     job(c.call,'panel15','harbor15/address_report.py work','.',C/'panel15.csv'),
                     job(ctl,'clock15',['meter_speed/deliver/bench.py','summarize',str(C/'bench15.out')])])
        c.groups(jobs)
        if sys.platform.startswith('linux'):
            p=json.loads(c.call('sprint_peer','meter_speed/deliver/verify_sprint.py'))
            for ref in get(ROOT/'meter_speed/deliver/evidence.json')['checks']:
                need(all(p[k]==ref[k]for k in ('counts','traces','sources','sprint','test')),'sprint peer')
        if full:need(set(tests)=={p.name for p in R.iterdir()},'record coverage')
    N=sum(get(R/('f'+k)/'receipt.json')['calls']for k in groups)
    for k in groups:
        b=get(R/('f'+k)/'receipt.json')
        need(b['files']=={k2:sha((R/('f'+k)/k2).read_bytes())for k2 in files(R/('f'+k))-{'receipt.json'}},k)
    return dict(components=components,artifacts=sum(tests.values()),stored_decisions=N,
        verification_groups=tests,table_matches=sum(table_counts.values()),table_groups=table_counts,
        scope_note=('Full regenerates all primary physical inputs and per-method ledgers, checks captured controls and recreates the comparison tables. '
        'Panel mode regenerates its panel and checks its physical calls and side evidence. Targeted mode checks all archived inputs, '
        'regenerates Tide and Harbor on Valley and Breakwater and recomputes the main study tables. Timings are historical.'))
if __name__=='__main__':main(run)
