"""Fast readback of the completed study. Replays metadata and imported counts only."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import importlib.util

STUDY=Path(__file__).resolve().parent
sys.path.insert(0,str(STUDY.parent))
import extended


def require(ok,question):
    if not ok:
        raise ValueError('study discrepancy / '+str(question))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def import_sibling(name, file):
    where=importlib.util.spec_from_file_location(name,file)
    module=importlib.util.module_from_spec(where)
    where.loader.exec_module(module)
    return module


def validate(root=STUDY):
    data=root/'arithmetic'
    summary=extended.summary(data)
    require(summary==json.loads((root/'summary.json').read_bytes()) and summary['complete'],'inventory')
    require(summary['shard_root']=='429964b8300c486c192d5de4a114a874ad4e7f4fa34bb7b230b21c12d43208e5',
            'pinned root')
    require(summary['attempted']==3145728 and len(list(data.iterdir()))==3073,'attempt count')
    totals=summary['counts']
    require(totals['rejected_nonfinite']==(2*1024)*8 and totals['finite']==65536*48-16384,
            'two signs and 1024 nonfinite significands in each of eight word scans')
    require(totals['reference_PASS']==totals['finite']//4 and
            totals['reference_NOT APPLICABLE']==totals['finite']//8 and
            totals['reference_FAIL']==totals['finite']*5//8,'reference permutation')
    require(not summary['first_diagnostic_disagreements'],'unexpected decimal sign')
    cmp=import_sibling('count_check',root/'census/compare.py')
    independent=cmp.compare(root/'census/counts.csv',data)
    require(independent==json.loads((root/'census/comparison.json').read_bytes()),'C++ aggregate comparison')
    require(independent['shard_root']==summary['shard_root'] and
            independent['strata_matched']==48 and independent['fields_per_shard']==10,'C++ campaign')
    require(all(totals[k]==v for k,v in independent['counts'].items()),'C++ totals')
    jobs=[json.loads(line) for line in (root/'jobs.jsonl').read_bytes().splitlines()]
    require(len(jobs)==128 and len(list((root/'logs').iterdir()))==64,'log count')
    prev=None
    for i in range(64):
        a,b=jobs[2*i:2*i+2]
        start=48*i
        stop=start+48
        filename=f'primary-{start:04d}.log'
        log=root/'logs'/filename
        require(a['shards']==[start,stop] and a['log']==filename and b['exit']==0 and
                digest(log)==b['log_sha256'] and a['nice']==15 and a['python']=='3.12.14','log identity')
        require(a['command']==['python3.12','-IBS','extended.py','--out','STUDY_OUTPUT','--start',
                str(start),'--stop',str(stop)]+(['--resume'] if i else []),'batch arguments')
        lo,hi=datetime.fromisoformat(a['start']),datetime.fromisoformat(b['stop'])
        require(hi>lo and (prev is None or lo>=prev) and abs((hi-lo).total_seconds()-b['elapsed'])<1,
                'batch time')
        prev=hi
        text=log.read_text(encoding='ascii').splitlines()
        require(text[0].split()[1:]==[a['python'],summary['experiment'],'shards',str(start),str(stop)]
                and text[-1].split()[1:]==['verified',str(1024*stop),'input/output','cases'],'job coverage')
    sample=import_sibling('post_study',root/'sample.py')
    receipt=[json.loads(line) for line in (root/'sample-313.jsonl').read_bytes().splitlines()]
    ids=list(sample.sample())
    require(len(receipt)==50 and receipt[0]['shards']==ids and receipt[0]['python']=='3.13.5'
            and receipt[0]['shard_root']==summary['shard_root'] and receipt[-1]['matches']==48
            and receipt[-1]['cases']==49152 and len({i%48 for i in ids})==48,'post-study sample')
    for i,row in zip(ids,receipt[1:-1],strict=True):
        h=json.loads((data/f'shard-{i:04d}.json').read_bytes())['digest']
        require(row==dict(match=True,digest=h,shard=i),'CPython 3.13 sample')
    return dict(interpretation='verified archival readback, no long computation repeated',
        experiment=summary['experiment'],shard_root=summary['shard_root'],shards=summary['shards'],
        attempted=summary['attempted'],counts=totals,by_family=summary['by_family'],
        jobs=64,first_start=jobs[0]['start'],last_stop=jobs[-1]['stop'],
        wall_seconds=str(jobs[-1]['total_elapsed']),cpu_seconds=str(jobs[-1]['cumulative_child_cpu_seconds']),
        observed_peak_child_kib=jobs[-1]['maxrss_kib'],python=jobs[0]['python'],
        second_python=receipt[0]['python'],sample_cases=receipt[-1]['cases'],
        cpp_count_checks=independent['fields_per_shard']*independent['shards_matched'],
        cpp_csv=independent['csv_sha256'],qualification='HOLD')


if __name__=='__main__':
    print(json.dumps(validate(),indent=2,sort_keys=True))
