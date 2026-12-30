"""One internally separated seven-bin draw. Replay only. No seed source here.
Use: python3 -IBS panel/run.py BASE NEW_FOLDER
"""
from pathlib import Path
from collections import Counter,defaultdict
import json,os,sys,lzma,hashlib,csv,itertools
os.umask(0o077)
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BASE=Path(sys.argv[1]).resolve()
DEST=Path(sys.argv[2]).resolve()
def need(x,what):
    if not x:raise ValueError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def pin(manifest,where):
    for ln in manifest.read_text().splitlines():
        h,k=ln.split('  ',1)
        need(sha((where/k).read_bytes())==h,'pin '+k)
def put(path,b):
    with path.open('xb') as f:
        f.write(b);f.flush();os.fsync(f.fileno())
    need(path.read_bytes()==b,'reread')
def write(name,r):
    put(DEST/name,dump(r)+b'\n')
def lines(name,gen):
    p=DEST/(name+'.jsonl.xz')
    h=hashlib.sha256();count=0
    with lzma.open(p,'xb',preset=3) as f:
        for v in gen:
            b=dump(v)+b'\n';h.update(b);f.write(b);count+=1
    h2=hashlib.sha256()
    for b in lzma.open(p):h2.update(b)
    need(h2.digest()==h.digest(),'readback '+name)
    return dict(count=count,content=h.hexdigest(),stored=sha(p.read_bytes()))
def get(name):
    with lzma.open(DEST/(name+'.jsonl.xz')) as f:yield from map(json.loads,f)

need(not DEST.exists() and DEST.parent.is_dir() and not any(DEST.is_relative_to(x) for x in (BASE,ROOT)),'new external folder')
need(sha((BASE/'SHA256SUMS').read_bytes())=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d','base identity')
pin(BASE/'SHA256SUMS',BASE)
pin(HERE/'POLICY',ROOT)
pin(HERE/'LOCK',ROOT)
pin(HERE/'DRAW',ROOT)
DEST.mkdir(mode=0o700)
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT/'contact'),str(BASE/'example'),str(BASE/'scripts'),str(BASE/'post'),str(BASE/'independent')]
import generate,trial,referee,directed,centered,expanded,one_more,moment,integral_reader,single,audit,square
from contact import split as packed
from intake import verify,extract
need(Path(generate.__file__).resolve()==HERE/'generate.py' and Path(packed.__file__).resolve()==ROOT/'contact/split.py','module paths')
seed=bytes.fromhex((HERE/'SEED').read_text().strip())
need(len(seed)==32,'seed')
src=DEST/'v29'
v29,_=verify(BASE/'input/archives/Lantern_v2_9_Portable.zip','3bafa5d6e4c130f0e8fb4f5c4ee072b726af4a9b46f459ec02caa8439d0368e9',179)
extract(v29,src);del v29
# Remove the alternative split module's directory before loading v2.9 dependencies.
sys.path.remove(str(ROOT/'contact'))
old,rom,patch,*unused=trial.bind(src)
image=(BASE/'scripts/series.bin').read_bytes()
need(image==centered.provision(),'common image')
tables=audit.tables()
methods=['astra','tiny','expanded','step','moment','centered','single','square','split','integral']
prior=set();oriented=set()
with lzma.open(BASE/'evidence/series/series.csv.xz','rt') as f:
    for row in csv.DictReader(f):
        prior.add(row['key']);oriented.add(row['bank'])
for tag in ('fourth','fifth'):
    with lzma.open(BASE/'evidence'/tag/'inputs.jsonl.xz') as f:
        for row in map(json.loads,f):prior.add(row[0]);oriented.add(row[5])
prior.update(x['key'] for x in json.loads((BASE/'post/controls.json').read_bytes())['stress']['selected'])
with lzma.open(ROOT/'records/physical.jsonl.xz') as f:
    for row in map(json.loads,f):
        prior.update(z[0] for z in row[-1])
for row in json.loads((ROOT/'contact/pressure.json').read_bytes())['records']:prior.add(row['key'])
overlap=Counter()
def inputs():
    prev=set();prev_o=set()
    for i,(family,index,t,rows) in enumerate(generate.cases(BASE,seed)):
        need(type(index) is int and index==i and type(t) is int and abs(t)<=1<<149 and isinstance(family,str),'input contract')
        b=trial.stream.build(rows)
        need(b==referee.make_bank(rows),'bank')
        key=trial.key(t,rows);okey=trial.oriented(t,b)
        for reason,test in [('earlier_key',key in prior),('earlier_oriented_compared',okey in oriented),
                            ('same_panel_key',key in prev),('same_panel_oriented',okey in prev_o)]:
            if test:overlap[reason]+=1
        prev.add(key);prev_o.add(okey)
        yield key,family,index,t,rows,okey

def packed_record(q,rule):
    return [trial.words(q[0]),q[1],rule,sha(dump(q))]
