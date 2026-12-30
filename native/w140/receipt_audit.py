"""Recalculate decisions and illustrative costs from published rounded summaries."""
import json,hashlib,glob,collections,math,csv
from pathlib import Path
def audit(dest):
    path=next(Path('vendor').glob('395_*.json'))
    if hashlib.sha256(path.read_bytes()).hexdigest()!='18a1c8c47bdbc04a42ca9b488d3614dfaf5ab7b6df4c2d276cf84de2f3202201':raise ValueError('receipt hash')
    c=json.loads(path.read_bytes())['real_llm_multi_domain_storage_and_progressive_campaign']
    q=c['fresh_quadrant_summaries']
    rows=[]
    for name,v in q.items():
        for t,w in v['storage_transport_gates'].items():
            chosen=w['bitwise_mismatches']==0 and w['prompt_cluster_95pct_lcb']>1.03 and w['fused_over_raw_p95_ratio']<=1.05
            if chosen!=w['gate_1p03_promoted_to_packed']: raise ValueError((name,t))
            raw,pk,seal=w['raw_median_p50_us'],w['fused_median_p50_us'],v['lifecycle_medians_us']['seal_group_us']
            rows.append(dict(quadrant=name,tier=t,promoted=int(chosen),raw_us=raw,packed_us=pk,seal_us=seal,strict_break_even_R=1+int(seal/(raw-pk)) if raw>pk else None))
    with (dest/'storage.csv').open('w') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    raw=sum(i['raw_us'] for i in rows)
    packed=sum(i['packed_us'] for i in rows)
    routed=sum(i['packed_us'] if i['promoted'] else i['raw_us'] for i in rows)
    setup=sum(i['seal_us']*i['promoted'] for i in rows)
    if len(rows)!=32 or sum(i['promoted'] for i in rows)!=27: raise ValueError('cell count')
    rep=c['always_packed_vs_gate1p03_router_comparison']['storage_32_cells']
    for k,x in [('tuned_raw',raw),('always_packed',packed),('gate1p03_routed',routed)]:
        if abs(rep['pooled_sum_medians_'+k+'_us']-x)>.03: raise ValueError(k)
    return dict(promotions={t:sum(i['promoted'] for i in rows if i['tier']==t) for t in sorted({i['tier'] for i in rows})},
        raw_us=round(raw,4),always_packed_us=round(packed,4),routed_us=round(routed,4),seal_us=round(setup,4),
        published_summary_ratio=round(raw/routed,5),first_integer_R_above_parity=1+int(setup/(raw-routed)),
        first_integer_R_above_103=1+int(setup/(raw/1.03-routed)),
        modeled_ratio={R:round(raw/(routed+setup/R),5) for R in [1,4,8,16,32,64]})
if __name__=='__main__':print(audit(Path('.')))
