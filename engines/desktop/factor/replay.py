"""Offline replay of the scalar Factor experiment. Never modifies the source."""
from pathlib import Path
import json,sys,zipfile,shutil,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,verify,files,need,get,sha
PARENT='Lantern-Desktop-Port32-v1.0.0'
PIN='cd091315201b018f2acfe3d3e651142b0d44ca297594e666925378acf73f753b'
CHAIN=[
 ('refill/pin','f5e3cd9af5103a6d54fdde8b5c43afc71f2f591d91740dd1bbc2466e62890aac','656859f04a136ed827a6f1f18ab6f1400b42387525bd1f04c46b5369bab8f473'),
 ('duplex/pin_duo','079d4be5ba1a2b8324b4354d00739367bccbb3ea1a832d19bc31cca5f20478ff','2e017e197bc8fc9b77af819a143e9d054ed67655c45d6d87cc461a53e4833bed'),
 ('factor/pin_factor','9f2839b83b31cf59a6de841525ed484bf3b7be5df459127d39a1069162612f72','a238e17611a3133813d58888a53d8fdfd0ec3d317c313470a7cd4f2c86f585e2'),
 ('midpoint/pin_side','8a09785239c6c68c62381a4ebbf5ff27cfbc99a1b7b8a7f048e7c83691cfb6ca','de82aaa72fdb0210a7029d34c28c3e18409321e511ca285169ac931afa45131b')]
PREVIOUS=dict(trial='Trial',grid='Grid',mix='Mix',ctrl='Controls',Witness='Witness',Low='Low',Marked='Marked',Again='Again',Higher='Higher',Apex='Apex')
DRAWS=dict(Four=(0,'newfour'),All=(0,'all32'),Seal=(1,'sealed4'),SealGrid=(1,'sealed32'),Relay=(2,'relay4'),RelayGrid=(2,'relay32'),Side=(3,'side32'))
def match(a,b):
    need(files(a)==files(b),('inventory',b.name))
    for k in files(a):need((a/k).read_bytes()==(b/k).read_bytes(),('different',a.name,k))
    return len(files(a))
def restore(d):
    src=d/'source';archive=src/(PARENT+'.zip')
    need(archive.stat().st_size==81437788 and sha(archive.read_bytes())==PIN,'parent ZIP digest')
    need(archive.with_suffix('.zip.sha256').read_text()==PIN+'  '+archive.name+'\n','parent checksum')
    report=get(src/(PARENT+'-verification.json'))
    need(report['archive']['sha256']==PIN and report['verification']=='PASS','parent receipt')
    with zipfile.ZipFile(archive)as z:
        names=z.namelist()
        need(len(names)==len(set(k.casefold()for k in names))==517 and z.testzip()is None,'parent CRC')
        for item in z.infolist():
            name=item.filename
            need(name.startswith(PARENT+'/') and not set(name.split('/'))&{'','.','..'}
                and '\\'not in name and item.external_attr>>16==0o100600,'regular member')
            p=d/name;p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb')as w:w.write(z.read(name))
    old=d/PARENT
    meta=verify(old)
    need(meta['files']==516 and meta['digest']==report['archive']['manifest_sha256'],'parent verification')
    for k in ['near','input','study','halo','referee','challenge','freeze.json','seed.json','MISSION.md','PREREG.md']:
        x=old/k
        if k=='near':
            for v in x.iterdir():
                target=d/k/v.name
                need(not target.exists(),'source collision')
                if v.is_dir():shutil.copytree(v,target)
                else:shutil.copyfile(v,target)
        elif x.is_dir():shutil.copytree(x,d/k)
        else:shutil.copyfile(x,d/k)
    return meta
