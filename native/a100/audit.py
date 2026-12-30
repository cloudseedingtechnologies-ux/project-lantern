"""Original Mission 4 and 5 numerics, status fields and page accounting. Standard library only."""
from pathlib import Path
import csv,sys,json,re,math,struct,hashlib
from fractions import Fraction as F
from collections import Counter
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unpack import need,pin
def read(f):return json.loads(f.read_bytes())
def save(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def close(x,y):need(abs(float(x)-float(y))<0.000055,(x,y))
def key(x):return x['file'],x['head']
def mask(x):return int.from_bytes(bytes.fromhex(x['gpu_active_page_mask_hex']),'little')
def mix(a,x):return (a^(x+0x9e3779b97f4a7c15+(a<<6)+(a>>2)))&((1<<64)-1)
def decode(a,b):
    # Observed nonzero nominal words are normal BF16-range doubles. Round binary64 exactly by integer bit comparison.
    need(re.fullmatch('[0-9a-f]{16}',a) and re.fullmatch('[0-9a-f]{16}',b),'hex')
    x=int(a,16);z=int(b,16);u=x&((1<<63)-1)
    need(u==0 or 897<=u>>52<=1150,'normal-range premise')
    h,r=divmod(x,1<<45);w=(h+int(r>1<<44 or (r==1<<44 and h&1)))<<45
    need(w==z and ((z>>52)&2047)<1151,'BF16')
    return z
def check(x):
    tier=x['gpu_tier'];g=x['gpu_budget'];t=x['gpu_t2_budget']
    need(x['fmt']=='BF16' and x['gpu_certified'] and x['delivered'] and x['kv_group']==x['head']//7,'identity')
    need((x['gpu_t15_fp32_rescue_attempted'],x['gpu_t15_fp32_rescue_certified'],x['gpu_t2_dekker_attempted'],x['gpu_t2_dekker_certified'])==
         (tier in [15,2],tier==15,tier==2,tier==2),'events')
    if tier==2:need(0<=11*F(str(t['E_total_hi']))<=F(str(t['h_norm_lo'])),'T2')
    else:need(tier in (0,1,15) and 0<=g['K_hi']<=g['rhs_lo'],'reported slack')
    p=x['gpu_total_cold_pages'];a=mask(x)
    need(p==(x['T']-4)//128-1 and len(x['gpu_active_page_mask_hex'])==2*((p+7)//8) and a>>p==0,'width')
    need(x['gpu_active_pages']==(p if tier==15 else a.bit_count()),'stage-dependent count')
    need(len(x['delivered_f64_hex'])==len(x['nominal_f64_hex'])==128,'vector')
    return [decode(a,b)for a,b in zip(x['nominal_f64_hex'],x['delivered_f64_hex'])]
def layer(rows,base,pref):
    p=base['P_cold'];used=skipped=tranches=after=0
    need(len(rows)==28 and [x['head']for x in rows]==list(range(28)) and
         all(x['gpu_total_cold_pages']==p and x['file']==base['file']for x in rows),'group')
    for g in range(4):
        h=rows[g*7:(g+1)*7];ones=twos=fours=0
        # __ffs packs the next four ACTIVE heads irrespective of fixed group positions.
        for x in h:
            bit=mask(x)
            fours |= ones & twos & bit
            twos ^= ones & bit
            ones ^= bit
        n=(ones|twos|fours).bit_count()
        used+=n;tranches+=n+(fours&(ones|twos)).bit_count()
        need(tranches>=used,'tranches')
        if not any(x['gpu_tier'] in (2,15) for x in h):after+=p-n
    skipped=sum(p-mask(x).bit_count()for x in rows if x['gpu_tier'] in (0,1))
    close(base[pref+'cold_hSkip_pct'],100*skipped/(28*p))
    close(base[pref+'cold_kvSkip_pct'],100*(4*p-used)/(4*p))
    need(after==base[pref+'exact_untouched_kv_pages'] and base['common_denom_kv_pages']==4*(p+1),'after')
    return used,after,tranches
def summary(rows):
    d={}
    for k in ('perhead_ms','gqa_ms','prev_ms','candidate_ms','s0_ms','select_ms','s1_ms','fin_ms','t15_ms','t2_ms','projected_ms'):
            d[k]=mean(x[k] for x in rows) if rows[0][k]!=None else None
    for k in ('gqa','perhead','prev'):
        d[k+'_over_v11']=d[k+'_ms']/d['candidate_ms']
        d[k+'_wins_by_v11']=sum(x[k+'_ms']>x['candidate_ms'] for x in rows)
    d['gqa_over_projected']=d['gqa_ms']/d['projected_ms'] if d['projected_ms'] else None
    return d
def run(root,out):
    stream=[];pairs=[];layers=[];times=[];stats=[];bind=[];sumdigest=[];seals=[]
    for r in [4,5]:
        z=root/('M%d'%r)
        j=read(next(z.glob('SUMMARY*json')))
        meta=j['real_d128_%dway_scaling'%r]
        heads={};seals.append(j['live_colab_gpu_seal_bench_maxT'])
        need(seals[-1]==read(z/'colab_gpu_seal_bench_maxT.json'),'seal copy')
        need(j['model_id']=='Qwen/Qwen2.5-7B-Instruct','model')
        for p in sorted(z.glob('perhead*jsonl')):
            rows=[json.loads(l) for l in p.read_bytes().splitlines()]
            T=rows[0]['T'];d=0x517cc1b727220a95
            need(len(rows)==140 and all(x['T']==T for x in rows),'count')
            for x in rows:
                need(key(x)not in heads,'duplicate')
                heads[key(x)]=x
                for w in check(x):d=mix(d,w)
                d=mix(d,x['gpu_tier']|(x['gpu_active_pages']<<8))
            for b in ['b1','batched']:
                doc=read(next(z.glob(f'v72*T{T}_{b}.json')))
                sm=doc['summary'];batch=doc['bench_batch_seqs']
                need(batch==(1 if b=='b1' else 8 if T>=65540 else 16) or r==4,'batch')
                need(sm['total_real_heads']==140 and sm['total_sound_violations']==sm['refused_heads']==0,'v10 results')
                need(sm['cross_gpu_digest_hex']==meta['rollup_digests'][f'T{T}'+('_v10' if r==5 else '')+'_cross_gpu_digest_hex'],'v10 rollup')
                if r==5:
                    need(sm['v11_total_sound_violations']==sm['v11_refused_heads']==0 and sm['v11_max_true_rel_err']<=0.1,'v11 results')
                    need(sm['cross_gpu_digest_v11_hex']==meta['rollup_digests'][f'T{T}_v11_cross_gpu_digest_hex'],'v11 rollup')
                tag='cross_gpu_digest_v11_hex' if r==5 else 'cross_gpu_digest_hex'
                need(sm[tag]==f'{d:016x}',(d,sm[tag]))
                sumdigest.append(dict(mission=r,T=T,b=b,old=sm['cross_gpu_digest_hex'],decoded=sm[tag]))
                need(len(doc['files'])==5,'layers')
                for v in doc['files']:
                    L=int(v['file'].split('_L')[-1][:2])
                    a=[x for x in rows if x['layer']==L]
                    used,after,tr=layer(a,v,'v11_' if r==5 else '')
                    if r!=5:continue
                    c=Counter(x['gpu_tier']for x in a)
                    need(all(c[k]==v['v11_'+s]for k,s in [(0,'s0_instant'),(1,'s1_cert'),(15,'t15_cert'),(2,'t2_cert')]),'tier')
                    st=v['v711_stage_ms']
                    if b=='batched':
                        sizes=[mask(x).bit_count() for x in a]
                        layers.append(dict(T=T,L=L,B=batch,heads=28,cold_per_head=v['P_cold'],tier0=c[0],tier1=c[1],tier15=c[15],tier2=c[2],
                            selected=sum(sizes),longest=max(sizes),unique_selected=used,tranches4=tr,kv_skip_pct=v['v11_cold_kvSkip_pct'],
                            after_rescue_untouched=after,common_denom=v['common_denom_kv_pages'],reported_max=v['v11_max_true_rel_err']))
                    v11=v['hbm_v72_11_dp4a_splitk_p50_ms'];gqa=v['hbm_dense_gqa_p50_ms']
                    times.append(dict(T=T,L=L,B=batch,perhead_ms=v['hbm_dense_perhead_p50_ms'],gqa_ms=gqa,prev_ms=v['hbm_v72_10_gqa_p50_ms'],
                        candidate_ms=v11,gqa_over_v11=gqa/v11,gqa_max_ms=v['hbm_dense_gqa_p99_ms'],candidate_max_ms=v['hbm_v72_11_dp4a_splitk_p99_ms'],
                        **st,prev_t2_ms=v['v710_stage_ms']['t2_ms'],residual_ms=v11-sum(st.values()),
                        projected_ms=v11-st['select_ms']-st['s0_ms']+.6 if T==131076 and batch==8 else None,
                        room_for_frontend_to_double_ms=gqa/2-v11+st['select_ms']+st['s0_ms']))
        need(len(heads)==840,'840')
        stream.append(heads)
    need(stream[0].keys()==stream[1].keys(),'ids')
    for k,a in stream[0].items():
        x=stream[1][k];need(all(x[v]==a[v]for v in ['T','layer','kv_group','fmt']),'same identity')
        pairs.append(dict(file=k[0],head=k[1],T=x['T'],layer=x['layer'],tier4=a['gpu_tier'],tier5=x['gpu_tier'],
             mask4=mask(a).bit_count(),mask5=mask(x).bit_count(),active5=x['gpu_active_pages'],flip_pages=(mask(x)^mask(a)).bit_count(),
             changed_words=sum(u!=v for u,v in zip(x['delivered_f64_hex'],a['delivered_f64_hex'])),
             changed_nominal=sum(u!=v for u,v in zip(x['nominal_f64_hex'],a['nominal_f64_hex']))))
    need(all(len({x['old'] for x in sumdigest if x['T']==t})==1 for t in {x['T']for x in sumdigest}),'4-way V10 digest')
    need(all(seals[0][k]==seals[1][k] for k in ('meta_digest_hex','k8_digest_hex')),'seal parity')
    for t,b in sorted(set((x['T'],x['B'])for x in times)):
        chunk=[x for x in times if (x['T'],x['B'])==(t,b)]
        stats.append(dict(T=t,B=b,**summary(chunk)))
    active=stream[1];p=[z for z in layers if z['T']==131076];h=seals[1]
    exact,total=map(int,h['k8_packed_bitexact_words'].split('/'))
    for rr in (times,layers):rr.sort(key=lambda r:(r['T'],r['B'],r['L']))
    z=root/'M5'
    txt=next(z.glob('ptxas*.log')).read_text()
    stack=re.findall(r'([0-9]+) bytes stack frame, ([0-9]+) bytes spill stores, ([0-9]+) bytes spill loads',txt)
    registers=re.findall(r'Used ([0-9]+) registers',txt)
    need(stack==[('0','0','0')]*25 and len(registers)==25,'compiler log')
    san=list(z.glob("san*.log"));need(len(san)==3,'sanitizers')
    for f in san:
        need(('RACECHECK SUMMARY: 0 hazards displayed (0 errors, 0 warnings)' if 'racecheck' in f.name else 'ERROR SUMMARY: 0 errors') in f.read_text(),f)
    references=list(z.glob('g1*json'))
    need(len(references)==2 and pin(references[0])==pin(references[1]),'G1')
    g1=read(references[0]);need(g1['total_false_accepts']==0 and g1['bf16_attack_calls']==g1['bf16_sound_pass_v11']==g1['bf16_sound_pass_v10']==60,'G1 policy')
    report=dict(kernels=len(stack),zero_spill=True,qualified_G1_including_refusals=60,streams=2,total_vectors=1680,aligned=len(pairs),format_rounds=1680*128,nominal_range_BF16=True,
       changed_words=sum(z['changed_words']for z in pairs),changed_vectors=sum(bool(z['changed_words'])for z in pairs),
       changed_masks=sum(bool(z['flip_pages'])for z in pairs),changed_tiers=sum(z['tier4']!=z['tier5']for z in pairs),
       counts=dict(Counter(x['gpu_tier']for x in active.values())),mismatch_t15=sum(z['mask5']!=z['active5'] for z in pairs),
       max_reported=max(x['reported_max'] for x in layers),mean128=stats[-1],v11_wins_vs_gqa=sum(x['candidate_ms']<x['gqa_ms']for x in times),
       v11_wins_vs_gqa_sample_max=sum(x['candidate_max_ms']<x['gqa_max_ms']for x in times),pairs=len(times),
       untouched128=sum(x['after_rescue_untouched'] for x in p),common128=sum(x['common_denom']for x in p),pre_rescue_skipped128=sum(4*z["cold_per_head"]for z in p)-sum(x['unique_selected']for x in p),
       sealer=h['cpu_omp_seal_ms']/h['gpu_full_seal_p50_ms'],k8_mismatch=total-exact,
       origin='M4 logs v10 on 80GB. M5 logs v11 on 40GB. Same file and head labels are not input-byte hashes.')
    for name,rr in [('paired_heads',pairs),('layers',layers),('timings',times),('scaling',stats),('digests',sumdigest)]:
        save(out/(name+'.csv'),rr)
    return report
if __name__=='__main__':
    out=Path(sys.argv[2]);out.mkdir()
    report=run(Path(sys.argv[1]),out)
    (out/'audit.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps(report,indent=1))
