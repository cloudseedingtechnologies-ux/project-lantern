"""Independent reader at the same nominal tolerances. No fitter imports."""
from pathlib import Path
import sys,os,json,csv,io,zipfile,random,gzip,hashlib,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'integration'))
from score import all_streams,bound,report
from oracle import *
from collections import Counter
def series(scope):
    if scope=='prior':yield from all_streams(ROOT/'drive');return
    for seed in range(1988201,1988225):
        j=seed-1988201
        which='equal' if j<8 else 'one' if j<16 else 'several'
        raw=densify(rows_for(seed,'paired'),'initial')
        if j>=8:
            rng=random.Random(20290212+j)
            for i in rng.sample(range(512),1 if j<16 else 12):
                raw[i]=(*raw[i][:4],rng.choice((2,3,4)))
        qs=list(draws(72771+j,512))
        yield which,which,('original',seed,512),raw,qs
        indices=list(range(512));random.Random(3939221+j).shuffle(indices)
        yield which,which,('permuted',seed,512),[raw[i] for i in indices],qs
def keyed(data,tag):
    m={tuple(d[tag]):d for d in data}
    need(len(m)==len(data),'repeated key')
    return m
def counts(rows):
    changed=[d for d in rows if d['action']=='replaced']
    return dict(n=len(rows),old=dict(Counter(r['truth'] for r in rows)),actions=dict(Counter(r['action'] for r in rows)),
        returned=dict(Counter(r['status'] for r in rows)),max_replacement_ppq=max((r['upper_ppq'] for r in changed),default=None),
        corrected=sum(r['status']=='PASS' for r in changed),new_words=sum(r['vs_previous']=='changed' for r in rows),
        proof_fits=sum(r['fits'] for r in rows),terms=sum(r['terms'] for r in rows),attempted=sum(r['attempted'] for r in rows),
        max_terms=max((r['terms'] for r in rows),default=None),max_attempted=max((r['attempted'] for r in rows),default=None),
        retries=dict(Counter(r['winner'] for r in rows if r['winner']!='first')),
        loss=sum(r['truth']=='PASS' and r['action']!='kept' for r in rows),
        bad_claims=sum(r['bad_claim'] for r in rows),budget_failures=sum(r['upper_ppq']*200>10**15 for r in changed))
