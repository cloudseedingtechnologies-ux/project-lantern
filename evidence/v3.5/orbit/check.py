"""Offline ledger audit, no execution or extraction of supplied programs."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from statistics import median
import csv,io,itertools,json,lzma,sys,zipfile
def check(ok,*context):
    if not ok: raise ValueError(context)
def H(data):return sha256(data).hexdigest()
pins=dict(zip('zip sha json pdf'.split(),[
 '2d2febbb001355944573781ae0222165f7b9cdf0e3d3828ef7dc260a9766c359',
 '75bf6475cd766615e95e25ee1577ff1b780ad9770b50c282c781765bde8411b3',
 'a007e62f6ddedecfe9c24aeaff4e5ff5aa9cbc895d4afa31fd9508a4beb0d927',
 '9186ffed200dc5f2bc1ca3bfed8c2c0d03525d26d1fdd13de9a9c711a83e2cde']))
p={k:Path(sys.argv[1])/('orbit.'+k) for k in pins}
for k in p:check(H(p[k].read_bytes())==pins[k],k)
release='Lantern-Desktop-Orbit-v1.0.0'
check(p['sha'].read_text().strip().split()==[pins['zip'],release+'.zip'])
v=json.loads(p['json'].read_bytes())
check(v['report_sha256']==pins['pdf'] and v['archive']['sha256']==pins['zip'])
z=zipfile.ZipFile(p['zip'])
def read(f):
    b=z.read(release+'/'+f)
    return lzma.decompress(b) if f.endswith('.xz') else b
def csvrows(f):return csv.DictReader(io.StringIO(read(f).decode()))
sm=read('SHA256SUMS')
check(H(sm)==v['archive']['manifest_sha256'])
files=set()
for line in sm.decode().splitlines():
    digest,path=line.split('  ',1)
    name=release+'/'+path
    check(H(z.read(name))==digest,name)
    files.add(name)
check(len(files)==302 and len(z.namelist())==303 and files|{release+'/SHA256SUMS'}==set(z.namelist()))
headline=json.loads(read('tables/headline.json'))['results']
def words(s):return tuple(int(q,16) for q in s.split())
def norm(s):return tuple(q if q!=32768 else 0 for q in words(s))
out={'hashes':pins,'internal':len(files),'scope':'Archived ledger and timing arithmetic only. Truth and nearest fields supplied by Desktop. No numerical replay.'}
allq=set()
wrong={}
for cohort,dirs in [('fresh',['ofresh']),('extension',['oext']),('past',['oarc0','oarc1','oarc2'])]:
    counts={m:Counter() for m in ('Orbit','Split','Switch')}
    routes=Counter()
    n=0
    raw_ids=set()
    for dirname in dirs:
        d='records/'+dirname+'/'
        wires=read(d+'wires.xz')
        streams=list(csvrows(d+'streams.csv'))
        check(len(wires)==20480*len(streams))
        rows=csvrows(d+'decisions.csv.xz')
        for i,s in enumerate(streams):
            check(H(wires[i*20480:i*20480+20480])==s['raw'])
            raw_ids.add(s['raw'])
            option=s['selected']
            counts['Orbit']['preparation']+=int(s['screen'])
            counts['Split']['preparation']+=int(s['split_seal'])
            counts['Switch']['preparation']+=int(s['screen'])+int(s['split_seal'])*(option=='Split')
            for ordinal in range(1,int(s['queries'])+1):
                panel={a['method']:a for a in itertools.islice(rows,7)}
                check(len(panel)==7)
                a=panel['Switch']
                k=s['raw'],int(a['a']),int(a['b'])
                check(k not in allq,k)
                allq.add(k)
                n+=1
                routes[option]+=1
                check(all(a[t]==panel[option][t] for t in ('outcome','delivered','packet','credits')),k)
                for m,c in counts.items():
                    b=panel[m]
                    check(b['id']==s['id'] and int(b['ordinal'])==ordinal and all(b[t]==a[t] for t in ('truth','a','b','nearest')),k)
                    check((H(b'') if b['packet']=='-' and b['outcome']=='HOLD' and b['stopped']=='capacity' else b['packet'])==s[{'Switch':'selected','Orbit':'orbit','Split':'split'}[m]+'_sha'],k,m)
                    result=b['outcome']
                    check(result=='HOLD' or (a['truth'],result) in [('POSSIBLE','YES'),('IMPOSSIBLE','IMPOSSIBLE')],k)
                    c[result]+=1
                    c['online']+=int(b['credits'])
                    if result=='YES':
                        pred,ref=b['delivered'],a['nearest']
                        check(len(words(pred))==len(words(ref))==4)
                        if norm(pred)!=norm(ref):c['wrong_nearest']+=1
                        elif words(pred)!=words(ref):
                            c['sign_only']+=1
                            if m=='Switch':wrong[k]=(pred,ref)
        check(next(rows,None) is None)
    for m,c in counts.items():
        c['init']=7122*int(m=='Orbit' or (m=='Switch' and routes['Orbit']>0))
        c['cold']=c['preparation']+c['online']+c['init']
        for t in 'YES HOLD IMPOSSIBLE wrong_nearest sign_only init online preparation cold'.split():
            c[t]+=0
            check(c[t]==headline[cohort][m][t],cohort,m,t,c[t],headline[cohort][m][t])
    out[cohort]=dict(methods=counts,selected=routes,raw_inputs=len(raw_ids),queries=n)
signs=json.loads(read('controls/osigns.out'))
fixed=set()
for cohort,idx,raw,a,b,old,new,ref,used,extra in signs['changed']:
    k=raw,a,b
    if k in wrong:
        check(wrong[k]==(old,ref) and new==ref)
        fixed.add(k)
check(len(fixed)==len(wrong)==66)
out['retrospective_signed_zero']={'checked_changes':len(fixed),'extra_reported_credits':signs['totals']['past']['fallback_extra']}
out['H32_recorded_process_medians_ns']={}
for item in csvrows('tables/timing.csv'):
    samples=json.loads(item['process_observations'])
    check((len(samples),min(samples),max(samples),median(samples))==(int(item['rounds']),int(item['min_ns']),int(item['max_ns']),float(item['median_ns'])))
    if item['H']=='32':out['H32_recorded_process_medians_ns'][item['method']]=median(samples)
print(json.dumps(out,sort_keys=True,indent=2))