def candidates():
    for key,group,i,t,rows,okey in get('inputs'):
        bank=trial.stream.build(rows)
        need(key==trial.key(t,rows) and okey==trial.oriented(t,bank),'paired inputs')
        aa=old.decide(bank,t,rom)
        pp=patch.smallbank(bank,t) if 0<abs(t)<=16 else aa
        raw=dict(astra=packed_record(aa,'base'),tiny=packed_record(pp,'tiny' if pp is not aa else 'base'))
        traces={}
        for label,fn in [('expanded',expanded),('step',one_more),('moment',moment),('centered',centered),
                         ('single',single),('split',packed),('integral',integral_reader)]:
            q=fn.decide(bank,t,image,*([tables] if label in ('single','split','integral') else []))
            raw[label]=packed_record(q,q[8])
            if label=='single':
                tag,z=square.complete(q,t)
                raw['square']=[trial.words(q[0]),tag,'square' if tag!=q[1] else q[8],sha(dump([q,z]))]
            if label in ('centered','integral'):traces[label]=q
        need(set(methods)==set(raw),'method roster')
        yield key,i,raw,traces
def truth():
    # Reads original inputs only.
    for key,group,i,t,rows,okey in get('inputs'):
        bank=referee.make_bank(rows)
        sol=referee.solve(bank,t)
        ref_code=trial.words(sol['words'])
        try:
            alt,ties,v,_,_=directed.solve(t,rows)
        except ValueError as ex:
            if not str(ex).startswith('unresolved'):raise
            second='open '+str(ex)
        else:
            eq=v in ('zero','equality')
            need(alt==ref_code and ties==len(sol['proof']['ties']) and (v!='impossible_for_vector')==sol['feasible'] and
                 eq==sol['equality'] and (v=='zero')==sol['zero'],'independent grade disagreement')
            second='matched'
        yield key,i,sol,second
def grade():
    tally=defaultdict(Counter);allrows=[];cases=[];changes=defaultdict(Counter)
    by=defaultdict(lambda:defaultdict(Counter));counts=Counter();terms=Counter()
    for x,y,z in itertools.zip_longest(get('inputs'),get('raw'),get('truth')):
        k,g,i,t,rows,o=x
        need(k==y[0]==z[0] and i==y[1]==z[1],'identity')
        bank=referee.make_bank(rows)
        raw,traces=y[2:]
        target,second=z[2:]
        right='YES' if target['feasible'] else 'NO'
        correct=trial.words(target['words'])
        counts['calls']+=1;counts[right]+=1;counts['second '+second]+=1
        counts['ties']+=len(target['proof']['ties'])
        counts['equality_nonzero']+=int(target['equality'] and not target['zero'])
        counts['zero']+=int(target['zero'])
        record={'index':i,'key':k,'group':g,'tick':t,'true':right,'second':second,'bits':target['bits'],
            'ties':len(target['proof']['ties']),'equality':target['equality'],'zero':target['zero']}
        for name in methods:
            code,answer,rule,identity=raw[name]
            need(len(code)==256 and answer in ('YES','NO','HOLD'),'proposal')
            diff=sum(code[j:j+4]!=correct[j:j+4] for j in range(0,256,4))
            decision=target['feasible']
            if diff:
                decision=referee.solve(bank,t,[int(code[j:j+4],16) for j in range(0,256,4)])['delivered_pass']
            outcome=answer if (answer!='YES' or decision) and (answer!='NO' or not target['feasible']) else 'wrong_'+answer
            tally[name][outcome]+=1
            tally[name]['different_words_'+answer]+=diff
            tally[name]['different_vectors_'+answer]+=bool(diff)
            by[g][name][outcome]+=1
            changes[name][raw['centered'][1]+'_'+answer]+=1
            record[name]=answer;record[name+'_diff']=diff;record[name+'_rule']=rule
            if outcome!=answer or (name=='integral' and answer=='HOLD'):
                cases.append([k,i,name,outcome,right,rule])
        proof=traces['integral'][-1]
        terms[('h'+str(proof[0])+'_'+proof[2][1]) if proof else 'bypass']+=1
        for method,r in traces.items():
            need(sha(dump(r))==raw[method][3],'trace hash')
        allrows.append(record)
    need(len(allrows)>0,'empty')
    import io
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(allrows[0]),lineterminator='\n')
    w.writeheader();w.writerows(allrows)
    put(DEST/'matrix.csv',out.getvalue().encode())
    return dict(counts=counts,outcomes=tally,by_family=by,center_to_method=changes,integral_test=terms,
               exceptions=cases,overlap=overlap,matrix_sha256=sha((DEST/'matrix.csv').read_bytes()))

inp=lines('inputs',inputs())
write('INPUT',inp)
raw=lines('raw',candidates())
need(inp['count']==raw['count'],'prediction count')
write('PREDICTIONS',raw)
ref=lines('truth',truth())
need(inp['count']==ref['count'],'truth count')
write('REFERENCE',ref)
report=grade()
write('result.json',report)
pin(HERE/'DRAW',ROOT);pin(HERE/'LOCK',ROOT);pin(HERE/'POLICY',ROOT)
print(json.dumps(dict(seed_sha256=sha(seed),inputs=inp,raw=raw,truth=ref,report=sha(dump(report)+b'\n')),sort_keys=True,indent=2))
