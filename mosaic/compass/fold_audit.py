"""Retrospective Fold/Harbor splice. Fold fresh, Harbor part from the archived ledger."""
import csv,hashlib,json,lzma,runpy,sys
from pathlib import Path
from collections import Counter
f=runpy.run_path(str(Path(__file__).with_name('fold.py')))
check=f['check']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(p.read_text().splitlines()))
def write_table(p,r):
    with p.open('x',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(r[0]))
        w.writeheader();w.writerows(r)
def main(src,out):
    out.mkdir(mode=0o700)
    f['audit_bank']()
    init=f['bank']()[1]
    wires,stream_info,prices,index=[src/p for p in ('records/fbreakwater/wires.xz','records/fbreakwater/streams.jsonl','tables/board/streams.csv','controls/panel15.csv')]
    wire=lzma.decompress(wires.read_bytes())
    sis=list(map(json.loads,stream_info.read_text().splitlines()))
    check(len(sis)==24 and len(wire)==24*20480)
    # Construct every source packet before the scorer reads the request index.
    packets={}
    for j,s in enumerate(sis):
        raw=wire[20480*j:20480*(j+1)]
        p,fees=f['prepare'](raw)
        check(s['raw']==fees['wire_sha256'] and s['id'] not in packets)
        packets[s['id']]=p,fees
    old={r['id']:r for r in rows(prices) if r['panel']=='breakwater' and r['method']=='Harbor'}
    check(len(old)==24)
    streams=[];queries=[];counts=Counter();ops=Counter();setup_ops=Counter();peak=Counter();cases=[]
    panel=rows(index)
    check(len(panel)==384)
    for uid,(p,t) in packets.items():
        o=old[uid]
        check(t['wire_sha256']==o['raw'])
        setup_ops.update(t['setup_ops'])
        rs=[r for r in panel if r['id']==uid]
        check(len(rs)==16 and len({(r['a'],r['b']) for r in rs})==16)
        v=0;b=0
        for j,r in enumerate(rs,1):
            check(r['wire']==o['raw'] and int(r['index'])==j)
            w=r['harbor_w']; y=r['harbor_y']; cert=int(r['harbor_cert'])
            rec=dict(id=uid,wire=r['wire'],index=j,a=r['a'],b=r['b'],truth=r['truth'],nearest=r['nearest'],
                     old_y=y,old_words=w,old_signed=cert,old_cost=int(r['harbor_v']))
            if p:
                q=(p,int(r['a']),int(r['b']))
                h=f['ask'](*q)
                check(h['done'] and h==f['ask'](*q,cap=h['cost']))
                for cap in [0,h['cost']-1]:
                    z=f['ask'](*q,cap=cap)
                    check(not z['done'] and z['y']=='HOLD' and z['words']=='' and z['cost']<=cap)
                w=h['words'];y=h['y'];cert=int(y=='YES' and not h['risk'])
                check(h['risk']==0 and (y!='YES' or w==r['nearest']))
                ops.update(h['ops'])
                for k in ('cost','width','mult','visits','reads'):
                    peak[k]=max(peak[k],h[k])
                counts['fold_calls']+=1;counts['fold_accurate']+=cert
                counts['fold_strict']+=int(y=='IMPOSSIBLE')
                v+=h['cost'];b+=h['reads']+len(p)
                if rec['old_y']=='YES' and w!=rec['old_words']:cases.append((uid,j))
            counts['gained_yes']+=int(rec['old_y']=='HOLD' and y=='YES')
            counts['gained_strict']+=int(rec['old_y']=='HOLD' and y=='IMPOSSIBLE')
            counts['lost_decision']+=int(rec['old_y']!='HOLD' and y!=rec['old_y'])
            counts['gained_signed']+=int(not rec['old_signed'] and cert)
            counts['lost_signed']+=int(rec['old_signed'] and (not cert or rec['old_words']!=w))
            counts['signed']+=cert
            counts[y]+=1
            counts['nearest']+=int(y=='YES' and w==r['nearest'])
            check((y=='YES' and r['truth']=='POSSIBLE' and w) or (y=='IMPOSSIBLE' and r['truth']=='IMPOSSIBLE' and not w))
            rec.update(method='Fold' if p else 'Harbor',y=y,words=w,signed=cert,cost=h['cost'] if p else rec['old_cost'])
            queries.append(rec)
        if not p:v,b=int(o['credits']),int(o['read'])
        setup=t['setup']+(0 if p else int(o['setup']))
        start=init['credits'] if p else int(o['init'])
        sr=20480+(0 if p else int(o['setup_bytes']))
        row=dict(id=uid,family=o['family'],wire=t['wire_sha256'],method='Fold' if p else 'Harbor',
            packet=t['packet_sha256'] if p else o['packet'],fold_bytes=t['bytes'],fold_prepare=t['setup'],
            setup=setup,init=start,query=v,total=setup+start+v,reads=sr+b,setup_reads=sr,query_reads=b,
            old_total=int(o['total']),old_reads=int(o['reads']))
        streams.append(row)
    check(len(queries)==384 and not counts['lost_decision'] and not counts['lost_signed'])
    write_table(out/'calls.csv',queries);write_table(out/'streams.csv',streams)
    def sums(seq):
        return {k:sum(s[k] for s in seq) for k in streams[0] if type(streams[0][k])==int}
    agg=sums(streams)
    check(agg['old_total']==10369137 and agg['old_reads']==13663804)
    check(sum(v*f['PRICE'][k] for k,v in ops.items())==sums([s for s in streams if s['method']=='Fold'])['query'])
    check(sum(v*f['PRICE'][k] for k,v in setup_ops.items())==agg['fold_prepare'])
    outdata=dict(counts=counts,changed_prior_answers=cases,peak_fold_query=peak,bank=init,
              cohort_totals=agg,fold_cohort_totals=sums([s for s in streams if s['method']=='Fold']),
              paid_zero_short_per_control=counts['fold_calls'],fold_query_ops=ops,all_screen_and_fold_setup_ops=setup_ops,
              streams_more_expensive=sum(s['total']>s['old_total'] for s in streams),
              inputs={str(x.relative_to(src)):sha(x) for x in (wires,stream_info,prices,index)},
              fold_py=sha(Path(__file__).with_name('fold.py')))
    (out/'summary.json').write_text(json.dumps(outdata,sort_keys=True,indent=2)+'\n')
    print(counts,agg,peak)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
