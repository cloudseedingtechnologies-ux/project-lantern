"""Independent arithmetic audit of the original observation stream, with no engine execution."""
import csv, hashlib, io, json, os, sys, struct, zipfile
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arithmetic import F,D,controls,need,doubles,word,packed,asbytes,link4,power
from observed import rows,hx,sha,geometry,check_progress,fast_channel
from profile_mass import tier,proof_examples
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
RAW='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66'
ELF='eb34bd71ec5be95c64962766d6c1c8f154f012fce29e2ed98c087e6bd4156975'
PINS={'pinned-intake/receiver.cjs':'237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47',
      'pinned-intake/REQUESTS.csv':'3b7b3c6b63ce1cd786aa47be69c122aa715049ca3eb7aae4fa5279a9632c6d65',
      'reconciled/full-pass-keys.jsonl':'af0e4a88eb9f2193c2eaf581860f7472f8516b1b721ae054bb80f96e3059411a'}
MODES=['FP64','FP32','BF16']
def line(r):return (json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(p,b):
    with p.open('xb') as f:f.write(b)
    need(p.read_bytes()==b,'reread')
def tabular(items,cols):
    f=io.StringIO();w=csv.DictWriter(f,cols,lineterminator='\n',extrasaction='ignore')
    w.writeheader();w.writerows(items);return f.getvalue().encode()
def read(old):
    for k,h in PINS.items():need(sha((old/k).read_bytes())==h,'input pin '+k)
    p=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    need(sha(p.read_bytes())==RC1,'rc1 pin')
    with zipfile.ZipFile(p) as z:
        def rd(f):return z.read(p.stem+'/'+f)
        cap=json.loads(rd('evidence/capture.json'))
        need(cap['executable_sha256']==ELF and sha(rd('probe.cpp'))==cap['observer_sha256'],'capture')
        raw=rd('evidence/raw.txt')
        need(sha(raw)==RAW==cap['raw_sha256'],'raw')
        labels=list(csv.DictReader(io.TextIOWrapper(io.BytesIO(rd('results/rows.csv')),encoding='ascii')))
    fp=[json.loads(s) for s in (old/'reconciled/full-pass-keys.jsonl').read_text('ascii').splitlines()]
    requests=list(csv.DictReader((old/'pinned-intake/REQUESTS.csv').read_text('ascii').splitlines()))
    need(len(labels)==len(requests)==3708 and len(fp)==324,'baseline lengths')
    return io.BytesIO(raw),labels,requests,fp,cap

def main(old,out):
    raw,labels,requests,fp,cap=read(old)
    records=[];profiles={};count=Counter();oldkeys=[];unique=set()
    scope=Counter();distinct=defaultdict(set);charges=Counter();flags=Counter()
    input_hash=hashlib.sha256((618).to_bytes(4,'little'))
    for i in range(618):
        src,packets,qh,wire,rs,w=rows(raw,i);sd=sha(src);input_hash.update(src)
        for j,b in enumerate(rs):
            a=b.split();mode=MODES[j//2];p=[53,24,8][j//2];fb=j%2==0
            label=labels[6*i+j];req=requests[6*i+j]
            key=[i,sd,mode,fb]
            need(len(a)==21 and a[:4]==[b'R',str(i).encode(),str(j//2).encode(),b'1' if fb else b'0'],'raw identity')
            need([int(req['index']),req['stored_sha256'],req['format'],bool(int(req['fallback']))]==key
                 and req['query_sha256']==qh and req['reference_wire_sha256']==wire,'request identity')
            need([int(label['index']),label['stored_sha256'],label['mode'],bool(int(label['fallback']))]==key
                 and label['raw_sha256']==sha(b),'result identity')
            status=int(a[5]);historical=label['fixture_evidence']=='PASS'
            if historical:oldkeys.append(key);unique.add(tuple(key[1:]))
            if status!=2 and not historical:continue
            need(status in (0,2) and a[4]==b'1' and a[12:14]==[b'0',b'0'],'scope')
            need([int(x) for x in a[6:10]]==[int(status==k) for k in range(4)],'route counters')
            bits=int(a[11]);fetch=3+int(bits==4)
            need(bits in (0,4) and hx(a[16])==b'\1'*fetch+b'\0'*(8-fetch) and int(a[14])==fetch
                 and int(a[15])==sum(map(len,packets[:fetch])),'fetch')
            budgets,y,z=[hx(a[k]) for k in (17,19,20)]
            need(hx(a[18])==bytes(8) and len(budgets)==48 and len(y)==len(z)==512,'shape')
            values=doubles(budgets)
            need(values==tuple(F(label[k]) for k in ('b_repr','b_weight','b_prog','b_arith','b_output','E_pre')),'budget join')
            gaps,c,v=geometry(src)
            item=dict(index=i,mode=mode,fallback=int(fb),stored_sha256=sd,query_sha256=qh,wire_sha256=wire,
                      call_sha256=sha(b),nominal_sha256=sha(y),final_sha256=sha(z),historical=label['fixture_evidence'],
                      original_accuracy=label['accuracy'],original_proxy=label['proxy'],bits=bits,
                      charge_hex=word(values[3]),prior_order=label['w_sum_all_orders'])
            if status==2:
                need(fb and c is not None and c==int(label['axis']),'tier status')
                check_progress(src[17536:],packets[1],packets[3],bits)
                res,arr=tier(gaps,v,c,p,(budgets,y,z));item.update(res);mass=F(item['numerator'],D)
                need(historical==(item['wraps']==0),'historical pass relation')
                need(item['maxima']==int(label['m']) and item['relative_sign']==int(label['v']),'raw classes')
                need(int(label['reversed_weights'])==item['reversed_intervals'],'reversed intervals')
                count['tier']+=1;count['tier_reversed_calls']+=int(bool(item['reversed_intervals']))
                count['tier_reversed_positions']+=item['reversed_intervals'];count['tier_wrapped_positions']+=item['wraps']
                count['tier_nonzero_output_budget']+=int(bool(values[4]))
                if item['wraps']:
                    need((values[1]==0)==(item['reversed_intervals']==132),'zero weight charge signature')
                    count['tier_all_intervals_reversed_zero_weight_charge']+=int(not values[1])
                    flags[f"m{item['maxima']}_wrapped{item['wraps']}_sign{item['relative_sign']}"]+=1
                if arr:
                    case=f"m{item['maxima']}_relative{item['relative_sign']}"
                    need(profiles.setdefault(case,arr)==arr,'profile mismatch across rows')
                    item['profile_table']=case
                    if item['maxima']==1:charges[f"coordinate_{c}_{word(values[3])}"]+=1
                    expected_old='HOLD' if item['maxima']==1 else 'FAIL'
                    need(label['w_sum_all_orders']==expected_old,'old order')
                item['engine_path']='tier1b'
            else:
                need(historical and c is None and not v and all(g>=0 for g in gaps),'fast zero control')
                check_progress(src[17536:],packets[1],packets[3],bits)
                need(y==z==bytes(512) and budgets==bytes(48),'fast zero records')
                mass=fast_channel(gaps,w)
                item.update(numerator=mass.numerator,denominator=mass.denominator,engine_path='fast',
                            method='recorded_public_W_plus_independent_formula',order_scope='excluded')
                count['fast_pass']+=1
            need(F(label['w_sum'])==mass,'archived primary center mass')
            if historical:
                need(mass!=1 and label['w_normalization_feasible']=='PASS','mass and interval box')
                scope[item['order_scope']]+=1
                distinct[item['order_scope']].add(tuple(key[1:]))
            records.append(item)
    need(not raw.read(1) and input_hash.hexdigest()==cap['input_stream_sha256'],'original stream')
    need(oldkeys==fp and len(unique)==252,'canonical pass keys or settings')
    need(len(records)==612 and count['tier']==576 and count['tier_reversed_calls']==288 and count['fast_pass']==36,'partition')
    need(scope=={'excluded':252,'unresolved':72},'records-only outcome')
    need(set.union(*distinct.values())==unique and sum(map(len,distinct.values()))==252,'distinct settings')
    counts=Counter((t['method'],t.get('offset_q112')) for t in records if t['historical']=='PASS')
    need(counts=={('pinned_post_division_model',-66):144,('pinned_post_division_model',-34):144,
                  ('recorded_public_W_plus_independent_formula',None):36},'full-pass deltas')
    # Stand-alone controls ensure the arithmetic criterion can accept genuine exact sums.
    ctl=controls()
    # A positive bound is a valid upper bound even if the error is exactly zero.
    # Only the archived deterministic zero-on-exact rule allows excluding a unit solution here.
    need(link4(1,0)==0 and link4(1-F(66,D),0)>F(66,D),'arithmetic is not the error')
    counts_out=dict(calls_bound=3708,full_pass_indexed=len(fp),full_pass_settings=len(unique),audit_rows=len(records),
        tier_nominal_words=count['tier']*64,tier_final_words=count['tier']*64,tier_budget_words=count['tier']*6,
        tier_progressive_coordinates_compared=count['tier']*132*64,
        tier_q112_positions=count['tier']*132,fast_W_positions=count['fast_pass']*132,**count)
    claimed={'scope':'Archived build with no new engine execution. Counterfactual profiles are algebraic possibilities, not runs.',
       'rc1':RC1,'request_pins':PINS,'raw_sha256':RAW,'observer_sha256_in_receipt':ELF,
       'basis_channel_used':False,'counts':counts_out,
       'records_with_archived_charge_rule':dict(scope),
       'same_distinct_settings':{k:len(v) for k,v in distinct.items()},
       'recorded_compiler_model':{'nonunit':324,'unit':0,'unresolved':0,
            'tier_1max_deficit_q112_66':144,'tier_2max_deficit_q112_34':144,'fast_helper_nonunit':36,
            'proof_scope':'Requires separate static binding of the receipt-pinned image. Inferred centers, no native proof.'},
       'no_change':dict(historical_full=324,historical_unique_settings=252,interval_unit_feasible=324,real_v72='HOLD'),
       'reversed_class_counts':dict(flags),'charge_words_one_maximum':dict(charges),
       'counterfactual_same_exact_dot_pairs':proof_examples(),'charge_controls':ctl}
    out.mkdir(mode=0o700,exist_ok=False)
    put(out/'center-ledger.jsonl',b''.join(map(line,records)))
    columns=('index','stored_sha256','mode','fallback','historical','engine_path','axis','maxima','relative_sign','direction',
             'bits','wraps','reversed_intervals','original_accuracy','original_proxy','prior_order','order_scope',
             'offset_q112','dot_q112','charge_hex','profile_table','method','call_sha256')
    put(out/'centers.csv',tabular(records,columns))
    fitrows=[]
    for k,arr in sorted(profiles.items()):
        for e,n,o,y,m in arr:fitrows.append(dict(case=k,e=e,k=n,mass_offset=o,oriented_dot_offset=y,profile_count=m))
    put(out/'compatible-profiles.csv',tabular(fitrows,('case','e','k','mass_offset','oriented_dot_offset','profile_count')))
    claimed['tables']={p.name:sha(p.read_bytes()) for p in sorted(out.iterdir())}
    put(out/'centers.json',(json.dumps(claimed,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(counts_out,sort_keys=True))
    print('Recorded charges',scope,'distinct',claimed['same_distinct_settings'],'pinned compiled rule',counts)
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS center_audit.py EXTRACTED_RESUME.1 NEW_DIRECTORY')
    main(*map(Path,sys.argv[1:]))
