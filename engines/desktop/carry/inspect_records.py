"""Check sealed packet identities, event hashes, charges and all cross-stage joins.
Independent from the producers. Byte checks alone cannot establish correctness.
"""
import os,sys,io,json,csv,lzma,hashlib
from pathlib import Path
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
PRICE=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,BitAnd=1,abs=1,min=1,max=1,
           bit_length=1,Compare=1,isqrt=64,rom=4,wide=2)
D=('Quartz','Plus','Band','Ridge','Direct','Envelope','Moments','Short','NoExceptions','Wedge')
H=('Lite','Halo','Jump','Key480','Axis480','Prism')
R=('RayGuard',)
C=('Carry',)
SPINE={'hhistory':'dirhistory','hdev':'dircontrols','hfresh':'dirfresh','chistory':'hhistory','cdev':'hdev',
       'cfresh':'hfresh','cblind':'hblind','guardfresh':'hfresh','guardblind':'hblind'}
SPINE.update({'s'+n:'c'+n for n in ('history','fresh','dev','blind','witness','quest')})
def expected(k):
    if k.startswith('s'):return ('Split',)
    if k.startswith('dir'):return D
    if k.startswith('guard'):return R
    if k.startswith('h'):return D+H if k=='hblind'else H
    return D+H+R+C if k in ('cwitness','cquest')else C
def load(d,k):
    a=d/k
    if a.is_file():return a.read_bytes()
    return lzma.decompress((d/(k+'.xz')).read_bytes())
def prior(d):
    cols=io.StringIO(load(d,'ledger.csv').decode(),newline='')
    seals=load(d,'builds.jsonl').splitlines()
    return csv.DictReader(cols), iter(seals)
def label(w):
    need(len(w)in(0,4)and all(type(i)is int and 0<=i<65536 and (i&32767)<32640 for i in w),'words')
    return ' '.join('%04x'%x for x in w)
def event(x):
    act=x['outcome'];w=label(x['words'])
    need(act in('YES','HOLD','IMPOSSIBLE') and bool(w)==(act=='YES') and
         x['status']==('YES'if w else'HOLD'),'decision')
    need(x['credits']==sum(PRICE[k]*n for k,n in x['units'].items())<=24576 and
         all(type(v)is int and v>=0 for v in x['units'].values()),'budget')
    need(x['attempts']<=10 and len(x['visits'])<=15 and all(1<=i<=31 for i in x['visits']) and x['opens']==[],'access')
    return (act,w,str(x['credits']),str(len(x['visits'])),str(x['rom_bytes']),str(x['attempts']),x['trace'][-1]['action'])
def audit(d):
    key=d.name;wanted=expected(key)
    info=json.loads((d/'summary.json').read_bytes())
    need(info['status']=='PASS'and tuple(info.get('archived',info.get('methods',R)))==wanted,'method set')
    need(set(info['digests'])=={'events.jsonl.xz','ledger.csv','builds.jsonl','packets.bin.xz'},'inventory')
    for name,h in info['digests'].items():need(sha(load(d,name))==h,name)
    rows,seals=prior(d);ancestor=SPINE.get(key)
    if ancestor:
        other=d.parent/ancestor
        oldrows,oldbuilds=prior(other)
        need(info.get('prior',info.get('comparators'))==sha((other/'summary.json').read_bytes()),'parent')
    seen=set();seenbuild=set();decisions=Counter();n=total=0
    fields=('vote','actual','cost','visits','rom','tries','action')
    with lzma.open(d/'events.jsonl.xz','rb')as f, lzma.open(d/'packets.bin.xz','rb')as stream:
        for buildline in seals:
            packet=sha(buildline);build=json.loads(buildline)
            if ancestor:
                prev=next(oldbuilds)
                need(build['prior']==sha(prev),'wrong seal')
                earlier=json.loads(prev)
                for k in ('panel','name','raw','family','queries'):need(build[k]==earlier[k],'prior stream '+k)
                if wanted!=R:
                    need(build['targets']==earlier['targets'],'targets')
                    for m,t in earlier['trees'].items():
                        need(t==build['trees'][m]and build['charges'][m]==earlier['charges'][m],'prior packet')
            if wanted!=R:need(sha(stream.read(20480))==build['raw'],'physical rows')
            for m in wanted:need(sha(stream.read(15872))==(build['tree']if wanted==R else build['trees'][m]),'tree')
            u=(build['panel'],build['name'])
            need(u not in seenbuild,'stream collision');seenbuild.add(u)
            for ix in range(1,build['queries']+1):
                row=next(rows);line=next(f)
                need(line.endswith(b'\n')and sha(line[:-1])==row['event']and row['seal']==packet,'seal mismatch')
                data=json.loads(line);body=data.pop('body')
                if wanted==('Split',):
                    for nfield in ('a','b','index','target'):
                        data[nfield]=int(data[nfield])
                if wanted!=R:
                    need(data.pop('trees')==build['trees'],'tree binding')
                    ids=data.pop('indices')
                    need(set(ids)==set(wanted)and set(ids.values())==set(range(len(body))),'dictionary')
                    need(int(row['target'])==int([data['a'],data['b']]in build['targets']),'panel marker')
                else:body=[body];ids={'RayGuard':0}
                need(all(row[k]==str(v)for k,v in data.items()),'event')
                need(all(row[k]==build[k]for k in ('panel','name','family','raw'))and data['index']==ix,'input')
                identity=(*u,data['a'],data['b'])
                need(identity not in seen and 0<abs(data['a'])+abs(data['b'])<=16,'duplicate')
                seen.add(identity)
                if ancestor:
                    old=next(oldrows)
                    need(row['prior']==old['event']and all(old[k]==row[k]for k in
                         ('panel','name','family','raw','index','a','b','feasible')),'parent event')
                    if wanted==('Split',):
                        need(all(row[k]==old[k]for k in ('nearest','target','Carry_vote','Carry_actual','Carry_cost')),'Carry score')
                    if wanted!=R:
                        need(row['nearest']==old['nearest']and row['target']==old['target'],'parent truth')
                        for k in info['methods']:
                            if k in wanted:continue
                            need(all(row[k+'_'+u]==old[k+'_'+u]for u in fields),'old comparator '+k)
                vals=[event(x)for x in body]
                for m,i in ids.items():
                    got=vals[i]
                    if wanted==R:need(got[:3]==tuple(row[k]for k in ('verdict','actual','cost')),'guard')
                    else:need(got==tuple(row[m+'_'+k]for k in fields),'reader '+m)
                    need(got[0]=='HOLD'or row['feasible']==('POSSIBLE'if got[0]=='YES'else'IMPOSSIBLE'),'feasibility')
                    decisions[got[0]]+=1;total+=1
                n+=1
        need(not stream.read(1)and not f.read(1)and next(rows,None)is None,'extra packet, event or row')
        if ancestor:need(next(oldbuilds,None)is None and next(oldrows,None)is None,'extra prior')
    need(n==info['queries']and total==n*len(wanted)and info.get('streams',len(seenbuild))==len(seenbuild),'count')
    return dict(streams=len(seenbuild),requests=n,stored_decisions=total,methods=len(wanted),decisions=decisions)
if __name__=='__main__':
    for k in sys.argv[1:]:
        v=audit(Path(k))
        print(k,json.dumps(v,sort_keys=True),flush=True)