def run(c,full):
    d=c.dir;parent=restore(d)
    receipts=[json.loads(x)for x in c.call('intake','study/intake.py').splitlines()]+c.unpack()
    c.call('parent_freeze','study/freeze.py check')
    for k,p,t in CHAIN:
        need(c.call(k.split('/')[0]+'_pin','near/'+k+'.py check').decode().split()==[p,t],k)
    tallies={}
    def check(key):
        tallies[key]=match(d/'work'/key,ROOT/'records'/key)
    def exact(label,command,path):
        need(c.call(label,command)==(ROOT/'controls'/path).read_bytes(),'changed '+label)
    def generate(t):
        if t=='Fixed':args='near/zero/fixtures.py'
        else:
            index,mode=DRAWS[t]
            args='near/'+CHAIN[index][0]+'.py '+mode
        c.call('input_'+t,args+' work/ad'+t)
        check('ad'+t)
    c.groups([lambda t=t:generate(t) for t in list(DRAWS)+['Fixed']])
    base=PARENT+'/records/'
    prior=' '+base+'adApex/streams.xz '+base+'adHigher/streams.xz'
    def reviews():
        for folder,key in [('refill_review',''),('peak_review',''),('refill_price',' --full')]:
            c.call(folder,'near/'+folder+'/check.py'+key+prior)
        for folder in ('duplex_review','factor_review','side_review','slim_constants','zero_review','relay_cost'):
            c.call(folder,'near/'+folder+'/check.py'+(' --sources' if folder=='slim_constants'else ''))
    def controls():
        exact('refill_panel','near/refill_panel/check.py --parents --streams work/adFour','pilot5.out')
        exact('refill_corners','near/refill_panel/witness.py work/adFour','raw5.out')
        exact('duplex_panel','near/duplex_panel/check.py work/adSeal','duplex-check.json')
        exact('duplex_corners','near/duplex_panel/witness.py work/adSeal','paired-check.json')
        for folder,tag in [('relay_panel','Relay'),('side_panel','Side')]:
            verify(d/'near'/folder)
            for k in ['verify','controls']:
                c.call(folder+'_'+k,k+'.py',cwd='near/'+folder,expect=k+'.log')
            exact(tag+'_corners','near/'+folder+'/verify.py work/ad'+tag+(' --full'if tag=='Side'else''),'ref'+tag+'.out')
        verify(d/'near'/'zero_panel')
        c.call('zero_panel','verify.py',cwd='near/zero_panel',expect='verify.log')
    def execute(tag):
        old=tag in PREVIOUS
        root=base if old else 'work/'
        src=root+'ad'+PREVIOUS.get(tag,tag)
        joint=root+('ja'if tag=='mix'else'j'+tag)
        def create(label,script,args):
            dst=label+tag
            c.call('r_'+dst,'near/'+script+'.py '+args+' work/'+dst)
            check(dst)
            return 'work/'+dst
        if tag not in ('Side','Fixed'):
            if not old:
                legacy=create('leg','paired/legacy',src)
                joint=create('j','paired/joint',src+' '+legacy)
                tr=create('t','trim/grade',src+' '+joint)
                res=create('r','reserve/grade_last',src+' '+tr)
            else:res=root+'r'+tag
            fr=create('f','refill/compare',src)
            create('c','refill/qualify',src+' '+res+' '+fr)
            direct=create('d','duplex/grade_duo',src)
            before=create('y','factor/evaluate',src+' '+direct)
            create('bm','factor/matched',src+' '+joint)
        else:before=None
        c.call('r_z'+tag,'near/midpoint/grade_side.py '+src+' work/z'+tag+(' '+before if before else''))
        check('z'+tag)
        create('w','zero/grade_zero',src+' work/z'+tag)
    if full:
        tags='All SealGrid RelayGrid mix grid Four Seal Relay ctrl Marked Again trial Witness Low Higher Apex Side Fixed'.split()
    else:tags=['Side','Fixed']
    c.groups([reviews,controls]+[lambda tag=t:execute(tag)for t in tags])
    if full:need(set(tallies)=={p.name for p in (ROOT/'records').iterdir()},'unreplayed records')
    rec=d/'work' if full else ROOT/'records'
    need(verify(d/'setup5')['digest']=='d4f076bc0e1ac6feabd0135072bee5b34c49974628c2ac5c8187bf6424331001','setup digest')
    c.call('setup_audit',['setup5/check.py',PARENT+'/records',str(rec)],expect='setup5/receipt.json')
    need(verify(d/'continuation')['files']>=3,'continuation')
    c.call('independent_tests',['-c','import sys,runpy;sys.path.insert(0,"review5");runpy.run_path("review5/test_check.py",run_name="__main__")'])
    c.call('independent',['review5/check.py',PARENT+'/records',str(rec)],expect='review5/receipt.json')
    for path in ('near/factor/relay.py','near/factor/kernels.py','near/slim_constants/compact.py',
                 'halo/arithmetic.py','near/midpoint/side.py','near/zero/zero102.py'):
        need((d/path).read_bytes()==(d/'portable'/Path(path).name).read_bytes(),'kit module '+path)
    if (d/'summarize.py').exists():
        c.call('tables',['summarize.py',PARENT, str(d/'work' if full else ROOT/'records'),str(ROOT/'controls'),'work/regenerated'])
        tables=match(d/'work'/'regenerated',ROOT/'tables')
    else:tables=0
    if (d/'portable').exists():
        c.call('demo','demo.py --self-test',cwd='portable',expect='expected.json')
        c.call('sample_check','examples.py',cwd='portable',expect='examples.json')
    return dict(artifacts=sum(tallies.values()),verification_groups=tallies,table_matches=tables,
        parent=parent,source_inputs=receipts,scope_note='Parent release hashes checked. Independent new studies replayed as listed. Timings are recorded observations.')
if __name__=='__main__':main(run)
