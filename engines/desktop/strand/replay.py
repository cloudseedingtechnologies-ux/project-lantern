"""Strand 1.0.0 • two local draws. Use an immutable extraction and new scratch path."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import main,ROOT,files,need,get,sha,verify
R=ROOT/'records'
C=ROOT/'controls'
PRIOR=['old','new','scoreB','aB','bB']
PINS=['eb8ed11fa99b8a10e3f69b08129352447c4ec432d44b229b9c46c785d60891ed','99e586ab3921de7396e2a9dde0e816fbfb500a005391067ef1e55c7fcb7be4fb',
      '39ebac6c12c125d30d2fe54db193cf40340309a54abc7a6de7e54c207434bdee','fb994dfd4cf1fd048547ab757d2368f655a70906b00a9f72b45d9b2c55a8d2ee']
def match(a,b):
    inv=files(a)
    need(inv==files(b),('inventory',b.name))
    for k in inv:need((a/k).read_bytes()==(b/k).read_bytes(),('comparison',b.name,k))
    return len(inv)
def sources():
    h=ROOT/'source'
    stem='Lantern-Desktop-Demand-v1.0.0'
    ref=get(h/(stem+'-verification.json'))
    expected=ref['archive']
    need(expected['sha256']=='acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8' and
        sha((h/'Demand.SHA256SUMS').read_bytes())==expected['manifest_sha256']and
        sha((h/(stem+'.zip.sha256')).read_bytes())==ref['sidecar_sha256'],'parent')
    prior={x[66:]:x[:64]for x in (h/'Demand.SHA256SUMS').read_text().splitlines()}
    n=0
    for tag in PRIOR:
        f=R/tag
        names=files(f)
        prefix='records/'+tag+'/'
        need({prefix+x for x in names}=={k for k in prior if k.startswith(prefix)},'names')
        for k in names:
            need(prior[prefix+k]==sha((f/k).read_bytes()),'evidence')
            n+=1
    for tag in ('demand_ref','eager6','demand_panel','demand_ceiling','fold_panel','strand_panel','pair_audit','fold_audit','strand_audit',
        'moment_proof','moment_judge','negative_search','continuation','portable'):
        verify(ROOT/tag)
    for p in files(ROOT/'portable'):
        if p.startswith(('demand6/','strand7/','fold7/')):
            need((ROOT/'portable'/p).read_bytes()==(ROOT/p).read_bytes(),p)
    return n
def run(c,full):
    inherited=sources()
    tests={}
    def same(key):tests[key]=match(c.dir/'work'/key,R/key)
    for j,(program,folder)in enumerate([('fold7/lock.py','fold7'),('strand7/sealpin.py','strand7')]):
        s=get(ROOT/folder/'draw.json')['seed']
        need(c.call('freeze'+str(j),[program,'check'])==(' '.join([s,*PINS[2*j:2*j+2]])+'\n').encode(),'commit')
    def dx():
        c.call('pairs','pair_audit/check.py',expect='pair_audit/receipt.json')
        c.call('price','fold_audit/check.py',expect='fold_audit/receipt.json')
        c.call('wire','strand_audit/check.py',expect='strand_audit/receipt.json')
        c.call('kit','portable/demo.py --self-test',expect='portable/expected.json')
        c.call('larger',['challenge.py',str(R)],expect=C/'break7.json')
    def counts():
        c.call('negative','negative_search/check_negative.py',expect='negative_search/negative.json')
        c.call('judge','moment_judge/check.py',expect='moment_judge/receipt.json')
        c.call('general','moment_proof/check.py')
    def tables():
        c.call('join',['summary.py',str(ROOT),'work/tables'])
        match(c.dir/'work/tables',ROOT/'tables')
    def challenge(second):
        if second:
            home,design,tag,base,short,ref='strand7','strand_panel','snew','sbaseA','sgroups','struth'
        else:
            home,design,tag,base,short,ref='fold7','fold_panel','panel7','base7a','groups7','truth7'
        seed=get(ROOT/home/'draw.json')['seed']
        cmd=[design+'/verify.py','--seed',seed]
        c.call(short,cmd,expect=C/(short+'.json'))
        c.call(ref,cmd+['--targets'],expect=C/(ref+'.json'))
        inp='work/'+tag
        c.call(tag,[home+'/intake.py',inp]);same(tag)
        c.call(base,['demand6/run.py',inp,'work/'+base,'0','1']);same(base)
        prog='strand7/gridcontrol.py'if second else'fold7/grade.py'
        k='s7grid'if second else'score7a'
        c.call(k,[prog,inp,'work/'+base,'work/'+k,'logs/'+ref+'.out']);same(k)
        m='s7final'if second else's7first'
        c.call(m,['strand7/grade.py',inp,'work/'+base,'work/'+m]+(['logs/'+ref+'.out']if second else []));same(m)
    def legacy(folder,first,second):
        inp='new'if folder=='scoreB'else'old'
        for tool,name in [('fold7',first),('strand7',second)]:
            c.call(name,[tool+'/grade.py',str(R/inp),str(R/folder),'work/'+name]);same(name)
    steps=[lambda:challenge(True),lambda:challenge(False),dx,counts,tables]
    if full:steps=[lambda:legacy('aB','old7a','s7a'),lambda:legacy('bB','old7b','s7b')]+steps+[lambda:legacy('scoreB','prior7','s7prior')]
    c.groups(steps)
    if full:need(set(tests)|set(PRIOR)=={x.name for x in R.iterdir()},'coverage')
    return dict(stored_decisions=18784*11,table_matches=len(files(ROOT/'tables')),artifacts=sum(tests.values()),
        verification_groups=tests,prior_bound_files=inherited,scope_note='Offline. Two fresh-draw campaigns plus joins. Full adds six historical comparator ledgers over five inherited, manifest-verified input groups. Clocks are recorded observations.')
if __name__=='__main__':main(run)
