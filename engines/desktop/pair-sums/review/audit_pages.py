"""Tight interval for untouched cold pages conditional on the recorded per-head counts.

Portable CPython. Read only pinned ZIP members, no code from those archives.
Usage: python3 -IBS review/audit_pages.py drive
"""
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from hashlib import sha256
import io,json,sys,zipfile
AUX='34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c'
V24='f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac'
DEV={'jag':'NVIDIA GeForce RTX 3090','cth':'NVIDIA GeForce RTX 3080 Ti'}


def require(cond,why):
    if not cond: raise ValueError(why)


def digest(blob): return sha256(blob).hexdigest()


def readpack(folder,pattern,pin,n):
    file,=folder.glob(pattern)
    raw=file.read_bytes()
    require(digest(raw)==pin,'outer digest')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        allfiles={k:z.read(k) for k in z.namelist()}
        require(len(allfiles)==len(z.infolist())==n,'member count')
        lines=allfiles.pop('SHA256SUMS').decode().splitlines()
        expected={line[66:]:line[:64] for line in lines if line[64:66]=='  '}
        require(len(allfiles)==len(lines) and expected=={k:digest(b) for k,b in allfiles.items()},'member identity')
        return allfiles


def bounds(page_count,counts,hit,union):
    """Sharp for the information specified, ignoring any extra constraints of the engine."""
    p=page_count
    require(type(p)==int and p>=1 and type(union)==int and len(counts)>0,'domain')
    require(all(type(g)==int and 0<=g<len(counts) for g in hit),'group')
    free_lo=free_hi=hit_lo=hit_hi=0
    for g,vec in enumerate(counts):
        require(len(vec)>0 and all(type(h)==int and 0<=h<=p for h in vec),'head count')
        a,b=max(vec),min(p,sum(vec))
        if g in hit: hit_lo+=a;hit_hi+=b
        else:free_lo+=a;free_hi+=b
    low=max(free_lo,union-hit_hi)
    high=min(free_hi,union-hit_lo)
    require(0<=low<=high,'infeasible physical union')
    total_free=(len(counts)-len(hit))*p
    return total_free-high,total_free-low


def tiny_cases():
    groups=checked=0
    for p,ng in [(1,2),(2,2),(2,3),(3,2)]:
        observed=defaultdict(set)
        for raw in product(range(1<<p),repeat=2*ng):
            groups+=1
            counts=tuple((a.bit_count(),b.bit_count()) for a,b in zip(raw[::2],raw[1::2]))
            u=tuple((a|b).bit_count() for a,b in zip(raw[::2],raw[1::2]))
            for mask in range(1<<ng):
                hit=frozenset(g for g in range(ng) if (mask>>g)&1)
                observed[counts,hit,sum(u)].add(sum(p-x for i,x in enumerate(u) if i not in hit))
        for (sizes,hit,active),possible in observed.items():
            a,b=bounds(p,sizes,hit,active)
            require(possible==set(range(a,b+1)),'tiny case')
            checked+=1
    for data in [(3,[(1,2)],{0},1),(3,[(1,1)],{0},3),(3,[(3,4)],set(),2),(1,[(1,0)],{1},1)]:
        try:bounds(*data)
        except ValueError:pass
        else:raise AssertionError('invalid mask input accepted')
    return dict(mask_tuples=groups,conditioned_states=checked,invalid_inputs_rejected=4)


def saved_count(total,pct):
    # Above 10% the published six significant digits give four decimal places.
    # 0.000051 percent admits terminal rounding and is less than half a page here.
    x=F(str(pct))
    require(0<=x<=100 and 0<total<=10656,'percent')
    k=round(total*x/100)
    require(abs(F(100*k,total)-x)<=F(51,10**6),'nonphysical percentage')
    return k


