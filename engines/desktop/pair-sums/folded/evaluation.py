"""Write complete candidate outputs before opening the supplied comparison file."""
import os,sys,time,json,gc
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fold33 import *
SEEDS_PIN='a013f5a1b2556210d117490a3a0bde39644c234ae994d9f62e9a7da0358f570c'
MODES=('direct','ordinary','folded','screened')
cpu=time.process_time_ns
wall=time.perf_counter_ns


def prepare(source):
    # Each path uses pinned coefficients and the same two scalar tables.
    start=cpu()
    poly=d.coeffs(source)
    d.expgrid.cache_clear();d.tangent.cache_clear()
    for i in range(-768,769):d.expgrid(i)
    for i in range(-64,65):d.tangent(i)
    t1=cpu()
    tab=Tables(poly)
    return poly,tab,dict(common=t1-start,radix_extra=cpu()-t1)


def measured(mode,rs,qs,poly,tab):
    w0=wall();t0=cpu()
    if mode=='direct':
        st=d.Raw(rs,poly)
        t1=t0
        frame=None
    else:
        frame=encode(rs,mode!='ordinary',mode=='screened')
        t1=cpu()
        st=Query(*frame,tab)
    t2=cpu()
    out=list(st.run(qs));t3=cpu()
    data=d.jlines(out)
    sha=hashlib.sha256(data).hexdigest()
    t4=cpu();w4=wall()
    return out,data,st,frame,dict(encode=t1-t0,open=t2-t1,preparation=t2-t0,queries=t3-t2,
                                  json_and_hash=t4-t3,total=t4-t0,wall=w4-w0,sha256=sha,
                                  refused=sum(x['hex'] is None for x in out))


def corpus(seeds):
    need(hashlib.sha256(seeds.read_bytes()).hexdigest()==SEEDS_PIN,'seed pin')
    return d.corpus('all',seeds)


def run(dst,source,expected,seeds):
    dst.mkdir(mode=0o700)
    poly,tab,common=prepare(source)
    times=[];streams=[];rows={m:[] for m in MODES}
    paths={m:dst/(m+'.jsonl') for m in MODES}
    write={m:p.open('xb') for m,p in paths.items()}
    try:
        for i,(key,rs,qs) in enumerate(corpus(seeds)):
            meta=dict(key=key,physical=len(rs),mass=sum(r[3] for r in rs),calls=len(qs))
            sizes={};stats={}
            for mode in MODES[i%len(MODES):]+MODES[:i%len(MODES)]:
                gc.collect()
                result,data,st,frame,s=measured(mode,rs,qs,poly,tab)
                need(len(result)==len(qs)==72,'record count')
                write[mode].write(data)
                rows[mode].extend(result)
                stats[mode]=s
                sizes[mode]=graph_size(st,{id(poly),id(tab)})
                if frame is not None:
                    need(decode(*frame,restore=True)==rs,'physical reconstruction')
                    if mode=='folded':
                        rev=encode(list(reversed(rs)))
                        need(decode(*rev,restore=True)==list(reversed(rs)),'reversed reconstruction')
                        # Check every answer after reversing both physical row order and question order.
                        check=list(Query(*rev,tab).run(list(reversed(qs))))
                        need(check[::-1]==result,'reversal')
                        meta.update(pairs=st.p,nonzero_deltas=len(st.fix),signed_lane_bits=st.lane,
                            keys_bytes=len(rs)*(7 if st.p else 6),representative_bytes=41*(len(rs)-st.p),
                            delta_bytes=st.p,packet_bytes=len(frame[0]),packet_sha256=frame[1].hex(),
                            reversed_sha256=rev[1].hex(),packed_lane_bytes=(len(rs)-st.p)*8*st.lane)
                    elif mode=='screened':
                        meta.update(screened_sha256=frame[1].hex(),search_required=possible(rs))
                    else:
                        meta.update(ordinary_bytes=len(frame[0]),ordinary_sha256=frame[1].hex())
                del st
            need(meta.pop('screened_sha256')==meta['packet_sha256'],'screened packet changed')
            times.append(dict(key=key,ns=stats,python_retained_bytes=sizes))
            meta['output_sha256']=stats['folded']['sha256']
            streams.append(meta)
    finally:
        for f in write.values():
            f.flush();os.fsync(f.fileno());f.close()
    # Candidate records now closed. Do not expose label data to the receiver.
    hashes={k:d.sha(path.read_bytes()) for k,path in paths.items()}
    d.dump(dst/'commit.json',hashes)
    d.dump(dst/'timing_all.json',dict(python=sys.version.split()[0],common_ns=common,streams=times))
    reference=expected.read_bytes()
    frozen=d.sha(reference)
    need(len(streams)==56 and len(reference.splitlines())==4032,'corpus coverage')
    for m,path in paths.items():
        need(hashes[m]==frozen and path.read_bytes()==reference,'complete bytes '+m)
    result=rows['folded'];orig=Counter(r['original'] for r in result)
    need(len({tuple(r['key']) for r in result})==len(result)==4032,'distinct order-specific keys')
    need(all(r['old_hex'] is not None and len(r['old_hex'])==256 and
             (r['hex'] is None or len(r['hex'])==256) for r in result),'BF16 width')
    need(all(r['original']!='PASS' or r['old_hex']==r['hex'] for r in result),'lost old')
    need(all(r['original']!='MISS' or r['old_hex']!=r['hex'] for r in result),'miss retained')
    paired=[x for x in streams if x['pairs']]
    total={k:sum(x[k] for x in streams) for k in ('physical','mass','pairs','nonzero_deltas','calls',
        'representative_bytes','delta_bytes','keys_bytes','packet_bytes','ordinary_bytes','packed_lane_bytes')}
    total['digest_bytes']=32*len(streams)
    total['header_bytes']=8*len(streams)
    total['folded_plus_digest']=total['packet_bytes']+total['digest_bytes']
    total['ordinary_plus_digest']=total['ordinary_bytes']+total['digest_bytes']
    need(total['packet_bytes']==sum(total[x] for x in ('header_bytes','keys_bytes','representative_bytes','delta_bytes')),'pricing')
    out=dict(ordered_streams=len(streams),paired_streams=len(paired),searches_avoided=sum(not x['search_required'] for x in streams),totals=total,
         original=dict(orig),refused=sum(r['hex'] is None for r in result),
         old_replaced=sum(r['old_hex']!=r['hex'] and r['hex'] is not None for r in result),
         raw_keep_bytes=len(reference),raw_keep_sha256=frozen,committed_hashes=hashes,all_bytes_match=True,
         order_reversal_checks=len(result),seed_sha256=SEEDS_PIN,streams=streams)
    d.dump(dst/'qualification.json',out)
    print(json.dumps({k:v for k,v in out.items() if k!='streams'},indent=2))


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('fresh_directory',type=Path)
    ap.add_argument('--source',type=Path,default=ROOT/'sources')
    ap.add_argument('--reference',type=Path,default=ROOT/'direct'/'raw_keep.jsonl')
    ap.add_argument('--seeds',type=Path,default=ROOT/'receipts'/'extension.json')
    opt=ap.parse_args()
    os.umask(0o077)
    run(opt.fresh_directory,opt.source,opt.reference,opt.seeds)
