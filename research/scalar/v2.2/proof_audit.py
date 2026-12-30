"""Trace joins, exact 32-vertex gate and separate reconstruction of the repair bytes."""
from pathlib import Path
import sys,csv,lzma,struct,json
from hashlib import sha256
from itertools import product,groupby
from collections import Counter
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import check_storage as separate
import draw,group

def require(x,why):
    if not x:raise ValueError(why)
def records(s):
    with (B/s).open()as f:return list(csv.DictReader(f))
def logs(s):
    with lzma.open(B/s,'rt')as f:
        for line in f:yield json.loads(line)
def decode(w):
    e=(w>>7)&255;u=w%128
    require(0<=w<65536 and (w&32767)<=0x3f80,'word range')
    return (1 if w<32768 else -1)*(u if e==0 else (u+128)*2**(e-1))
def check(s,ct):
    box=s['box'];words=s['words']
    require(len(box)==5 and all(l<=h for l,h in box),'box')
    if box[0][0]<=0:
        require(not words and not s['ok'],'guard');ct['no_proposal']+=1
        return
    require(len(words)==4,'length')
    v=[decode(w) for w in words]
    # Test the original predicate directly rather than its completed square.
    passed=True
    for d,*y in product(*box):
        dif=sum(((a<<133)-128*d*b)**2 for a,b in zip(y,v))
        if 100*dif>(sum(a*a for a in y)<<266):passed=False
    ct['box_vertices']+=32
    require(passed==s['ok'] and (not passed or s['verdict']=='YES'),'gate')
def entire(log,counts):
    event=log['event']
    require(event['credits']<=24576 and len(event['opens'])<=2 and len(event['visits'])<=15 and event['attempts']<=10,'budget')
    require(event['status']=='YES' if event['words'] else event['status']=='HOLD','decision')
    actual=event['trace']
    require(actual and actual[-1]['ok']==bool(event['words']) and (not event['words'] or actual[-1]['words']==event['words']),'endpoint')
    last=None
    for s in actual+log.get('extra_structural',[]):
        check(s,counts)
        if last:require(all(x<=a<=b<=y for (x,y),(a,b) in zip(last,s['box'])),'nested')
        last=s['box']
    counts['recorded_intervals']+=len(actual);counts['diagnostic_extra']+=len(log.get('extra_structural',[]))
    counts['certified']+=bool(event['words']);counts['calls']+=1
def rebuilt(rows,m):
    bins=[]
    for p in range(16):
        v=[0]*(5*(m+3))
        for key,ls in groupby(sorted(rows[128*p:128*p+128]),lambda r:r[0]):
            terms=separate.basis(m,key)[2]
            for j,col in enumerate(zip(*ls)):
                t=len(col) if not j else sum(col)
                for i,u in enumerate(terms[:-1]):v[5*i+j]+=t*u
                net=t*terms[-1]
                v[-10+j]+=max(net,0);v[-5+j]+=max(-net,0)
        bins.append(v)
    levels=[bins]
    while len(levels[-1])>1:
        L=levels[-1]
        levels.append([[a+b for a,b in zip(L[i],L[i+1])]for i in range(0,len(L),2)])
    fmt=separate.layout(m)['B']
    return sha256(b''.join(separate.encode(r,fmt) for L in reversed(levels) for r in L)).hexdigest()
def run():
    summary={};previous={};seen={};grows=records('group/queries.csv')
    for tag in ['primary','stress']:
        c=Counter()
        banks={r['stream']:r for r in records(tag+'/streams.csv')}
        ids=set()
        for l in logs(tag+'/trace.jsonl.xz'):
            key=l['stream'],l['q'],l['method']
            require(key not in ids,'duplicate')
            ids.add(key)
            b=banks[l['stream']]
            require(l['raw']==b['raw'] and l['tree']==b['B' if key[2]=='B0' else key[2]],'pin')
            entire(l,c)
            if key[2]=='B':previous[tag,key[0],key[1]]=(l['event']['status']=='YES',l['raw'],l['tree'])
        require(len(ids)==1920,'coverage')
        for d in logs(tag+'/dense.jsonl.xz'):
            if d['status']=='YES':check(dict(d,ok=True),c)
            else:
                require(not d['words'],'hold output');c['dense_holds_without_words']+=1
            c['dense_intervals']+=1
        summary[tag]=dict(c)
    build={(r['panel'],r['name']):r for r in records('group/builds.csv')}
    for tag,gen,src in [('primary',draw.streams,'draw.json'),('stress',separate.stress_generator(),'stress_draw.json'),('confirm',group.confirm,'group_draw.json')]:
        for name,fam,m,rows,qs in gen(json.loads((B/src).read_bytes())['seed']):
            r=build[tag,name]
            require(rebuilt(rows,m)==r['group'],'repair encoding')
            if tag=='confirm':
                bykey={}
                for k,*v in rows:
                    a=bykey.setdefault(k,[0]*4)
                    for i,x in enumerate(v):a[i]+=x
                require(sum(sum(abs(y)for y in x)for x in bykey.values())==(0 if fam.startswith('zero') else 1+int(name[-2:])%5),'signal')
    summary['repair_trees']=len(build)
    counts=Counter()
    for l,r in zip(logs('group/events.jsonl.xz'),grows,strict=True):
        key=l['panel'],l['name'],l['q'],l['method']
        require(key==(r['panel'],r['name'],int(r['q']),r['method']) and key not in seen,'binding')
        seen[key]=True;entire(l,counts)
        require(l['raw']==build[key[:2]]['raw'] and (key[3]!='G' or l['tree']==build[key[:2]]['group']),'tree')
        require(int(r['yes'])==int(l['event']['status']=='YES'),'vote')
    summary['group_and_confirmation']=dict(counts)
    for tag in ('primary','stress','confirm'):
        sub={};matched=Counter()
        rows=[r for r in grows if r['panel']==tag]
        for a in sorted(set(r['method'] for r in rows)):
            s=[r for r in rows if r['method']==a]
            h={k:sum(int(x[k])for x in s) for k in ('yes','root','nodes','pages','credits','div','boxes')}
            h.update(n=len(s),peak=max([float(x['upper'])for x in s if x['upper']],default=None),
                     groups={y:sum(int(x['yes'])for x in s if x['family']==y) for y in sorted({x['family']for x in s})})
            sub[a]=h
        if tag!='confirm':
            for r in rows:
                old,id0,h=previous[tag,r['name'],int(r['q'])]
                require(id0==r['raw'] and h==build[tag,r['name']]['old'],'raw or B changed')
                matched[str(int(old))+r['yes']]+=1
        else:
            d={(r['name'],r['q'],r['method']):r['yes']for r in rows}
            for r in rows:
                if r['method']=='G':matched[d[r['name'],r['q'],'B']+r['yes']]+=1
        summary[tag+'_extension']=dict(methods=sub,paired_B_G=dict(matched),groups=sum(int(x['key_groups']) for x in build.values()if x['panel']==tag))
    return summary
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
