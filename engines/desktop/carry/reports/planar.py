"""Combine experiments only after matching all identities, reference digests and selected outputs."""
import csv,sys,itertools,json
from collections import defaultdict,Counter
from pathlib import Path
FOLDERS={
 'dev':'plane folddev stridedev weavedev raydev atlasdev',
 'hard':'oblique stridehard weavehard rayhard atlasblind',
 'new':'stridenew weavenew raynew atlasnew',
 'transfer':'weavetransfer raytransfer atlastransfer',
 'grid':'raygrid stampgrid twingrid atlasgrid',
 'repeat':'stamprepeat twinrepeat atlasrepeat',
 'confirm':'twinconfirm atlasconfirm'
}
SIZES=dict(dev=512,hard=512,new=384,transfer=256,grid=4352,repeat=4352,confirm=4352)
def need(x,s):
    if not x:raise ValueError(s)
def rows(path):
    with path.open(newline='') as f:yield from csv.DictReader(f)
def save(path,rs):
    with path.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n')
        w.writeheader();w.writerows(rs)
def summary(R):
    c=Counter(x['verdict']for x in R)
    def amt(key):return sum(int(x.get(key)or 0)for x in R)
    def mx(key):return max(int(x.get(key)or 0)for x in R)
    ys=[r for r in R if r['verdict']=='YES']
    return dict(n=len(R),possible=sum(x['feasible']=='POSSIBLE'for x in R),
        yes=c['YES'],impossible=c['IMPOSSIBLE'],hold=c['HOLD'],possible_hold=sum(x['feasible']=='POSSIBLE'and x['verdict']=='HOLD'for x in R),
        exact_nearest=sum(x['actual']==x['nearest']for x in ys),
        skipped_accurate_attempts=sum(int(x['accurate_skipped']) if 'accurate_skipped'in x else int(x['verdict']!='YES'and x['proposal_verdict']=='PASS')for x in R),
        credits=amt('credits'),max_credits=mx('credits'),visits=amt('visits'),max_visits=mx('visits'),
        read_bytes=512*amt('visits'),rom_bytes=amt('rom_bytes'),max_peak=mx('peak')or'',
        worst_upper=max((float(r['upper'])for r in ys if r['upper']),default=''))
def diff(A,B):
    y=lambda x:x['verdict']=='YES'
    out=Counter()
    for a,b in zip(A,B,strict=True):
        out['gain']+=int(not y(a)and y(b))
        out['loss']+=int(y(a)and not y(b))
        out['same']+=int(y(a)and y(b)and a['actual']==b['actual'])
        out['changed']+=int(y(a)and y(b)and a['actual']!=b['actual'])
        out['new_exclusions']+=int(b['verdict']=='IMPOSSIBLE'and a['verdict']!='IMPOSSIBLE')
        out['lost_exclusions']+=int(a['verdict']=='IMPOSSIBLE'and b['verdict']!='IMPOSSIBLE')
        out['new_holds']+=int(b['verdict']=='HOLD'and a['verdict']!='HOLD')
        out['fewer_holds']+=int(a['verdict']=='HOLD'and b['verdict']!='HOLD')
        out['delta_credits']+=int(b['credits'])-int(a['credits'])
        out['delta_records']+=int(b['visits'])-int(a['visits'])
    return out
def run(src,dst):
    dst.mkdir()
    results=[];families=[];moves=[];holds=[];panels=[];pairs=[];setup=[]
    for p,F in FOLDERS.items():
        stores=defaultdict(dict);refs={}
        keys='name family raw a b index'.split()
        for folder in F.split():
            if folder.startswith('atlas'):
                for r in rows(src/folder/'builds.csv'):
                    setup.append(dict(panel=p,**r))
            for r in rows(src/folder/'ledger.csv'):
                k=tuple(r[i]for i in keys)
                if 'method'in r:t=r['method']
                else:t='Initial'+r['policy']+r['d']
                need(k not in stores[t],('repetition',p,t,k))
                stores[t][k]=r
                ref=(r['feasible'],r['nearest'])
                need(refs.setdefault(k,ref)==ref,('ref',k,ref,refs[k]))
                need(r['verdict']in('YES','HOLD','IMPOSSIBLE') and r['feasible']in('POSSIBLE','IMPOSSIBLE'),'verdict')
                need(bool(r['actual'])==(r['verdict']=='YES'),'output')
                need(r['verdict']=='HOLD'or (r['verdict']=='YES')==(ref[0]=='POSSIBLE'),'feasibility')
                need(int(r['visits'])<=15 and int(r['credits'])<=24576 and int(r['peak']or 0)<=1023,'cap')
                if r['verdict']=='HOLD':holds.append(dict(panel=p,method=t,**{i:r[i]for i in keys+['reason','proposal','feasible','nearest','visits','credits','proof']}))
        need(len(refs)==SIZES[p],p)
        order=sorted(refs);sample=stores['All544']
        need(all(A.keys()==refs.keys()for A in stores.values()),'matched coverage')
        panels.append(dict(panel=p,n=len(refs),streams=len({k[0]for k in order}),physical=len({k[2]for k in order}),
            methods=len(stores),possible=sum(r[0]=='POSSIBLE'for r in refs.values()),records=len(refs)*len(stores)))
        if p=='dev':
            for t in ('Sieve14','Sieve16'):
                for k in order:
                    for field in ('verdict','actual','credits','visits','nearest'):
                        need(stores[t][k][field]==stores['Initial'+t][k][field],('initial',t,k,field))
        M={t:[stores[t][k]for k in order]for t in sorted(stores)}
        for t,R in M.items():
            stat=summary(R)
            results.append(dict(panel=p,method=t,**stat))
            for h in sorted({x['family']for x in R}):
                families.append(dict(panel=p,method=t,family=h,**summary([x for x in R if x['family']==h])))
            if p in ('repeat','confirm'):
                names=list(dict.fromkeys(x['name'] for x in sample.values()))
                need(len(names)==8,'pair names')
                for i in range(4):
                    a,b=[[x for x in R if x['name']==names[j]]for j in (2*i,2*i+1)]
                    need(len(a)==544 and all((u['a'],u['b'],u['nearest'],u['feasible'])==(v['a'],v['b'],v['nearest'],v['feasible'])for u,v in zip(a,b,strict=True)),'twin keys')
                    same=all(u['tree']==v['tree']for u,v in zip(a,b))
                    equal=sum(all(u[j]==v[j]for j in ('reason','verdict','actual','credits','visits'))for u,v in zip(a,b))
                    if t in ('Stencil','Twin'):need(same and equal==544,'representation invariant')
                    pairs.append(dict(panel=p,pair=i,name=a[0]['family'],method=t,tree_equal=int(same),same_decision_words_cost_visits=equal,**diff(a,b)))
        for t,u in itertools.permutations(M,2):
            moves.append(dict(panel=p,baseline=t,challenger=u,**diff(M[t],M[u])))
        print(p,panels[-1])
    for k,rs in dict(panels=panels,results=results,families=families,changes=moves,holds=holds,twins=pairs,atlas_setup=setup).items():
        save(dst/(k+'.csv'),rs)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
