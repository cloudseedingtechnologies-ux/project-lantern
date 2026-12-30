"""Read only the pinned frozen V71 ZIP. No device calls or scientific libraries."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PIN = 'b39cd25df54d70cda138747613eca3f9f8c6d9aa2fd1204a28ef14dc4e460c1e'
NAME = 'Lantern_V71_Frozen_2026-12-26.zip'
HOT, COLD = 'HOT_K_COLD_V', 'COLD_NVME_KV'
REAL = 'LC_Realistic'

def require(test, description):
    if not test:
        raise ValueError(description)

def key(r):
    return (r['P'],r['regime'],r['n_threads'],r['mode'])

def latent_times(row, arm):
    """Possible integer median times, including half-way boundaries."""
    b = row['B']
    get = lambda name: row[arm+'_'+name]
    n = round(get('batch_ms') * 1e6)
    times = []
    for ns in range(n-501,n+502):
        ms = ns/1e6
        if (round(ms,3)==get('batch_ms')
           and round(b*1000/ms,1)==get('qps')
           and round(ms*1000/b,2)==get('us_per_q')
           and round(get('total_4k_blks')*4096/(ms*1e6),2)==get('nvme_gbps')):
            times.append(ns)
    require(times, (key(row),arm,'no compatible median'))
    return times

def write(dest, rows):
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=tuple(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def compute(src, dest):
    frozen = src/'originals'/NAME
    require(sha256(frozen.read_bytes()).hexdigest()==PIN,'wrong V71')
    with ZipFile(frozen) as z:
        raw = z.read('v71_suite/results/v71_benchmark_receipt.json')
    rec=json.loads(raw)
    print("receipt SHA-256",sha256(raw).hexdigest())
    track=rec["track3_concurrent_pipelined_odirect"]
    lookup={key(x):x for x in track}
    allowed={(p,r,k,m) for p in (64,128,256) for r in (REAL,'LC_Flat','LC_AdvSpiky')
        for k in (1,4,8) for m in (HOT,COLD)
        if (k<8 or r==REAL) and (m==HOT or (r==REAL and k<8))}
    require(len(track)==27 and set(lookup)==allowed,'condition grid')
    st0={(r['P'],r['regime']):r['methods']['v71_cold_lazy_uring_fixed']['stage0_4k_blks']
         for r in rec['track2_long_context_q1_odirect']}
    out=[]
    for k in sorted(lookup):
        p,reg,nt,mode=k
        r=lookup[k]
        b = 32 if nt==1 else 64
        t=128*p+36
        require((r['B'],r['T'],r['H'],r['W_pipe'],r['tau'])==(b,t,3,8,.10),k)
        db=b*((128*t*(1+(mode==COLD))+4095)//4096)
        lb=r['lantern_total_4k_blks']
        require(db==r['dense_total_4k_blks'] and
                round(100*(1-lb/db),2)==r['blk_reduction_pct'],k)
        stage=st0[p,reg]
        slot=6144//nt//8
        require(slot<stage*4 and slot<db//b*4 and r['lantern_fixed_ops']==0,k)
        v=lb-(stage*b if mode==COLD else 0)
        require(0<=v<=lb,k)
        if mode==COLD:
            hot=lookup[p,reg,nt,HOT]
            require(v==hot['lantern_total_4k_blks'],k)
            require(r['lantern_plain_ops']==hot['lantern_plain_ops']+b,k)
        d=latent_times(r,'dense')
        l=latent_times(r,'lantern')
        # Every row must have at least one pair compatible with published speedup.
        # These are possible medians, not raw samples.
        require(any(round((i/1e6)/(j/1e6),3)==r['speedup_vs_dense']
                    for i in d for j in l),k)
        require((max(d)<min(l)) or (max(l)<min(d)),'ambiguous ordering')
        require(r['max_rel_err']<=r['tau'],'reported warmup error')
        delta=100*(r['lantern_qps']/r['dense_qps']-1)
        out.append(dict(P=p,T=t,regime=reg,mode=mode,B=b,workers=nt,
           dense_batch_ms=r['dense_batch_ms'],lantern_batch_ms=r['lantern_batch_ms'],
           dense_qps=r['dense_qps'],lantern_qps=r['lantern_qps'],
           delta_qps_pct=f'{delta:.5f}',min_gap_ns=min(l)-max(d),max_gap_ns=max(l)-min(d),
           possible_dense_medians=len(d),possible_lantern_medians=len(l),
           dense_blks=db,lantern_blks=lb,total_reduction_pct=f'{100*(1-lb/db):.6f}',
           inferred_v_blks=v,per_query_stage0_read_blks=stage if mode==COLD else 0,
           ordinary_ops=r['lantern_plain_ops'],fixed_ops=r['lantern_fixed_ops'],
           enters=r['lantern_enter_syscalls'],slot_max_KiB=slot,
           lantern_slot_min_KiB=stage*4,dense_slot_KiB=db//b*4,
           warmup_max_rel_err=r['max_rel_err']))
    a=[r for r in out if r['workers']==8]
    print("PASS",len(out),"conditions,",sum(r["max_gap_ns"]<0 for r in out),"Lantern wins,",
          sum(r["mode"]==COLD for r in out),"paired cold identities")
    for r in a:print(r['T'],r['delta_qps_pct'],r['min_gap_ns'],r['max_gap_ns'],r['total_reduction_pct'])
    print('32K hot, dense cold-row-only sensitivity percentage',
          100*(1-a[2]['lantern_blks']/(4*256*64)))
    print('32K/16K operations, V blocks',a[2]['ordinary_ops']/a[1]['ordinary_ops'],
          a[2]['lantern_blks']/a[1]['lantern_blks'])
    print('32K Lantern median reduction needed for parity, %',
          100*(1-a[2]['dense_batch_ms']/a[2]['lantern_batch_ms']))
    print('16K to 32K change in gap, ns, conservative rounding bounds',
          a[2]['min_gap_ns']-a[1]['max_gap_ns'],a[2]['max_gap_ns']-a[1]['min_gap_ns'])
    write(dest,out)
    # Cross-check independent reconstruction against the supplied summary last.
    with (src/'evidence'/'aggregate'/'track3.csv').open() as f:
        summary=list(csv.DictReader(f))
    require(len(summary)==27,'summary rows')
    refs={(int(r['P']),r['regime'],int(r['n_threads']),r['mode']):r for r in summary}
    for r in out:
        cell=(r['P'],r['regime'],r['workers'],r['mode'])
        s=refs[cell]
        require(all(s[k]==str(v) for k,v in lookup[cell].items()),cell)
        require(int(s['derived_v_blocks'])==r['inferred_v_blks'],cell)
    print('PASS all original receipt columns and 27 derived V block totals in Desktop CSV')

if __name__=='__main__':
    compute(Path(sys.argv[1]),Path(sys.argv[2]))