def audit_one(data,ver,dev):
    latest=ver=='v72_4_1';old=ver=='v72_3'
    prefix=('results_v72_4_1/' if latest else 'audit_results/')+dev+'_'
    sumfile=prefix+('real_llm_bf16.json' if latest else ver+'_audit_sum.json')
    perfile=prefix+ver+'_perhead_626.jsonl'
    sm=json.loads(data[sumfile])
    require(sm['gpu']==DEV[dev] and sm['deliv_fmt']==2,'summary provenance')
    by_file=defaultdict(list)
    for line in data[perfile].splitlines():
        h=json.loads(line)
        require(h['machine']==DEV[dev] and h['fmt']=='BF16' and type(h['gpu_certified']) is bool,
                'head provenance')
        by_file[h['file']].append(h)
    require(len(by_file)==len(sm['files'])==44,'file coverage')
    total=Counter();detail={};identities={}
    for r in sm['files']:
        name=r['file']
        require(name not in detail,'file duplication')
        q,k,t=r['H_q'],r['H_kv'],r['T']
        rep=q//k
        p=r['cold_pages' if old else 'P_cold']
        require(rep*k==q and 4+128*(p+int(not old))==t,'layout')
        identities[name]=(q,k,t)
        pct=r['phys_gqa_kv_skip_pct' if old else 'cold_kvSkip_pct']
        saved=saved_count(k*p,pct)
        union=k*p-saved
        heads=sorted(by_file[name],key=lambda h:h['head'])
        require([v['head'] for v in heads]==list(range(q)),'missing or duplicate head')
        require(all(h['gpu_total_cold_pages']==p and h['T']==t for h in heads),'page counts')
        fb=[h['head'] for h in heads if not h['gpu_certified']]
        require(len(fb)==r['t2_cert' if latest else 't2_esc'] and not r['t3_cert' if latest else 't3_esc']
                and not r.get('refused',0),'fallback total')
        require(all(h['final_status']=='TIER2_CPU_B5_CERT' and h['delivered'] for h in heads
                    if not h['gpu_certified']),'fallback outcomes')
        groups={h//rep for h in fb}
        counts=[[h['gpu_active_pages'] for h in heads[g*rep:(g+1)*rep]] for g in range(k)]
        lo,hi=bounds(p,counts,groups,union)
        full_cost=union+len(groups)*p
        baseline=max(0,saved-len(groups)*p)
        require(baseline<=lo<=hi<=saved,'old bound')
        total.update(dict(heads=q,files=1,common_pages=k*((t-4)//128),cold_pages=k*p,gpu_active=union,
                          gpu_skipped=saved,declines=len(fb),fallback_groups=len(groups),
                          full_group_reads=len(groups)*p,prior_lower=baseline,lower=lo,upper=hi,
                          full_reread_model=full_cost,missing_only_min=k*p-hi,missing_only_max=k*p-lo))
        detail[name]=dict(gpu_active=union,untouched=[lo,hi],fallback_groups=sorted(groups),
            fallback_heads=fb,group_counts=counts,pages_each=p,full_reread_model=full_cost)
    require(total['heads']==626 and total['common_pages']==10656,'head and denominator check')
    require(total['gpu_skipped']==saved_count(total['cold_pages'],
             sm['summary']['overall_phys_gqa_kv_skip_pct' if old else 'overall_cold_kvSkip_pct']),'member and global percentages')
    return dict(total=total,detail=detail),identities


def audit(folder):
    data=readpack(folder,'Lantern_V72_4_1*zip',AUX,113)
    main=readpack(folder,'Lantern_V2_4_OrderIndep*zip',V24,114)
    versions={}
    identity=None
    for v in ('v72_3','v72_4','v72_4_1'):
        for d in DEV:
            receipt,keys=audit_one(data,v,d)
            if identity is None: identity=keys
            require(keys==identity,'common file support')
            if v in versions: require(versions[v]==receipt,'device parity')
            versions[v]=receipt
    latest=versions['v72_4_1'];first=versions['v72_3']['total']
    last=latest['total']
    gain=[last['lower']-first['upper'],last['upper']-first['lower']]
    link=[]
    for k,b in sorted(main.items()):
        if not k.startswith('true_e2e_bench/results_interleaved/jag_kv32_e2e_') or not k.endswith('.json'): continue
        r=json.loads(b);s=latest['detail'][r['rkv_file']]
        require(r['gpu']==DEV['jag'] and r['t2_cpu_fallback_heads']==len(s['fallback_heads']) and
                r['fetched_kv_pages']==s['gpu_active'] and r['P_cold']==s['pages_each'] and
                r['total_cold_kv_pages']==len(s['group_counts'])*s['pages_each'],'layout or count disagreement')
        requests=s['full_reread_model']
        unique=[r['total_cold_kv_pages']-x for x in reversed(s['untouched'])]
        link.append(dict(file=r['rkv_file'],gpu_pages=r['fetched_kv_pages'],repeat_group_ids=s['fallback_groups'],
                     pages_if_route_repeats=requests,unique_pages_if_route_repeats=unique,
                     bytes_if_route_repeats=requests*32768,redundant_pages_if_route_repeats=[requests-x for x in reversed(unique)]))
    require(len(link)==4,'matched benchmark layers')
    return dict(v24_sha256=V24,v7241_sha256=AUX,scope='Both device tables match. Counts for each device, computed once.',
           interpretation='Unique untouched cold pages after all fallback groups read. Full reread is a traffic model, not measured disk I/O.',
           v7241_minus_v723_interval=gain,results=versions,conditional_link_to_jag_interleaved=link,
           validation=tiny_cases())

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
