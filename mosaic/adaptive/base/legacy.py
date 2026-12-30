"""Historical comparison only. Rebuild the physical streams, keep the old grades.
Usage: python3 -IBS legacy.py NEW_DIRECTORY [jobs]  # 3 workers by default
"""
import sys,runpy,lzma,csv,json,gzip,io,hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import mosaic as M,move_site
P=K/'past'
def check(q,*detail):
    if not q:raise ValueError(detail)
def sha(w):return hashlib.sha256(w).hexdigest()
def cases():
    bank=lzma.decompress((P/'wires.xz').read_bytes())
    check(len(bank)==20480*24)
    pool={sha(bank[j:j+20480]):bank[j:j+20480] for j in range(0,len(bank),20480)}
    old={}
    check(len(pool)==24)
    for panel in ('original','seeded','seen','repeat','sweep'):
        sweep=panel=='sweep'
        with (gzip.open(P/'sweep.csv.gz','rt') if sweep else (P/(panel+'.csv')).open()) as fin:
            L=list(csv.DictReader(fin))
        if panel not in ('original','sweep'):
            gen=runpy.run_path(str(K/'original/gen.py'))['cases']
            seed=bytes.fromhex((P/('seed2.txt' if panel=='repeat' else 'seed.txt')).read_text().strip())
            generated={}
            for sid,f,w,qq in gen(seed):
                ii=0
                if panel!='seeded':
                    if f not in ('shelf','shoal'):continue
                    w,move=move_site.relocate(w,qq)
                    ii=move['index']
                generated[sid]=(f,w,qq,ii)
            check(len(generated)==len(L)//16)
        batch=544 if sweep else 16
        check(len(L)==dict(original=384,seeded=384,seen=128,repeat=128,sweep=4352)[panel])
        for j in range(0,len(L),batch):
            group=L[j:j+batch]; head=group[0]
            sid=head['id'];f=head['family']
            wh=head['raw' if sweep else 'wire']
            if panel in ('original','sweep'):
                w=pool[wh];ii=0
                qq=[(int(r['a']),int(r['b'])) for r in group]
            else:
                fam,w,qq,ii=generated[sid];check(f==fam)
            check(wh==sha(w) and len(qq)==batch and len(set(qq))==batch,panel,sid)
            queries=[]
            for h,(r,(a,b)) in enumerate(zip(group,qq,strict=True),1):
                key=wh,a,b
                check(1<=abs(a)+abs(b)<=16 and sid==r['id'] and f==r['family'] and wh==r['raw' if sweep else 'wire'] and (a,b)==(int(r['a']),int(r['b'])),key)
                prefix='Compass_' if panel in ('original','seeded') else ''
                y=r['decision' if sweep else prefix+'y'];words=r[prefix+'words'];risk=int(r[prefix+'risk'])
                check(risk==0 and y=={'POSSIBLE':'YES','IMPOSSIBLE':'IMPOSSIBLE'}[r['truth']] and words==(r['nearest'] if y=='YES' else ''),key)
                if sweep:
                    idx=int(r['prior_index'])
                    check(bool(idx)==(key in old) and (not idx or old[key]==(idx,sid,f,y,words,risk)),key,idx)
                else:
                    check(h==int(r['index']) and int(r['protected'])==int(ii==h))
                    if panel=='original':old[key]=(h,sid,f,y,words,risk)
                    idx=0
                queries.append((h,a,b,idx,y,words,risk,int(r['cost' if sweep else prefix+'v'])))
            yield panel,sid,f,w,queries

def work(job):
    panel,sid,f,w,queries=job
    state,meta=M.build(w);kind,obj=state
    packet=M.C.getbytes(obj)
    check(meta['wire']==sha(w) and meta['packet']==sha(packet) and meta['packet_bytes']==len(packet)<=15872 and
          meta['scan_bits']<=1023 and meta['scan_mul']<=511 and kind==('Mend' if panel in ('seen','repeat') else 'Compass'),panel,sid,meta)
    records=[]
    for h,a,b,idx,y,words,risk,v in queries:
        z=M.query(state,a,b);key=(panel,sid,h,a,b)
        check((z['y'],z['words'],z['risk'])==(y,words,risk),key,z,y,words,risk)
        check(0<=z['v']==v<=24576 and 0<=z['visits']<=15 and z['width']<=1023 and z['mul']<=511 and z.get('attempts',1)<=10,key,v,z)
        records.append(dict(panel=panel,id=sid,family=f,wire=meta['wire'],index=h,a=a,b=b,original_overlap_index=idx,
            route=kind,packet=meta['packet'],prior_y=y,prior_words=words,prior_risk=risk,
            y=z['y'],words=z['words'],risk=z['risk'],v=z['v'],reads=z['reads'],visits=z['visits'],
            width=z['width'],mul=z['mul'],attempts=z.get('attempts',1)))
    return records,meta

def main(out,jobs=3):
    out.mkdir()
    tasks=list(cases())
    check(len(tasks)==72)
    # Charge one build for each comparison stream, including separate sweep builds.
    grouped={};starts={};allrows=[];unique={}
    with ProcessPoolExecutor(max_workers=jobs,initializer=M.configure) as pool:
        for rows,bill in pool.map(work,tasks):
            tag=rows[0]['panel'];starts.setdefault(tag,[]).append(bill)
            grouped.setdefault(tag,[]).extend(rows)
            allrows.extend(rows)
            for r in rows:
                key=r['wire'],r['a'],r['b']
                if r['original_overlap_index']:
                    check(key in unique and unique[key]['panel']=='original' and unique[key]['packet']==r['packet'],key)
                else:
                    check(key not in unique,key)
                    unique[key]=r
    def totals(rows):
        return dict(rows=len(rows),decisions=dict(Counter(r['y'] for r in rows)),signed_deliveries=sum(r['y']=='YES' and r['risk']==0 for r in rows),
               peak={k:max(r[k] for r in rows) for k in ('v','visits','width','mul','attempts')},
               query_credits=sum(r['v'] for r in rows),query_bytes=sum(r['reads'] for r in rows),distinct_wires=len(set(r['wire'] for r in rows)))
    more=[r for r in grouped['sweep'] if not r['original_overlap_index']]
    check(len(more)==4224 and len(unique)==5248 and len(allrows)==5376)
    counts=totals(list(unique.values()))
    check(counts['decisions']==dict(YES=5065,IMPOSSIBLE=183),counts)
    body=io.StringIO()
    wr=csv.DictWriter(body,fieldnames=list(allrows[0]),lineterminator='\n')
    wr.writeheader();wr.writerows(allrows)
    raw=body.getvalue().encode('ascii')
    with (out/'legacy.csv.gz').open('xb') as dest:
        with gzip.GzipFile(filename='',fileobj=dest,mode='wb',compresslevel=9,mtime=0) as z:
            z.write(raw)
    check(gzip.decompress((out/'legacy.csv.gz').read_bytes())==raw)
    summary=dict(status='PASS',graded_against='prior signed-word, risk, decision and query credits. No fresh oracle.',
        reference_sha256={p.name:sha(p.read_bytes()) for p in sorted(P.glob('*')) if p.is_file() and p.suffix in ('.txt','.csv','.gz','.xz')},
        raw_ledger_sha256=sha(raw),reader_sha256=sha((K/'mosaic.py').read_bytes()),panels={k:totals(v) for k,v in grouped.items()},
        sweep_additional=totals(more),overlaps=128,distinct=counts,all_executions=totals(allrows),changed_words=0,changed_risk=0,changed_decisions=0,
        prep_per_panel={k:{t:sum(b[t] for b in bs) for t in ('setup','bank','prep_reads')} for k,bs in starts.items()})
    (out/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(counts,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 3)
