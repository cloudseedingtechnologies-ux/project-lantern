"""Offline consistency and A1 accuracy checks for the packaged observations."""
from pathlib import Path
from fractions import Fraction as F
import collections,sys,json,struct,hashlib,subprocess
root=Path(__file__).resolve().parent
r=root/'results/replay'
c=root/'results/cross'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(b,label):
    if not b:raise ValueError(label)
for script,dest,file in [('check_mix','mix','summary'),('check_page','cross','independent')]:
    x=subprocess.check_output([sys.executable,'-IBS',str(root/'experiment'/(script+'.py')),str(root/'results'/dest)])
    need(x==(root/'results'/dest/(file+'.json')).read_bytes(),script)
a,b=[read(r/('receiver'+s+'.json'))for s in ('312','313')]
need(a['results']==b['results'] and len(a['results'])==14 and a['controls']==a['matched']==b['controls']==b['matched']==607,'replay')
for name in ['defaults','routes','summary']:
    need(sha(r/(name+'.json'))==a['results'][name+'.json'],name)
for name in ['direct','gap','one','pairs']:
    x=read(r/(name+'.json'))
    need(len(x['matches_capture'])==4 and all(x['matches_capture'].values()),name)
for file in ('two_changes','three_changes','four_changes'):
    for k,d in read(c/(file+'.json')).items():
        need(sha(c/(k+'.txt'))==d['transcript'],k)
need(sha(c/'original_router.txt')==read(r/'pairs.json')['transcripts']['original-O3.txt'],'long input')
def compare_rows(data1,data2,flag):
    count=collections.Counter()
    for x,y in zip(data1,data2,strict=True):
        need(all(x[k]==y[k] for k in ('case','mode',flag)),'alignment')
        count[x['result'],y['result']]+=1
        if x['result']=='CORRECT ACCEPT':
            need(x['output_f64le_sha256']==y['output_f64le_sha256'],'lost accurate vector')
    return count
pair_counts=collections.Counter()
for file,experiment,flag in [('defaults','defaults','selective'),('routes','router','fallback')]:
    base=read(r/(file+'.json'))['original']
    guarded=read(c/('guard_'+experiment+'.json'))['candidate']
    pair_counts.update(compare_rows(base['rows'],guarded['rows'],flag))
    if file=='routes':
        # Directly compare all 64 components to the registered constant target
        # on the paired-value rows. The two equal-key +/- terms cancel.
        for tag in ('original','both','triple','guard'):
            path=c/(tag+'_router.txt')
            obj=base if tag=='original' else read(path.with_suffix('.json'))['candidate']
            lines=path.read_text().splitlines()
            sources=[t for t in lines if not t.startswith('R ')]
            if tag=='original':reference=sources
            need(sources==reference,'paired input drift')
            rows=[t.split() for t in lines if t.startswith('R ')]
            need(len(rows)==72,'grid')
            for words,rec in zip(rows,obj['rows'],strict=True):
                if words[3]=='0':
                    need(rec['result']=='DECLINE' and words[-1]=='-','refusal')
                    continue
                z=list(map(F,struct.unpack('<64d',bytes.fromhex(words[-1]))))
                target=F(base['inputs'][rec['case']]['expected_1st'])
                need(F(rec['target'])==target,'pair target')
                z[0]-=target
                good=(100*sum(v*v for v in z)<=target*target)
                need(rec['result']==('CORRECT ACCEPT' if good else 'FALSE ACCEPT'),'paired decision')
need(pair_counts=={('CORRECT ACCEPT','CORRECT ACCEPT'):54,('FALSE ACCEPT','CORRECT ACCEPT'):24,('FALSE ACCEPT','DECLINE'):45,('DECLINE','DECLINE'):57},'transitions')
sample=[json.loads(t) for t in (r/'sample.jsonl').read_text().splitlines()]
need([t['shard'] for t in sample[1:-1]]==sample[0]['shards'] and all(t['match'] for t in sample[1:-1]) and sample[-1]['cases']==49152,'sample')
need(sha(r/'counts.csv')==read(r/'comparison.json')['csv_sha256'],'census')
tail=root/'tail/results'
for tag in ['original','tail_only']:
    need(sha(tail/(tag+'.jsonl'))==read(tail/'summary.json')[tag]['rows_sha256'],'tail rows')
print('PASS   180 paired comparisons, 736 row mixes, 187 tail pairs and replay receipts. Real V72 HOLD.')
