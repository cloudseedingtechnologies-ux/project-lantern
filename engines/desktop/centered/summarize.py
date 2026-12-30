"""Cross-check the disjoint ledger union and produce compact comparison tables."""
import sys,json,hashlib,gzip,csv,statistics
from collections import Counter
from pathlib import Path
N=Path(__file__).resolve().parent/'near'
def need(x,m):
    if not x:raise ArithmeticError(m)
def obj(p):return json.loads((N/(p+'.json')).read_bytes())
def read(p):
    with gzip.open(N/'bank_trials'/(p+'.jsonl.gz'),'rb')as f:
        for line in f:yield json.loads(line)
def save(p,rows):
    with p.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main(out):
    out.mkdir(mode=0o700)
    old=obj('centered_proof/result_v1/summary')
    up=obj('centered_proof/result_v2/summary')
    extended=obj('edge_more/extra')
    receipt=obj('edge_more/receipt')
    r=obj('transfer_audit/first')['ticks']
    stages=[('Desktop sign',1452,113),('Astra modified rows',1520,127)]
    for name,x in [('integer rows',old),('quotients',up['extra']['combined']),('extended',up['newstride']['combined']),
                   ('first cap',obj('edge_more/first')['combined']),('final',extended['combined'])]:
        stages.append((name,x['positive'],x['first_missing']))
    save(out/'coverage.csv',[dict(stage=s,positive=c,signed=2*c+1,contiguous=m-1,first_uncovered=m)for s,c,m in stages])
    before={a<<(149-k)for a,k0 in obj('centered_proof/result_v2/intervals')for k in range(k0,150)}
    digest=lambda x:hashlib.sha256(b''.join(t.to_bytes(19,'big')for t in sorted(x))).hexdigest()
    need(digest(before)==r['digest'],'base tick pin')
    new=set(receipt['extra']);pos=before|new
    cert=receipt['combined']
    need(receipt['verified'] and cert==extended['combined']==obj('bank_trials/extra')['combined'],'sets')
    need(digest(pos)==cert['positive_sha256'] and len(pos)==29886 and len(new)==31 and not new & before,'union')
    need(4397 not in pos and all(t in pos for t in range(1,4397)),'contiguous')
    by_t={}
    for name,want in [('sweep',before),('extra',new)]:
        votes=Counter()
        for row in read(name):
            t=row[0]
            need(t not in by_t and (abs(t)in want or(t==0 and name=='sweep')),'identity')
            label=row[2 if name=='sweep'else 5]
            by_t[t]=label;votes[label]+=1
        need(sum(votes.values())==2*len(want)+int(name=='sweep'),'coverage')
    need(set(by_t)==pos|{-t for t in pos}|{0},'signed')
    tally=Counter(by_t.values())
    need(tally==dict(YES=39848,NO=19925)and tally==obj('bank_trials/extra')['appended_votes'],'votes')
    save(out/'signed_ticks.csv',[dict(tick=t,tick_unit='2^-149',set='appended'if abs(t)in new else'base',example=by_t[t])for t in sorted(by_t)])
    extra_eq=obj('bank_trials/extra')['extra_signs']['0']
    eq=obj('bank_trials/sweep')['exact_equalities']+extra_eq
    need(eq==19925 and obj('bank_trials/sweep')['all_proposed_words']+obj('bank_trials/extra')['word_count']==64*len(by_t),'words')
    early=obj('bank_trials/early');check=obj('ladder_check/receipt');timing=obj('ladder_check/timing')
    need(check['status']=='PASS' and early['status']=='PASS','filters')
    rows=[];hosts=[]
    for cohort in ('trial','matched'):
        for name,x in sorted(check[cohort]['counts'].items()):
            if cohort=='trial'and name in early['totals']:need(x['products']==early['totals'][name]['multiplies'],'count')
            need((x.get('YES',0),x.get('NO',0))==((600,168)if cohort=='trial'else (54,54))and x['losses']==0,'verdict')
            profile=check[cohort]['profile'].get(name,{})
            rows.append(dict(sample=cohort,policy=name,answers=x['YES'],exclusions=x['NO'],terms=x['terms'],checks=x['checks'],
                             product_slots=x['products'],divmods=x['divmods'],word_pairs=profile.get('word_products',''),
                             max_short_operand_bits=profile.get('peak_shorter',''),lost=x['losses']))
        for name,t in sorted(timing['study'if cohort=='trial'else cohort]['ns'].items()):
            hosts.append(dict(sample=cohort,policy=name,repeats=len(t),minimum_ns=min(t),median_ns=statistics.median(t),maximum_ns=max(t)))
    save(out/'products.csv',rows);save(out/'kernel.csv',hosts)
    counts=check['trial']['counts']
    result=dict(certified_set=cert,signed_examples=dict(tally,hold=0,equalities=eq,words=len(by_t)*64),decisions_per_policy=dict(YES=600,NO=168,HOLD=0),
                product_slots={k:x['products'] for k,x in counts.items()},matched_pairs=dict(check['matched']['counts']['Guard']),
                note='One bank per signed tick in the sweep. The separate coverage theorem is conditional. Series-product counts exclude common work.')
    with (out/'headline.json').open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
    print(len(by_t),tally,eq)
if __name__=='__main__':main(Path(sys.argv[1]))
