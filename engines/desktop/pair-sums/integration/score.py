"""Portfolio-wide scoring from independently regenerated raw data and rounded output words."""
from pathlib import Path
import gzip,sys,os,io,csv,hashlib
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'weighted'))
from judge import panels,bound,unique_rows
from oracle import *
def all_streams(drive):
    data=files_from(drive)
    streams0,_=streams(parse((ROOT/'receipts/extension.json').read_bytes()),data)
    for head,rs,qs in streams0:
        family=head[1] if type(head[1]) is str else ('sensitivity' if head[1] in range(23301,23305) else 'reserved')
        yield 'first',family,head,densify(rs,head[0]),qs
    from check import corpus
    for name,head,block,queries in corpus():
        yield 'challenge',name,head,block,queries
    for name,head,block,queries in panels('external'):
        yield 'unequal',name,head,block,queries
def report(records):
    tally=bound(records)
    orig=[r for r in records if r['action']=='kept']
    changed=[r for r in records if r['action']=='replaced']
    tally.update(max_upper_ppq=max((r['upper_ppq'] for r in records if r['status']=='PASS'),default=None),
        min_original_miss_lower_ppq=min((r['original_ppq'][0] for r in changed),default=None),
        max_retained_upper_ppq=max((r['upper_ppq'] for r in orig),default=None))
    return tally
def score(drive,path,out):
    nfile=gzip.decompress((path/'decisions.jsonl.gz').read_bytes())
    states=(path/'states.jsonl').read_bytes()
    raw=gzip.decompress((path/'traces.jsonl.gz').read_bytes())
    book=parse((path/'lock.json').read_bytes())
    need(sha(nfile)==book['decisions'] and sha(states)==book['states'] and sha(raw)==book['evidence'],'lock')
    d=unique_rows(list(map(parse,nfile.splitlines())))
    m={tuple(v['key']):v for v in map(parse,states.splitlines())}
    w={t[0]:t[1:] for t in map(parse,raw.splitlines())}
    need(len(d)==12096 and len(m)==168 and len(w)==len(raw.splitlines()),'coverage')
    all_rows=[];unique_cases={};group={};origins=set();parity=0
    freq=defaultdict(int)
    poly=poly_grid(files_from(drive)['v22/poly.json'])
    # Log exact numerical repeats induced by the same query and same physical stream,
    # even where they have different question identifiers.
    for stage,name,head,block,queries in all_streams(drive):
        s=m.pop(head)
        need(s['panel']==stage and s['multiplicity']==sum(t[-1] for t in block),'stage / mass')
        canon=sha(record(sorted(block)))
        for q in queries:
            k=head+q[:3]
            t=d.pop(k)
            need(t['seal']==s['seal'] and t['arm']==s['arm'] and t['source']==s['source'] and t['panel']==stage,'misbound')
            query_id=t['id'];need(query_id not in origins,'duplicate id');origins.add(query_id)
            evidence=w.pop(query_id,None)
            need((evidence is not None)==(s['arm']!='precision200' or t['rungs']>0),'witness presence')
            data,o=problem(block,q,poly)
            need(t['old_hex']==o,'D64')
            box=summed(data)
            a=judge(box,o);truth=a['status'];h=t['hex']
            b=judge(box,h) if h is not None else dict(status='NONE',lower_ppq=None,upper_ppq=None)
            action='HOLD' if h is None else 'kept' if h==o else 'replaced'
            need(truth in ('PASS','FAIL') and ((t['method']=='HOLD')==(h is None)),'reference / refusal')
            tag=t['original']
            bad=tag!='HOLD' and tag!=('MISS' if truth=='FAIL' else 'PASS')
            wrong=(action=='kept' and (truth!='PASS' or tag!='PASS')) or (action=='replaced' and (truth!='FAIL' or tag!='MISS'))
            z=dict(key=k,panel=stage,family=name,truth=truth,original_ppq=[a['lower_ppq'],a['upper_ppq']],
                   arm=t['arm'],classification=tag,action=action,method=t['method'],terms=t['terms'],
                   attempted=t['attempted'],bad_claim=bad,wrong_change=wrong,id=t['id'],**b)
            all_rows.append(z)
            identity=(o,h,t['seal'],t['method'],t['terms'],tag,evidence,box)
            if head[0]=='original':group[k[1:]]=identity
            if head[0]=='permuted':
                need(group.pop(k[1:])==identity,'physical shuffle')
                parity+=1
            else:
                vector=tuple(q[3])+tuple(q[2]*i for i in q[4])
                identity_key=(canon,vector)
                if identity_key in unique_cases:
                    need(unique_cases[identity_key][1]==identity,'effective query discrepancy')
                else:unique_cases[identity_key]=(z,identity)
                freq[identity_key]+=1
    need(not m and not w and not d and not group and parity==5184,'missing queries')
    reps=[t for t in all_rows if t['key'][0]!='permuted']
    inputs=[z for z,_ in unique_cases.values()]
    full=report(all_rows);distinct=report(reps);eff=report(inputs)
    need(len(reps)==6912,'grouping')
    for r in (full,distinct,eff):
        need(not any(r[k] for k in ('wrong_changes','bad_claims','above_half_percent')) and
             r['delivered_status']=={'PASS':r['n']},'unexpected delivery')
    detail={stage:report([x for x in reps if x['panel']==stage]) for stage in ('first','challenge','unequal')}
    data=dict(scope='retrospective composition of the documented experiments, synthetic only',
        budget='1/10 preserved originals, 1/200 replacements, Euclidean norms, exact BF16 words',
        units='ppq = fraction times 10^15. Divide median numerator by 2e15.',
        physical=full,case_ids=distinct,effective_inputs=eff,panels=detail,parity=parity,lock=book,
        repeat_counts=dict(Counter(str(v) for v in freq.values())),
        effective_key='sorted weighted physical records, u, gain*d. Draw identifiers removed. T is fixed by u in these fixtures.')
    out.mkdir(mode=0o700)
    store(out/'summary.json',(json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    contents=b''.join(map(record,all_rows))
    store(out/'rows.jsonl.gz',gzip.compress(contents,mtime=0))
    fields=['panel','family','order_or_batch','stream','rows','draw','T','gain','arm','truth','classification','action','method','old_lower_ppq','old_upper_ppq','delivered_lower_ppq','delivered_upper_ppq','final_terms','attempted_terms','input_id']
    buf=io.StringIO();writer=csv.writer(buf,lineterminator='\n');writer.writerow(fields)
    for t in reps:
        writer.writerow([t['panel'],t['family'],*t['key'],t['arm'],t['truth'],t['classification'],t['action'],t['method'],
                         *t['original_ppq'],t['lower_ppq'],t['upper_ppq'],t['terms'],t['attempted'],t['id']])
    store(out/'cases.csv',buf.getvalue().encode())
    print('scored',len(all_rows),len(reps),len(inputs),parity,distinct)
if __name__=='__main__':
    os.umask(0o077);score(*map(Path,sys.argv[1:4]))
