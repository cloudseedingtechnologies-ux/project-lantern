"""Read-only six-key merge. Pass parent, main, small, independent/return and a fresh output path."""
from pathlib import Path
import json,csv,sys,hashlib,re
from collections import Counter

def need(x,*why):
    if not x:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):
    need(re.fullmatch('[0-9a-f]{256}',x),'64 BF16 words')
    return bytes.fromhex(x)
def pct(i):
    # ppq measures relative error in 10^-15 units, hence 10^-13 percent.
    q,r=divmod(i,10**13)
    return f'{q}.{r:013d}'
def band(r,p=''):
    a,b=(r[p+x+'_ppq'] for x in ['lower','upper'])
    need(0<=a<=b,'ordered error')
    return a,b
def index(path):
    d={}
    for line in path.read_bytes().splitlines(keepends=True):
        row=json.loads(line);k=tuple(row['key'])
        need(len(k)==6 and k not in d,'key',k)
        d[k]=row,sha(line)
    return d
def summary(r):
    low=max(x[0] for x in r.values());hi=max(x[1] for x in r.values())
    return dict(count=len(r),lower_ppq=low,upper_ppq=hi,lower_pct=pct(low),upper_pct=pct(hi),
                maximizing_keys=[list(k) for k,v in r.items() if v[1]>=low])
def run():
    pa,ma,sm,ind,out=map(Path,sys.argv[1:])
    files=[pa/'results/reject.csv',pa/'independent/verdicts.jsonl',ma/'answers.jsonl',
           sm/'cubic.jsonl',ind/'cubic_verdicts.jsonl',ind/'verdicts_v24.jsonl']
    old,base,cub,checked,prev=map(index,files[1:])
    need(2304==len(cub) and cub.keys()==base.keys()==checked.keys()==prev.keys(),'cohort')
    oldraw={};newraw={};after={};before={}
    for k,(r,line) in cub.items():
        c=checked[k][0];m,h=base[k];p=prev[k][0]
        oldraw[k]=wire(m['old']);newraw[k]=wire(r['z'])
        need(c['source_line_sha256']==line and sha(newraw[k])==c['word_sha256'] and
              p['source_line_sha256']==h and sha(oldraw[k])==p['d64_sha256'],'binding',k)
        need(r['accept'] and c['accepted'] and c['accurate'] and r['degree']==c['degree'] and r['slack']>=0,'cubic')
        after[k]=band(c);before[k]=band(p,'old_')
        need(after[k][1]<=10**14 and ((before[k][1]<=10**14) if p['old_accurate'] else before[k][0]>10**14),'limit',k)
    with files[0].open(newline='') as f:rows=list(csv.DictReader(f))
    need(len(rows)==len(old)==1728,'archive size')
    keys=[];chosen={};repairs=[];merged=[];deg=Counter()
    for i,row in enumerate(rows,1):
        k=(row['batch'],row['family'],*(int(row[f]) for f in ['prefix','draw','T','gain']))
        keys.append(k);o=old[k][0];p=prev[k][0];c=checked[k][0];m=base[k][0];r,src=cub[k]
        need(i==int(row['receipt_line'])==o['receipt_line']==p['v22_receipt_line'] and
            o['d64_sha256']==sha(oldraw[k]) and band(o)==before[k],'old vector join',i)
        take=row['status']=='MISS'
        need(row['status'] in ('PASS','MISS') and o['accurate']==int(not take),'decision',k)
        if take:
            need(int(row['dual_slack_doubled'])>0 and oldraw[k]!=newraw[k],'replacement',k)
            a,b=before[k];u,v=after[k]
            deg[r['degree']]+=1
            repairs.append([i,*k,r['degree'],pct(a),pct(b),pct(u),pct(v),o['d64_sha256'],c['word_sha256'],m['old'],r['z']])
        chosen[k]=after[k] if take else before[k]
        w=newraw[k] if take else oldraw[k]
        merged.append(dict(receipt_line=i,key=k,source='v2.4_cubic' if take else 'v2.3_preserved',
          proof_route=('degree_'+str(r['degree'])) if take else row['route'],
          vector_source_line_sha256=src if take else base[k][1],bf16_be_hex=w.hex(),word_sha256=sha(w),
          lower_ppq=chosen[k][0],upper_ppq=chosen[k][1]))
    need(set(keys)==set(old) and len(repairs)==50,'coverage')
    def payload(b):return sha(b''.join(b))
    prior=payload(oldraw[k] for k in keys)
    need(prior=='b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074','frozen')
    extra=set(cub)-set(keys)
    pairs=sorted(k for k in extra if k[0]=='original')
    dual={}
    for k in pairs:
        j=('permuted',)+k[1:]
        need(j in extra and oldraw[k]==oldraw[j] and newraw[k]==newraw[j] and
             before[k]==before[j] and after[k]==after[j] and cub[k][0]['degree']==cub[j][0]['degree'],'permutation',k)
        if before[k][0]>10**14:dual[k]=after[k]
    need((len(extra),len(pairs),len(dual))==(576,288,33),'secondary')
    repair={k:after[k] for k in keys if old[k][0]['accurate']==0}
    out.mkdir(exist_ok=False)
    with (out/'Lantern_v2_4_Repairs.csv').open('x',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('receipt_line batch family prefix draw T gain degree old_lower_pct old_upper_pct new_lower_pct new_upper_pct old_bf16_sha256 new_bf16_sha256 old_bf16_be_hex new_bf16_be_hex'.split())
        wr.writerows(repairs)
    with (out/'merged.jsonl').open('x') as f:
        for x in merged:f.write(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n')
    result=dict(inputs={k:sha(f.read_bytes()) for k,f in zip(['reject','parent_verdict','main','small','cubic_verdict','main_verdict'],files)},
        relative_units='1 ppq = 10^-15 relative = 10^-13 percent',limit='1/10',historical_vector_count=len(keys),
        preserved=1678,replaced=len(repairs),repair_degrees=dict(deg),old_payload_sha256=prior,
        merged_bf16_be_sha256=payload(wire(x['bf16_be_hex']) for x in merged),
        secondary_pairs=len(pairs),secondary_incorrect_pairs=len(dual),
        worst=dict(merged=summary(chosen),repairs=summary(repair),all_cubic=summary(after),
                   historical_cubic=summary({k:after[k] for k in keys}),secondary=summary({k:after[k] for k in pairs}),
                   secondary_repairs=summary(dual),old_replaced=summary({k:before[k] for k in repair})),
        output_sha256={p.name:sha(p.read_bytes()) for p in sorted(out.iterdir())})
    (out/'summary.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