def loadrows(path):return list(map(parse,gzip.decompress(path.read_bytes()).splitlines()))
def score(scope,src,out,limit=128):
    lock=parse((src/'lock.json').read_bytes())
    need(scope==lock['scope'] and lock['limit']==limit and (limit==128 or (limit==256 and scope=='further')),'scope or limit')
    for name,h in lock['uncompressed'].items():
        raw=(src/name).read_bytes()
        need(sha(gzip.decompress(raw) if name.endswith('.gz') else raw)==h,'bad digest')
    poly=poly_grid(files_from(ROOT/'drive')['v22/poly.json'])
    past=keyed(loadrows(ROOT/'integration/run/decisions.jsonl.gz'),'key') if scope=='prior' else {}
    records=keyed(loadrows(src/'decisions.jsonl.gz'),'key')
    usage=keyed(loadrows(src/'usage.jsonl.gz'),'key')
    states=keyed(list(map(parse,(src/'states.jsonl').read_bytes().splitlines())),'key')
    traces=loadrows(src/'selected.jsonl.gz')
    evidence={t[0]:t[1:] for t in traces}
    need(len(evidence)==len(traces),'repeated witness')
    deferred={}
    if past:
        with zipfile.ZipFile(ROOT/'drive/Lantern_v2_3_Portable.zip') as z:
            for r in csv.DictReader(z.read('Lantern_v2_3_TwoWay.csv').decode().splitlines()):
                k=r['batch'],r['family'],*(int(r[t]) for t in ['prefix','draw','T','gain'])
                deferred[k]=r
        need(len(deferred)==385,'cohort')
    a=[];pairs=0;group={};effective={};seen=set()
    for stage,family,head,block,draws0 in series(scope):
        meta=states.pop(head);frame=sha(record(sorted(block)))
        need(meta['panel']==stage and meta['multiplicity']==sum(t[4] for t in block),'state')
        for q in draws0:
            k=head+q[:3]
            row=records.pop(k);u=usage.pop(k)
            need(row['panel']==stage and row['arm']==meta['arm'] and row['id']==u['id'] and row['seal']==meta['seal'],'binding')
            need(row['id'] not in seen,'duplicate uid');seen.add(row['id'])
            proof=evidence.pop(row['id'],None)
            need((proof is not None)==(row['arm']!='precision200' or row['rungs']>0),'missing evidence')
            if proof:
                fits=([t[1] for t in proof[0]] if row['arm']=='precision200' else [proof[0]])
                need(all(len(ids)==len(set(ids))<=limit for ids in fits) and len(fits[-1])==row['terms'],'support')
            need(0<=row['terms']<=limit and row['terms']<=row['attempted']<=u['attempted'],'attempt count')
            data,prior=problem(block,q,poly)
            need(prior==row['old_hex'],'wrong starting words')
            box=summed(data);truth=judge(box,prior)
            need(truth['status'] in ('PASS','FAIL'),'unresolved reference')
            words=row['hex'];method=row['method'];claim=row['original']
            action='HOLD' if words is None else 'kept' if words==prior else 'replaced'
            need((method=='HOLD')==(words is None),'refusal')
            oracle=judge(box,words) if words else dict(status='NONE',lower_ppq=None,upper_ppq=None)
            bad=claim!='HOLD' and claim!=('PASS' if truth['status']=='PASS' else 'MISS')
            if words:need(not bad and claim==('PASS' if words==prior else 'MISS') and oracle['status']=='PASS','false claim or bad delivery')
            delta='n/a';before=None
            if past:
                r=past.pop(k);before=r['terms']
                need(r['seal']==row['seal'] and prior==r['old_hex'] and row['id']==r['id'],'changed state')
                delta='same' if words==r['hex'] else 'changed'
            old=deferred.pop(k,None)
            if old:need(sha(bytes.fromhex(prior))==old['bf16_sha256'] and old['decision']==claim,'v2.3 row mismatch')
            rec=dict(panel=stage,family=family,key=k,id=row['id'],truth=truth['status'],old_low=truth['lower_ppq'],
                old_high=truth['upper_ppq'],classification=claim,bad_claim=bad,method=method,action=action,
                arm=row['arm'],terms=row['terms'],previous_terms=before,attempted=u['attempted'],fits=u['proof_count'],
                winner=u['winner'],vs_previous=delta,from385=int(old['receipt_line']) if old else None,**oracle)
            a.append(rec)
            identity=(row['seal'],prior,words,claim,method,row['terms'],proof,box)
            if head[0]=='original':group[k[1:]]=identity
            if head[0]=='permuted':
                need(group.pop(k[1:])==identity,'order effect')
                pairs+=1
            else:
                expr=frame,tuple(q[3]),tuple(x*q[2] for x in q[4])
                if expr in effective:need(effective[expr][0]==identity,'effective mismatch')
                else:effective[expr]=(identity,rec)
    need(not (records or usage or evidence or states or past or deferred or group),'coverage')
    reps=[r for r in a if r['key'][0]!='permuted']
    eff=[r for _,r in effective.values()]
    need(len(a)==lock['n']==len(seen) and len(reps)==(6912 if scope=='prior' else 1728),'identity count')
    results=dict(scope=scope,unit='ppq, fraction times 10^15',lock=lock,order_pairs=pairs,
        all_orders=counts(a),case_ids=counts(reps),effective=counts(eff),by_panel={p:counts([r for r in reps if r['panel']==p]) for p in sorted({r['panel'] for r in reps})})
    if scope=='prior':
        main=[t for t in reps if t['key'][0] in ('initial','plain','two_cell')]
        sensitive=[t for t in reps if t['family']=='sensitivity']
        hist=[t for t in main if t['from385']]
        need(len(main)==1728 and len(hist)==385 and len(sensitive)==288,'main or sensitivity count')
        results.update(main=counts(main),sensitivity=counts(sensitive),archived_deferred=counts(hist),
               main50=counts([r for r in main if r['truth']=='FAIL']),
               long12=counts([r for r in reps if r['previous_terms']>128]))
        results['deferral_curve']={}
        for k in (0,16,32,64,96,128):
            kept=sum(r['terms']<=k and r['action']=='kept' for r in hist)
            changed=sum(r['terms']<=k and r['action']=='replaced' for r in hist)
            results['deferral_curve'][k]=[kept,changed,385-kept-changed]
    out.mkdir(mode=0o700)
    store(out/'summary.json',(json.dumps(results,sort_keys=True,indent=2)+'\n').encode())
    store(out/'scores.jsonl.gz',gzip.compress(b''.join(map(record,a)),mtime=0))
    for sub,name in ((reps,'cases'),([r for r in reps if r['winner']!='first' or r['action']=='HOLD'],'retries')):
        buf=io.StringIO();w=csv.DictWriter(buf,list(reps[0]));w.writeheader()
        for r in sub:w.writerow({**r,'key':json.dumps(r['key'],separators=(',',':'))})
        store(out/(name+'.csv'),buf.getvalue().encode())
    print(json.dumps(dict(scope=scope,case_ids=results['case_ids'],effective=results['effective'],order_pairs=pairs),sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='wider':score('further',Path(sys.argv[2]),Path(sys.argv[3]),256)
    else:score(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
