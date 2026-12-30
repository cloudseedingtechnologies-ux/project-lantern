"""Join decisions by identity only after all selector outputs have been recorded."""
import os,sys,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import *

def load_rows(d):
    raw=(d/'decisions.jsonl').read_bytes()
    meta=json.loads((d/'summary.json').read_bytes())
    rows=[json.loads(x) for x in raw.splitlines()]
    need(sha(raw)==meta['decisions_sha256'] and len(rows)==len({tuple(r['key'])for r in rows})==1728,'results')
    return meta,{tuple(r['key']):r for r in rows}

def contrast(old,new):
    need(old.keys()==new.keys(),'keys')
    stats={}
    changed=[]
    for key,a in old.items():
        b=new[key]
        if a['hex']!=b['hex'] or a['status']!=b['status']:
            changed.append(dict(key=key,before=a['status'],after=b['status'],words_equal=a['hex']==b['hex']))
    stats['changed']=changed
    for field in ['k','cost']:
        extra=[dict(key=k,old=a[field],new=new[k][field])for k,a in old.items()if new[k][field]>a[field]]
        stats[field]=dict(increased=extra,decreased=sum(new[k][field]<a[field]for k,a in old.items()),
                          tied=sum(new[k][field]==a[field]for k,a in old.items()))
    return stats

def reduce(root):
    orig,old=load_rows(root/'legacy')
    need(orig['decisions_sha256']==ORIGINAL,'archive pins')
    compact=root/'historical.json.gz'
    historical=json.loads(gzip.decompress(compact.read_bytes())) if compact.is_file() else {}
    rows={}
    for tag in ('legacy','joint','refined','coarse','ols256','ols272','omp272','trigger272','triggeromp272','tiltompo',
                'mirror','tilt240','bench/02_tiltfusedhybrid'):
        if tag not in historical:
            meta,new=load_rows(root/tag)
            timing=json.loads((root/tag/'timing.json').read_bytes())
        else:
            meta,timing,data=historical[tag]
            need(len(data)==1728,'historical count')
            new={key:dict(old[key],cost=sum(path),k=path[-1],path=path,status=status) for key,(status,path) in zip(old,data,strict=True)}
            need(sha(b''.join(j(row)for row in new.values()))==meta['decisions_sha256'],'historical bytes')
        need(meta['d64_sha256']==D64,'payload')
        note=contrast(old,new)
        row={k:meta[k] for k in ('sum_final','sum_attempted','max_final','proof_calls','counts','decisions_sha256')}
        if tag in ('mirror','tilt240'):need(not note['changed'],'main decisions')
        row.update(cpu_s=timing['cpu_s'],comparison=note,options=timing.get('options',{}))
        rows[tag]=row
    timings=json.loads((root/'bench/timings.json').read_bytes())
    totals={}
    for tag,ref in (('mirror','legacy'),('tiltfused','tilt240')):
        runs=[r for r in timings if r['tag']==tag]
        need(len(runs)==3 and all(r['decisions_sha256']==rows[ref]['decisions_sha256'] for r in runs),'repeatability')
        if tag=='tiltfused':
            target=json.loads((root/'tilt240/summary.json').read_bytes())['proof_source_sha256']
            need(all(r['proof_source_sha256']==target for r in runs),'repeatable integer proofs')
        total={k:statistics.median(r[k] for r in runs) for k in ('wall','cpu','peak_rss_linux_kib')}
        total['cpu_range']=[min(r['cpu']for r in runs),max(r['cpu']for r in runs)]
        total['median_components']={k:statistics.median(r['tally'].get(k,0)for r in runs) for k in
             ('base_seal_s','refine_s','base_queries_s','dictionary_s','search_s','zero_proofs_s','proof_s')}
        total['work']={k:v for k,v in runs[0]['tally'].items()if not k.endswith('_s')}
        totals[tag]=total
    return dict(benchmark=totals,development_runs=rows,decision_stream=D64)

if __name__=='__main__':
    os.umask(0o077)
    ans=reduce(Path(__file__).resolve().parent)
    dump(Path(sys.argv[1]),ans)
    print(json.dumps(ans['benchmark'],indent=2))
