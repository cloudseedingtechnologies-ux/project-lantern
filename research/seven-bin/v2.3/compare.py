"""Compare the paired refinement with locked unsplit decisions. Joins before scoring."""
from pathlib import Path
import json,csv,hashlib,sys,ast
from collections import Counter
def need(x,t):
    if not x:raise ArithmeticError(t)
def compare(arms,split,truth,dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    tab=[];hist={};deltas=Counter();stat=Counter();result=Counter()
    caps=(0,1,2,4,8,16,32,48,64,96,128,160,192,256,320,384,448,480,504,511,512)
    hit={k:Counter() for k in caps}
    with arms.open() as f,split.open() as g,truth.open() as h:
        for line,(l1,l2,l3) in enumerate(zip(f,g,h,strict=True),1):
            key,v,n,p=json.loads(l1)
            k,z,m,t,slack=json.loads(l2)
            rec=json.loads(l3)
            need(z==v and key==k==rec['key'] and n==m and rec['receipt_line']==line
                 and hashlib.sha256(bytes.fromhex(z)).hexdigest()==rec['d64_sha256'],'key')
            u=p['mixed'][0];w=p['old'][0]
            ok,split_ok,basic_ok=t[-1][2:]
            need(ok==(int(slack)>=0) and ok==(split_ok or basic_ok) and ok<=rec['accurate'],'split')
            # A declared deterministic routing threshold, measured after development.
            # The threshold is decided before joining to truth. Only integer covariances enter the selection.
            switch=t if p['split_preferred'] else u
            def first(seq):
                return next((j[0] for j in seq if j[2]),None)
            r,s,old,a=map(first,(u,t,w,switch))
            need((r!=None)==(s!=None)==(old!=None)==(a!=None)==bool(rec['accurate']),'vote')
            stat['all']+=1;stat['accepted']+=ok;stat['kept']+=int(rec['gate'] and ok)
            if rec['gate']:continue
            tag=key[0]+'_'+key[1]
            hist.setdefault(tag,Counter())['deferred']+=1
            result[rec['accurate']]+=1
            if ok:
                dif='improved' if a<r else 'worse' if a>r else 'equal'
                deltas[dif]+=1
                stat['pair_alone_improved']+=int(s<r)
                stat['pair_alone_lost_efficiency']+=int(s>r)
                stat['hybrid_use_pairs']+=int(p['split_preferred'])
                stat['hybrid_at_most_half']+=int(2*a<=n)
                stat['hybrid_at_most_quarter']+=int(4*a<=n)
                stat['hybrid_full_count']+=int(a>=n)
                stat['hybrid_used_extra']+=int(switch[-1][1]>0)
                hist[tag]['recovered']+=1
                hist[tag]['cap64']+=int(a<=64)
                hist[tag]['max']=max(hist[tag]['max'],a)
                for lim in caps:
                    hit[lim].update({'old':int(old<=lim),'mixed':int(r<=lim),'contrast':int(s<=lim),'routed':int(a<=lim)})
            tab.append([line,*key,rec['d64_sha256'],'accurate' if rec['accurate'] else 'incorrect',rec['lower_ppq'],rec['upper_ppq'],
               'PASS' if ok else 'DEFER',old,r,s,'contrast' if p['split_preferred'] else 'mixed',a,switch[-1][1]])
    need(stat['all']==1728 and len(tab)==385 and result[1]==335 and result[0]==50,'coverage')
    with (dest/'Lantern_v2_3_385.csv').open('x') as f:
        q=csv.writer(f,lineterminator='\n')
        q.writerow('receipt_line,batch,family,prefix,draw,T,gain,bf16_sha256,independent_verdict,lower_1e15,upper_1e15,certificate,old_first,mixed_first,contrast_first,route,selected_terms_at_pass,pair_terms_at_last_check'.split(','))
        q.writerows(tab)
    with (dest/'budgets.csv').open('x') as f:
        q=csv.writer(f,lineterminator='\n');q.writerow(['budget','old','mixed','contrast','routed'])
        for lim,c in hit.items():q.writerow([lim,*[c[v] for v in ('old','mixed','contrast','routed')]])
    obj=dict(hist=hist,stats=stat,paired_change=deltas)
    (dest/'counts.json').write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
    print(stat,deltas)
if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
