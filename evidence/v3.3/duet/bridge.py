"""Frozen Desktop arithmetic on the new Lantern draw. Experimental, no network."""
from pathlib import Path
from collections import Counter
import ast,csv,hashlib,io,json,runpy,sys,time,statistics,types
P=Path(__file__).resolve().parent
R=P/'src'
L=P.parent/'lantern'
def need(x,m):
    if not x:raise ValueError(m)
def H(x):return hashlib.sha256(x).hexdigest()
def valid():
    f=(P/'frozen.json').read_bytes()
    need(H(f)=='a16c8a71e7125f2538699431f509fa9dbc33a3a8e12cd749e148c8b58df2d63d','method lock')
    for k,h in json.loads(f).items():need(H((P/k).read_bytes())==h,k)
    b=(L/'draw.json').read_bytes()
    need(H(b)=='688311691fb4f908dd2a16fda1bbae6b5b6af1da9f3ec24ea26909381a2b3abd','draw')
    f=(L/'freeze.json').read_bytes()
    need(H(f)==json.loads(b)['freeze'],'Lantern lock')
    need(H((L/'fresh/generate.py').read_bytes())==json.loads(f)['fresh/generate.py'],'generator')
valid()
sys.path[:0]=[str(R/x) for x in ('duet8','eager6','delivery8')]
import duet as d,fees,eager,eager_meter,binding,bill
from meter import Meter
def fused():
    """Only the four original zero-mask helpers. Skip unrelated historical runner imports."""
    f=R/'delivery8/fused.py'
    mod=ast.parse(f.read_bytes())
    mod.body=[n for n in mod.body if isinstance(n,ast.FunctionDef)and n.name in ('_fused','compute','counter','profile')]
    need(len(mod.body)==4,'helpers')
    funcs=dict(__file__=str(f),d=d,Path=Path,ast=ast,bill=bill,need=need,Meter=Meter)
    exec(compile(mod,str(f),'exec'),funcs)
    return funcs['compute'],funcs['profile'],funcs['counter']()
fuse,profile,fmeter=fused()
M=('EagerReuse','Duet','DuetLocal','Fused')
def cases():
    b=json.loads((L/'draw.json').read_bytes())
    return list(runpy.run_path(str(L/'fresh/generate.py'))['streams'](bytes.fromhex(b['seed'])))
def truth():
    d={}
    for row in csv.DictReader((L/'fresh/truth.csv').read_text().splitlines()):
        k=row['raw'],int(row['q'])
        need(k not in d,'duplicate')
        d[k]=row['verdict'],tuple(int(x,16)for x in row['words'].split()) if row['verdict']=='YES'else ()
    return d
def seal(m,raw,session):
    if m=='EagerReuse':return eager.seal(raw)
    if m=='Fused':return fuse(raw,session.public)
    return d.Client(raw,m,session if m=='Duet'else None).packet
def output(packet,order):
    c=types.SimpleNamespace(packet=packet)
    return [d.zero102.SignedReceiver.ask(c,q)for q in order]
def tick(answers):return [(v.outcome,v.words)for v in answers]
def csvtext(rows):
    stream=io.StringIO()
    w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return stream.getvalue()
