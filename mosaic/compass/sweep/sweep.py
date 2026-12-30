"""Full finite-address Fold sweep. No release code imported. Python 3.11+."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,lzma,sys
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path

FOLD="9fee8eea3e981d9ac6c261ceecbf486c619402aa6d125c6448379c97f36e1579"
REF="4b1577df96d4126cd3bf1e47daada8ec8f7f2228a1b0fbfc36810fa691ab7d05"
RECEIPT="46e6402f5ab3a2f34b539178365571ddb36250fb7fe48c18691b01de7e2452c3"
CAP=24576
Q=[(x,y) for x in range(-16,17) for y in range(-16,17) if 1<=abs(x)+abs(y)<=16]

def require(ok,reason):
    if not ok:raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path,pin):
    require(sha(path.read_bytes())==pin,str(path))
    spec=importlib.util.spec_from_file_location(path.stem,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def streams(path):
    root=path/'records/fbreakwater'
    receipt=(root/'receipt.json').read_bytes()
    require(sha(receipt)==RECEIPT,"physical receipt")
    for p,digest in json.loads(receipt)['files'].items():
        require(sha((root/p).read_bytes())==digest,p)
    h=list(map(json.loads,(root/'streams.jsonl').read_bytes().splitlines()))
    blob=lzma.decompress((root/'wires.xz').read_bytes())
    ledger=list(map(json.loads,lzma.decompress((root/'ledger.jsonl.xz').read_bytes()).splitlines()))
    require(len(blob)==24*20480 and len(h)==24 and len(ledger)==384,"record lengths")
    cases=[]
    for i,a in enumerate(h):
        w=blob[i*20480:(i+1)*20480]
        require(sha(w)==a['raw'],a['id'])
        if a['family'] not in ('shoal','shelf'):continue
        seen={}
        for j,r in enumerate(ledger[i*16:i*16+16],1):
            require(r['id']==a['id'] and r['index']==j and tuple(r['q']) in Q,"ordering")
            seen[tuple(r['q'])]=(j,r['truth'],r['nearest'])
        require(len(seen)==16,"duplicates")
        cases.append((a['id'],a['family'],w,seen))
    require(len({sha(t[2]) for t in cases})==8 and Counter(t[1] for t in cases)=={'shoal':4,'shelf':4},"panel")
    return cases

def process(args):
    kit,ref,(name,fam,raw,seen)=args
    fold=module(kit/'fold.py',FOLD)
    r=module(ref,REF)
    P,info=fold.prepare(raw)
    require(info['wire_sha256']==sha(raw) and info['packet_sha256']==sha(P),name)
    require(sum(fold.PRICE[k]*count for k,count in info['setup_ops'].items())==info['setup'],name)
    physical=r.unpack(raw)
    records=[]
    for a,b in Q:
        idx=0
        issues=[]
        if P:
            z=fold.ask(P,a,b,CAP)
            require(sum(fold.PRICE[k]*count for k,count in z['ops'].items())==z['cost'],(name,a,b,"billing"))
        else:
            z=dict(y='UNSUPPORTED',words='',cost=0,width=0,mult=0,reads=0,visits=0,done=False,risk=0)
        (truth,nw,lo,hi,p),D,N=r.compute(physical,a,b)
        if (a,b) in seen:
            idx,expected,w=seen[a,b]
            require((truth,nw)==(expected,w),(name,a,b,"prior oracle"))
        out=z['words']
        yes=z['y']=='YES'
        mask=0
        actual=''
        gap_high=''
        if yes:
            digits=tuple(int(x,16) for x in out.split())
            require(len(digits)==4,(name,a,b,"missing word"))
            ans=r.certify(D,N,digits)
            actual=ans[0] if ans else 'UNRESOLVED'
            if ans and ans[2] is not None:gap_high=ans[2]
            if actual!='POSSIBLE' or truth!='POSSIBLE':issues.append('delivery')
            mask=sum(int(u!=v)<<i for i,(u,v) in enumerate(zip(nw.split(),out.split(),strict=True)))
            if mask & ~z['risk']:issues.append('sign_or_rounding')
        else:
            require(z['y'] in ('HOLD','IMPOSSIBLE','UNSUPPORTED') and not out,(name,a,b,"verdict"))
            if z['y']=='IMPOSSIBLE' and truth!='IMPOSSIBLE':issues.append('exclusion')
        if z['cost']>CAP or z['mult']>511 or z['width']>1023 or z['visits']>15:issues.append('budget')
        records.append(dict(id=name,family=fam,raw=info['wire_sha256'],a=a,b=b,prior_index=idx,
            truth=truth,nearest=nw,p=p,decision=z['y'],words=out,actual=actual,delivered_gap_upper_1e210=gap_high,
            proof=int(yes and not z['risk']),match=int(yes and not mask),risk=z['risk'],mismatch=mask,
            done=int(z['done']),cost=z['cost'],rom_read=z['reads'],visits=z['visits'],width=z['width'],
            mult=z['mult'],issues='|'.join(issues)))
    print(name,len(records),Counter(t['decision'] for t in records),flush=True)
    return info,records

def totals(data):
    holds=Counter(t['truth'] for t in data if t['decision']=='HOLD')
    candidates=[t for t in data if t['delivered_gap_upper_1e210']!='']
    worst=max(candidates,key=lambda t:t['delivered_gap_upper_1e210']) if candidates else None
    return dict(count=len(data),truth=Counter(t['truth'] for t in data),decision=Counter(t['decision'] for t in data),
                oracle_precision=Counter(t['p'] for t in data),held=holds,
                cap_stops=sum(t['decision']=='HOLD' and not t['done'] for t in data),
                checked_accurate=sum(t['actual']=='POSSIBLE' for t in data),
                signed_proof=sum(t['proof'] for t in data),exact_words=sum(t['match'] for t in data),
                issue_rows=sum(bool(t['issues']) for t in data),
                peaks={k:max(t[k] for t in data) for k in ('cost','width','mult','visits','rom_read')},
                credits=sum(t['cost'] for t in data),logical_reads=sum(t['rom_read']+512*t['visits'] for t in data),
                worst_nonzero=None if not worst else dict(id=worst['id'],q=[worst['a'],worst['b']],
                    relative_error_upper_1e210=10**209+worst['delivered_gap_upper_1e210']))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('kit',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--referee',type=Path)
    ap.add_argument('--workers',type=int,default=3)
    a=ap.parse_args()
    ref=a.referee or a.kit.resolve().parent/'referee/referee.py'
    require(not a.out.exists() and len(Q)==544,"fresh output required")
    C=streams(a.root)
    f=module(a.kit/'fold.py',FOLD)
    f.audit_bank()
    bank=f.bank()[1]
    ctr=module(ref,REF).controls()
    tasks=[(a.kit,ref,case) for case in C]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        results=list(ex.map(process,tasks))
    data=[row for _,records in results for row in records]
    require(len(data)==4352 and len({(t['raw'],t['a'],t['b']) for t in data})==4352,"addresses")
    csvbuf=io.StringIO()
    writer=csv.DictWriter(csvbuf,fieldnames=list(data[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    raw=csvbuf.getvalue().encode()
    grouped={}
    for tag in ('all','shoal','shelf'):
        part=[t for t in data if tag=='all' or t['family']==tag]
        grouped[tag]=dict(all=totals(part),seen=totals([t for t in part if t['prior_index']]),
                          additional=totals([t for t in part if not t['prior_index']]))
    costs=dict(setup=sum(info['setup'] for info,_ in results),input_bytes=sum(info['raw_bytes'] for info,_ in results),
        packet_bytes=sum(info['bytes'] for info,_ in results),bank_per_stream=bank['credits'])
    costs.update(cold_with_bank_per_stream=costs['setup']+len(results)*bank['credits']+grouped['all']['all']['credits'],
                 cold_logical_reads=costs['input_bytes']+grouped['all']['all']['logical_reads'])
    summary=dict(reader_sha256=FOLD,referee_sha256=REF,receipt_sha256=RECEIPT,csv_sha256=sha(raw),cap=CAP,
        controls=ctr,standalone_bank=bank,costs=costs,groups=grouped,
        streams={rows[0]['id']:dict(preparation=info,statistics=totals(rows)) for info,rows in results})
    a.out.mkdir()
    with (a.out/'sweep.csv.gz').open('xb') as g:
        with gzip.GzipFile(fileobj=g,mode='wb',filename='',mtime=0) as z:z.write(raw)
    require(gzip.decompress((a.out/'sweep.csv.gz').read_bytes())==raw,"CSV readback")
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(grouped['all'],sort_keys=True))
    require(grouped['all']['all']['issue_rows']==0,"see CSV issues")

if __name__=='__main__':main()
