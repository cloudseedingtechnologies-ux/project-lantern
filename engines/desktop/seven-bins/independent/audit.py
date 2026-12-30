"""Join the sealed independent answers to archived inputs, raw outputs and CSV.
Checks every vector, every method status and all submitted polynomial enclosures.
Uses no source from the producer. Run after grade.py.
python3 -IBS audit.py PATH_TO_EXTRACTED_v2.9 GRADES.jsonl.xz
"""
import json,csv,lzma,sys,io
from pathlib import Path
from collections import Counter,defaultdict
from copy import deepcopy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from grade import inputs,pins,sha,compact
from referee import need,units,residual_margin,weight_box,enclosure
RAW='d7dfd200ec02b5eb91d29c82e5245f3a14779483516fdfbba2cec30c5ac40414'
CSV='89e04121a891bb3d5113c093064b86e533cf9944f44750f423fb156a76b215e1'
REFERENCES='b2fc662000c73c978248ce6ec3fb2e0d49426e8ab1b78a5d8e78390e8f32ff6c'
DIAGNOSTIC=('low','low_shift','wide','shift')
ALL=('atlas','prefix')+DIAGNOSTIC

def one(i,entry,ref,record,spread):
    key,group,serial,T,bank,oriented=entry
    need(key==ref['key']==record[0]==spread['key'] and group==ref['group']==spread['family']
         and serial==ref['serial']==spread['label']==f'{i:04d}' and int(spread['T'])==T,'mispaired identity')
    target=''.join('%04x'%v for v in ref['words'])
    good=ref['feasible']
    sign='ZERO' if ref['equality'] else ('POS' if good else 'NEG')
    need(len(target)==256 and target==spread['nearest'] and spread['feasible']==str(int(good)),'reference')
    d,*n=zip(*(bank if T>=0 else bank[::-1]))
    need(sha(compact([abs(T),d,n]))==oriented,'oriented bank')
    f=residual_margin(n,d,tuple(map(units,ref['words'])))
    digest=sha(compact(f))
    methods=record[1]
    need(set(methods)==set(ALL),'method coverage')
    bounds=[]
    for method,row in methods.items():
        need(row[0]==target and spread[method+'_same']=='1','words')
        need(spread[method+'_accurate']==str(int(good)) and spread[method+'_true_sign']==sign
             and spread[method+'_error']=='0','accuracy')
        if method in DIAGNOSTIC:
            _,status,cert,guard,l,h,poly=row
            need(poly==digest and type(l) is type(h) is int and h>=l,'polynomial')
            need(type(guard) is int and guard in (0,1) and str(guard)==spread[method+'_nearest_proven'],'nearest flag')
            found='ZERO' if l==h==0 else 'NEG' if h<0 else 'POS' if l>0 else 'OPEN'
            need(cert==found==spread[method+'_sign'] and cert in ('OPEN',sign),'certified sign')
            gate='YES' if l>=0 else 'NO' if h<0 and guard else 'HOLD'
            need(status==gate,'gate')
            bounds.append((l,h,1920 if method in ('shift','low_shift') else 0))
        else:
            need(type(row[1]) is int and row[1] in (0,1),'delivery flag')
            status='YES' if row[1] else 'HOLD'
        need(status==spread[method] and status in ('HOLD','YES' if good else 'NO'),'wrong status')
    # Check the raw delivered enclosure as a mathematical assertion. The direct
    # margin uses the producer's orientation only for this scale comparison.
    # Increasing the precision is safe on this finite challenge. A true exact
    # constant at an endpoint can only arise from a constant polynomial (or T=0).
    bits=3072
    while True:
        lower,upper=enclosure(f,weight_box(abs(T),bits))
        if all((l<<bits)<=lower<<s and upper<<s<=(h<<bits) for l,h,s in bounds):
            break
        need(not any((l<<bits)>upper<<s or lower<<s>(h<<bits) for l,h,s in bounds),'false enclosure')
        need(bits<24576,'audit enclosure unresolved')
        bits*=2
    return oriented,bits