def pure():
    labels=truth()
    old=(P/'desktop-raw-hashes.txt').read_text().splitlines()
    need(len(old)==len(set(old))==1775,'history')
    bag={};new=set()
    tests=Counter()
    rows=[]
    session=d.Session()
    need(H(session.public)=='2c9bb376ad7f7032b96cbdeb0b073e36f20e612569fcfaea711942258f28a518','steps')
    stats={m:Counter()for m in M}
    issued=set()
    for name,family,raw,order in cases():
        uid=H(raw)
        need(len(raw)==20480 and uid not in new and uid not in old,'overlap')
        new.add(uid)
        ref=eager.seal(raw);pid=H(ref)
        bag.setdefault(pid,[]).append(uid)
        need(len(ref)==15872 and not any(ref[8192:]),'packet')
        oldbill=eager_meter.measure(raw)
        pairs={}
        for m in ('Duet','DuetLocal'):
            t,b=fees.setup(raw,m,session.public if m=='Duet' else None)
            need(t==ref and b['setup']==fees.price(b['base_units'])+fees.price(b['core_units']),'meter')
            pairs[m]=b
        j,mask,save=profile(raw,fmeter)
        need(j==oldbill['keys'] and mask==oldbill['mask'] and save==5*j*mask.bit_count(),'fused cost')
        ff=31002+4*j if mask==15 else pairs['Duet']['setup']-save
        pin,client=binding.build(raw,session)
        need(pin['packet']==pid and pin['raw']==uid,'pin')
        other=raw[10:]+raw[:10]
        need(binding.check(raw,ref,'Duet',session,pin).packet==ref,'valid original')
        tests['original']+=1
        if other!=raw:
            need(seal('Duet',other,session)==ref,'alias')
            tests['alias']+=1
            try:binding.check(other,ref,'Duet',session,pin)
            except ValueError:tests['swap_rejected']+=1
        try:binding.check(raw,ref,'DuetLocal',session,pin)
        except ValueError:tests['method_rejected']+=1
        expect=[];online=Counter()
        for q in order:
            expected=labels.pop((uid,q))
            t=client.paid(q)
            z,w=t['outcome'],t['words']
            need((z,w)==expected and not t['denied']and t['credits']<=24576 and t['pages']==1 and t['attempts']<=2 and t['rom_bytes']==0,(name,q,'status'))
            online.update({z:1,'credits':t['credits'],'calls':1,'divisions':t['units'].get('FloorDiv',0)})
            online['peak']=max(online['peak'],t['credits'])
            expect.append(expected)
        totals={}
        for m in M:
            packet=seal(m,raw,session)
            need(ref==packet and tick(output(packet,order))==expect,('raw results',name,m))
            b=pairs.get(m,pairs['Duet'])
            setup=oldbill['credits']if m=='EagerReuse'else ff if m=='Fused'else b['setup']
            init=1316 if m in ('EagerReuse','DuetLocal')else d.pg.INIT
            public=oldbill['public_reads']*83 if m=='EagerReuse'else b['public_read']
            radix=0 if m=='EagerReuse'or(m=='Fused'and mask==15)else b['radix']
            row=dict(name=name,family=family,raw=uid,packet=pid,method=m,keys=j,mask=mask,setup=setup,init_once=init,
                public=public,radix=radix,online=online['credits'],calls=online['calls'],yes=online['YES'],excluded=online['IMPOSSIBLE'],
                hold=online['HOLD'],peak=online['peak'],reads=len(raw)+public+512*online['calls'],packet_writes=len(packet),
                hash_input=len(raw)+len(packet))
            rows.append(row)
            a=stats[m]
            for k in ('setup','public','online','calls','yes','excluded','hold','reads','packet_writes','hash_input','radix'):
                a[k]+=row[k]
            a['init']=init;a['peak']=max(a['peak'],online['peak'])
            totals[m]=setup
        for m in M:
            for base in ['EagerReuse','Duet']:
                n=totals[m]-totals[base]
                stats[m][('cheaper_'if n<0 else 'tied_'if n==0 else 'costlier_')+base]+=1
    need(not labels and len(new)==96 and tests['method_rejected']==96 and tests['alias']==tests['swap_rejected'],'counts')
    for m,a in stats.items():a['cold']=a['setup']+a['online']+a['init']
    results=dict(methods=stats,streams=len(new),prior_overlap=0,natural_alias_groups=sum(len(v)>1 for v in bag.values()),distinct_packets=len(bag),controls=tests,truth_hash=H((L/'fresh/truth.csv').read_bytes()))
    return csvtext(rows),json.dumps(results,sort_keys=True,indent=2)+'\n'
if __name__=='__main__':
    a,b=pure()
    print(b)
    for f,c in [('records.csv',a),('summary.json',b)]:
        with (P/f).open('x') as w:w.write(c)
