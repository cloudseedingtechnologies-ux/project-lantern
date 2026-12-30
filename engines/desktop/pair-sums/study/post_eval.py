"""Adjudicate extra development runs after the original four arms were frozen and scored."""
from pathlib import Path
import json,os,sys,hashlib,gzip
from collections import Counter
ARMS=('posthoc','angular')
def need(test,context):
    if not test: raise ValueError(context)
def save(path,rows):
    with path.open('xb') as file:
        if isinstance(rows,dict):
            file.write((json.dumps(rows,sort_keys=True,indent=2)+'\n').encode())
        else:
            for row in rows:file.write((json.dumps(row,sort_keys=True,separators=(',',':'))+'\n').encode())
def read(p):
    return list(map(json.loads,p.read_bytes().splitlines()))
def index(rows):
    d={tuple(t['key']):t for t in rows}
    need(len(d)==len(rows),'duplicate identity')
    return d
def digest(path):
    b=path.read_bytes()
    if path.suffix=='.gz':b=gzip.decompress(b)
    return hashlib.sha256(b).hexdigest()
def prepare(root,target):
    items=[];hashes={}
    for arm in ARMS:
        rows=read(root/arm/'decisions.jsonl')
        hashes[arm]={k:digest(root/arm/k) for k in ('states.jsonl','decisions.jsonl','witness.jsonl.gz')}
        need(len(index(rows))==4032 and all(t['hex'] and t['original'] in ('PASS','MISS') for t in rows),'coverage')
        items.extend(dict(variant=arm,key=t['key'],hex=t['hex']) for t in rows)
    target.mkdir(mode=0o700)
    save(target/'candidates.jsonl',items)
    save(target/'inputs.json',hashes)
def identify(k):
    return {'permuted':'repeat','original':'sensitivity' if k[1] in (23301,23302,23303,23304) else 'additional'}.get(k[0],'main')
def summary(T):
    costs=[t['terms'] for t in T]
    new=[t for t in T if t['changed']]
    errors=sorted(t['upper_ppq'] for t in new)
    n=len(errors)
    return dict(n=len(T),kept=len(T)-n,changed=n,
        methods=dict(Counter(t['method'] for t in T)),strict_miss=sum(t['original']=='MISS' for t in T),
        terms=sum(costs),peak=max(costs),attempted=sum(t['attempted'] for t in T),
        no_columns=costs.count(0),rungs=dict(Counter(str(t['rungs']) for t in T)),
        shortcuts={k:sum(t.get(k,0) for t in T) for k in ('direction_attempts','direction_shortcut','rational_shortcut')},
        median_changed_upper_half_ppq=errors[n//2]+errors[(n-1)//2] if n else None,
        max_changed_upper_ppq=max(errors) if n else None)
def join(root,ref,dense,target):
    orig=index(read(dense/'original.jsonl'))
    need((dense/'original.jsonl').read_bytes()==(ref/'dense/original.jsonl').read_bytes(),'reference drift')
    C=index(read(ref/'comparisons/same50.jsonl'));need(len(C)==50,'matched count')
    checks=read(dense/'checked.jsonl');need(len(checks)==8064,'joins')
    allrows=[];report={'scope':'post hoc outside four-arm freeze','units':'ppq = fraction times 10^15. Median numerator divides by 2e15.','arms':{}}
    for arm in ARMS:
        cand=index(read(root/arm/'decisions.jsonl'))
        marks=index([t for t in checks if t['variant']==arm])
        need(set(marks)==set(orig)==set(cand),'identity mismatch')
        T=[]
        traces=list(map(json.loads,gzip.decompress((root/arm/'witness.jsonl.gz').read_bytes()).splitlines()))
        if arm=='posthoc':
            present=dict(traces)
            need(len(present)==len(traces) and set(present)=={d['id'] for d in cand.values() if d['rungs']},'optional proof binding')
            traces=[]
            for d in cand.values():
                steps=present.get(d['id'],[])
                ids=steps[-1][1] if steps else []
                need(all(probe==ids[:len(probe)] for _,probe,_ in steps),'prefix')
                traces.append((d['id'],ids,[(len(probe),weights) for _,probe,weights in steps]))
        binding={}
        for (k,d),(u,ids,w) in zip(cand.items(),traces,strict=True):
            a=orig[k];b=marks[k]
            need((a['hex'],b['hex'],u)==(d['old_hex'],d['hex'],d['id']),'wrong words / binding')
            need(a['status']==('FAIL' if d['original']=='MISS' else 'PASS'),'incorrect classification')
            need(b['status']=='PASS' and b['changed']==(d['original']=='MISS'),'wrong retention')
            if b['changed']:need(b['upper_ppq']*200<=10**15,'tight bound')
            need(len(ids)==d['terms'] and sum(i for i,_ in w)==d['attempted'] and len(w)==d['rungs'],'proof receipts')
            t=dict(d,variant=arm,changed=b['changed'],upper_ppq=b['upper_ppq'],lower_ppq=b['lower_ppq'],sample=identify(k))
            if k in C:
                c=C[k]
                t.update(rebuilt_interval=c['rebuilt_interval'],rebuilt_terms=c['rebuilt_terms'],
                         improves=b['upper_ppq']<c['rebuilt_interval'][0])
            if k[0] in ('original','permuted'):
                rec=({z:v for z,v in t.items() if z not in ('key','sample','id','seal')},ids,w)
                if k[0]=='original':binding[k[1:]]=rec
                else:need(binding[k[1:]]==rec,'order mismatch')
            T.append(t)
        need(len(binding)==1152,'repeat count')
        unit=[t for t in T if t['sample']!='repeat']
        fifty=[t for t in T if tuple(t['key']) in C]
        parts={s:summary([t for t in T if t['sample']==s]) for s in ('main','sensitivity','additional','repeat')}
        need([parts[k]['n'] for k in ('main','sensitivity','additional','repeat')]==[1728,288,864,1152],'group labels')
        parts.update(distinct=summary(unit),matched50=dict(summary(fifty),
            improves=sum(t['improves'] for t in fifty),raised_terms=sum(t['terms']>t['rebuilt_terms'] for t in fifty),
            equal_terms=sum(t['terms']==t['rebuilt_terms'] for t in fifty),
            baseline_terms=sum(t['rebuilt_terms'] for t in fifty)))
        report['arms'][arm]=parts
        allrows.extend(T)
    target.mkdir(mode=0o700)
    save(target/'rows.jsonl',allrows)
    save(target/'summary.json',report)
    print(json.dumps(report['arms']['angular']['matched50'],sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    {'prepare':prepare,'join':join}[sys.argv[1]](*map(Path,sys.argv[2:]))