def alterations(i,entry,ref,record,spread):
    failed={}
    for name in ('changed coordinate 64','wrong decision','missing method','wrong key',
                 'incorrect lower endpoint','changed polynomial','missing nearest flag','incorrect reference'):
        raw=deepcopy(record);s=spread.copy();q=raw[1]['shift']
        if name=='changed coordinate 64':q[0]=q[0][:-4]+format(int(q[0][-4:],16)^1,'04x')
        if name=='wrong decision':s['shift']=q[1]='NO' if q[1]=='YES' else 'YES'
        if name=='missing method':raw[1].pop('atlas')
        if name=='wrong key':raw[0]='0'*64
        if name=='incorrect lower endpoint':q[4]=q[5]+1
        if name=='changed polynomial':q[-1]='f'*64
        if name=='missing nearest flag':q[3]=0
        if name=='incorrect reference':s['feasible']='1' if s['feasible']=='0' else '0'
        try:one(i,entry,ref,raw,s)
        except ValueError as e:failed[name]=str(e)
        else:raise ValueError('accepted altered record '+name)
    return failed

def run(root,path):
    pins()
    raw=(root/'evidence/raw.jsonl.xz').read_bytes()
    decisions=(root/'Lantern_v2_9_Decisions.csv').read_bytes()
    reference=lzma.decompress(path.read_bytes())
    need(sha(raw)==RAW and sha(decisions)==CSV and sha(reference)==REFERENCES,'receipts')
    raw_records=map(json.loads,lzma.decompress(raw).splitlines())
    csv_entries=csv.DictReader(io.StringIO(decisions.decode('utf8')))
    refs=map(json.loads,reference.splitlines())
    stats={name:Counter() for name in ALL}
    counts=Counter()
    signs=defaultdict(Counter)
    events=Counter()
    precision=Counter();rounding=Counter();bound_bits=Counter()
    ids=set();before=None
    for i,(entry,ref,record,spread) in enumerate(zip(inputs(root),refs,raw_records,csv_entries,strict=True)):
        uid,b=one(i,entry,ref,record,spread)
        if i==0:negative=alterations(i,entry,ref,record,spread)
        if i==1:
            try:one(i,entry,ref,before,spread)
            except ValueError as e:negative['swapped record']=str(e)
            else:raise ValueError('accepted wrong pairing')
        before=record
        ids.add(uid)
        category='equality' if ref['equality'] else 'positive' if ref['feasible'] else 'negative'
        for name in ALL:
            status=spread[name]
            stats[name][status]+=1
            if status=='HOLD':
                stats[name]['held_feasible' if ref['feasible'] else 'held_infeasible']+=1
        counts[category]+=1
        signs[ref['group']][category]+=1
        precision[ref['bits']]+=1;rounding[ref['rounded_at']]+=1;bound_bits[b]+=1
        events['rows']+=1
        events['primary_word_checks']+=64
        events['all_word_checks']+=64*len(ALL)
        events['enclosure_checks']+=len(DIAGNOSTIC)
        events['exact_midpoint_lanes']+=len(ref['ties'])
        events['zero_targets']+=int(ref['zero'])
        events['gained_vs_prefix']+=int(spread['shift']=='YES' and spread['prefix']!='YES')
        events['lost_vs_prefix']+=int(spread['shift']!='YES' and spread['prefix']=='YES')
        events['lost_atlas_to_prefix']+=int(spread['prefix']!='YES' and spread['atlas']=='YES')
    need(events['rows']==2400,'count')
    return dict(physical=events,distinct_oriented_banks_and_queries=len(ids),signs=counts,groups=signs,
        status=stats,adaptive_bits=precision,adaptive_rounded_at=rounding,interval_audit_bits=bound_bits,
        negative_controls=negative,grade_uncompressed_sha256=REFERENCES,
        scope='Independent adaptive numerical audit of recorded words, verdicts and polynomial intervals. No throughput or universal fixed-precision claim.')
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
