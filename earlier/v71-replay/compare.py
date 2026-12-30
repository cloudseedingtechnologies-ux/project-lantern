"""Compare live ledger rows to the supplied 405 receipt. Uses only Python's standard library."""
from pathlib import Path
import csv, json,sys,math
root=Path(__file__).resolve().parent
folder=Path(sys.argv[1]) if len(sys.argv)>1 else root/'ledger'
receipt=json.loads(next((root/'carbon').glob('405*.json')).read_bytes())
def read(tag):
    return json.loads((folder/(tag+'.json')).read_bytes())
def check(ok,label):
    if not ok: raise ValueError(label)
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['split','condition','cases','bytes','paired_v_blocks','cold_kv_blocks','full_blocks','max_error_%','violations','mismatches'])
for split in ('archive','unseen'):
    table=receipt[next(k for k in receipt if k.startswith(split+'_'))]
    for i,r in enumerate(table):
        data=read(split+str(i))
        a=data['summary']
        rows=data['rows']
        check(a['n']==len(rows) and len(set((e['label'],e['tau']) for e in rows))==a['n'], 'coverage')
        for k in 'wire paired full cold dense densecold denseV passes rescue calls'.split():
            check(a[k]==sum(e[k] for e in rows), k)
        check(a['violations']==sum(max(e['errors'])>e['tau'] for e in rows),'error count')
        check(a['maxerr']==max(max(e['errors']) for e in rows),'max error')
        expected=dict(n=r['cases'],wire=r['total_wire_bytes'],paired=r['paired_v_4k_blocks'],
                      passes=r['extra_passes'],rescue=r['unplanned_rescues'],calls=r['page_major_read_calls'],
                      violations=r['tolerance_violations'])
        m=r['matched_three_way_accounting']
        expected['full'],expected['dense']=m['regime1_full_cold_4k_blocks_prog_vs_dense']
        expected['cold'],expected['densecold']=m['regime2_cold_only_4k_blocks_prog_vs_dense_vs_full23'][:2]
        expected['denseV']=m['regime3_resident_k_cold_v_4k_blocks_prog_vs_matched_dense_v'][1]
        mismatch=[k for k,v in expected.items() if v!=a[k]]
        if abs(a['maxerr']*100-r['max_observed_rel_err_pct'])>0.000050001:mismatch.append('maxerr')
        out.writerow([split,r['arm'],a['n'],a['wire'],a['paired'],a['cold'],a['full'],round(a['maxerr']*100,7),a['violations'],' '.join(mismatch) or 'none'])
for lab in ['sc12','sc-30']:
    dat=read(lab)
    ref=read('archive7')
    check(len(dat['rows'])==len(ref['rows'])==54,lab)
    check(all(all(a[k]==b[k] for k in ('levels','label','tau')) for a,b in zip(dat['rows'],ref['rows'])),lab+' plans')
    check(dat['summary']==ref['summary'], lab+' stats')
p=receipt['experimental_previous_query_demand_prediction_6pairs_18cases']
for lab,key in [('next','without_hint'),('hint','with_hint')]:
    a=read(lab)['summary']
    check((a['n'],a['violations'])==(18,0),'hint coverage')
    b=p[key]
    for k,q in [('wire','wire_bytes'),('paired','paired_v_4k_blocks'),('passes','extra_passes'),('calls','page_major_pread_calls')]:
        check(a[k]==b[q],lab+' '+q)
