"""Join only after both gate files are frozen. Map by full key and compare all 64 BF16 words."""
import sys,json,hashlib,csv
from pathlib import Path
from collections import Counter
def need(c,msg):
    if not c:raise ArithmeticError(msg)
def sha(v):return hashlib.sha256(v).hexdigest()
def score(truth,result,out,mode='adaptive'):
    out.mkdir(mode=0o700,exist_ok=False)
    need(sha(truth.read_bytes())=='fec8f56474763f1354def36ec59fda8208fde4b3288b4e723e23ac8b65e5a4fb','truth pin')
    ref={tuple(e['key']):e for e in map(json.loads,truth.read_text().splitlines())}
    need(len(ref)==1728,'truth count')
    by={};ranks={};seen=set();hist=Counter();trans=Counter()
    csvf=(out/'D64_385.csv').open('x',newline='')
    writer=csv.writer(csvf,lineterminator='\n')
    ranks_file=(out/'rank_counts.csv').open('x',newline='')
    writer.writerow(('index','batch','family','prefix','draw','T','gain','vector_sha256','oracle','error_lower_ppq','error_upper_ppq','slots','decision','first_mixed','extra_pairs','first_v22_only','first_spectral_on_path','first_trace_on_path'))
    for idx,line in enumerate(result.read_bytes().splitlines(),1):
        ident,z,n,result_map=json.loads(line);key=tuple(ident)
        need(key in ref and key not in seen,'join')
        seen.add(key)
        g=ref[key]
        need(g['receipt_line']==idx and sha(bytes.fromhex(z))==g['d64_sha256'],'binding')
        acc=g['accurate'];was=g['gate']
        entries={};counts=Counter(calls=1,prior_pass=was,correct_defer=(1-was)*acc,wrong_defer=(1-was)*(1-acc))
        for arm in ('mixed','old'):
            rows=result_map[arm][0] if mode=='adaptive' else [r[1:] for r in result_map[arm]]
            need(all(0<=k<=n and 0<=p<=k and tr<=sp<=ok<=acc for k,p,ok,sp,tr in rows),'incorrect pass')
            ok=next((r for r in rows if r[2]),None)
            entries[arm]=ok
            counts[arm+'_solo']+=int(ok!=None)
            counts[arm+'_union']+=int(ok!=None or was)
            if was:continue
            counts[arm+'_recover']+=int(ok!=None)
            counts[arm+'_full_rank_recover']+=int(ok!=None and ok[0]>=n)
            counts[arm+'_touched_pair_recover']+=int(ok!=None and ok[1]>0)
            counts[arm+'_last_spec_fail']+=int(ok!=None and not ok[3])
            counts[arm+'_last_trace_fail']+=int(ok!=None and not ok[4])
            for lim in (0,1,2,4,8,16,32,48,64,96,128,160,192,256,320,384,448,480,504,511,512):
                tag=ranks.setdefault(lim,Counter())
                tag[arm]+=int(ok!=None and ok[0]<=lim)
                tag[arm+'_spec_valid_on_saved_path']+=int(any(r[0]<=lim and r[3] for r in rows))
                tag[arm+'_trace_valid_on_saved_path']+=int(any(r[0]<=lim and r[4] for r in rows))
            for divisor in (2,4,8):
                counts[arm+'_at_most_1_over_'+str(divisor)]+=int(ok!=None and ok[0]*divisor<=n)
        if not was:
            a=entries['mixed'];b=entries['old']
            r=a[0] if a else None;t=b[0] if b else None
            if acc:
                trans['mixed cheaper' if (r or 0)<(t or 0) else 'old cheaper' if (r or 0)>(t or 0) else 'same']+=1
                hist[str(r)]+=1
            writer.writerow([idx,*key,g['d64_sha256'],['wrong','accurate'][acc],g['lower_ppq'],g['upper_ppq'],n,'PASS' if a else 'DEFER',r,a[1] if a else None,t,next((l[0] for l in (result_map['mixed'][0] if mode=='adaptive' else [r[1:] for r in result_map['mixed']]) if l[3]),None),next((l[0] for l in (result_map['mixed'][0] if mode=='adaptive' else [r[1:] for r in result_map['mixed']]) if l[4]),None)])
        for tag in ['all',key[0],key[1],'n'+str(n),'g'+str(key[-1])]:
            by.setdefault(tag,Counter()).update(counts)
    csvf.close();need(len(seen)==1728,'complete')
    rw=csv.DictWriter(ranks_file,fieldnames=['cap']+list(ranks[0].keys()),lineterminator='\n')
    rw.writeheader()
    for k,a in sorted(ranks.items()):rw.writerow(dict(cap=k,**a))
    ranks_file.close()
    obj=dict(joined=by,first_mix_passes=hist,paired_cost=trans,verdict_sha256=sha(result.read_bytes()),truth_sha256=sha(truth.read_bytes()),frozen_prior=1343,incorrect_certified=0)
    (out/'measures.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print(by['all'],trans)
if __name__=='__main__':score(*map(Path,sys.argv[1:4]),*sys.argv[4:])
