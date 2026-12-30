"""Offline, integer-only arithmetic on the V72.8 receipts. No producer import or execution."""
from hashlib import sha256
from pathlib import Path
from fractions import Fraction
from zipfile import ZipFile
import json, sys, re

PIN="854904c1d1c37e5a907106d842feed55a7f84d2fae2e24eb3fe4cf12ea7abfa2"
NOTE="806e5e3f0085462997bc90f36a81a05308c7e3041e874fc612ed91f0b47d1f26"
def need(ok,msg):
    if not ok: raise ValueError(msg)

def unpack(path):
    need(sha256(path.read_bytes()).hexdigest()==PIN,"archive pin")
    with ZipFile(path) as z:
        data={s:z.read(s) for s in z.namelist()}
        need(len(data)==len(z.namelist())==47,"member count")
    report=next(k for k in data if k.startswith("00_START"))
    need(sha256(data[report]).hexdigest()==NOTE,"report")
    layers={}
    for prefix in ["","astralis_000019/"]:
        lines=data[prefix+"SHA256SUMS"].decode().splitlines()
        names=set()
        for l in lines:
            h,n=l.split("  ",1)
            need(sha256(data[prefix+n]).hexdigest()==h,"member "+n)
            names.add(n)
        need(len(names)==len(lines),"duplicate manifest row")
        layers[prefix+"SHA256SUMS"]=len(names)
        if not prefix:
            need(set(data)-names=={"SHA256SUMS","astralis_000019/SHA256SUMS"},"coverage")
    return data,layers

# Receipts print percentages to six decimals. Intersect the closed rounding cells
# conservatively, without testing whether an exact tie would round up or down.
def micro(p):
    k=p*10**6
    need(int(k)==k,"printed precision")
    return int(k)
def fits(p,n,d):
    return 2*abs(micro(p)*d-10**8*n)<=d
def count(p,d):
    n=(micro(p)*d+50000000)//100000000
    return n if fits(p,n,d) else None

def infer32(a,m,N,sinks):
    # Restrict all five cascade and five tree rows to the same 32K cohort.
    # The omitted denominator is at most N. Every percentage then pins one count.
    op=[x['v_pages_opened_32k_pct'] for x in m]
    op+=[x[k] for x in a for k in ('pages_opened_32k_pct','nodes_visited_over_P_32k_pct')]
    candidates=[p for p in range(1,N+1) if all(count(t,p) is not None for t in op)]
    solved=[]
    for p in candidates:
        v=[count(x,p) for x in op[:5]]
        # sink contribution per raw sink row is dim * 4 bytes. Bound by the full sum.
        for s in range(0,sinks+1,256):
            d=p*32768+s
            if not all(fits(x['total_byte_reduction_32k_pct'],d-s-p*x['k_index_bytes_per_page']-32768*j,d)
                       for x,j in zip(m[:3],v[:3],strict=True)): continue
            if not all(fits(x['total_byte_reduction_32k_pct'],d-s-32768*count(x['pages_opened_32k_pct'],p)
                            -x['bytes_per_node']*count(x['nodes_visited_over_P_32k_pct'],p),d)
                       for x in a): continue
            promo=[k for k in range(m[3]['k_promo_pages']+1)
                   if fits(m[3]['total_byte_reduction_32k_pct'],d-s-p*2436-32768*v[3]-4096*k,d)]
            if not promo:continue
            # 32K promotes X pages to K8 and reads Y raw K pages. Counters identify
            # only X + 4Y. Exhaust its integer possibilities; enforce nested tier
            # sets separately on both sides of the 32K/non-32K split.
            x=m[4];cnt=x['k_promo_pages'];ex=x['k_exact_pages']
            u=[n for n in range(cnt+4*ex+1)
               if fits(x['total_byte_reduction_32k_pct'],d-s-p*4484-v[4]*16384-4096*n,d)]
            if not u:continue
            need(len(u)==1,'nonunique tier charge')
            pairs=[(u[0]-4*y,y) for y in range(ex+1)
                   if y<=v[4]<=u[0]-4*y<=p and ex-y<=x['v_pages_opened']-v[4]<=cnt-u[0]+4*y<=N-p]
            if not pairs:continue
            used=s+p*4484+v[4]*16384+u[0]*4096
            solved.append(dict(pages=p,sink_bytes=s,dense=d,progressive_bytes=used,
                progressive_V=v[4],K2_cascade_promotions=promo,progressive_K8_plus_four_raw_K=u[0],
                nested_counter_solutions=len(pairs),endpoints_K8_rawK=[pairs[0],pairs[-1]],
                fixed_K8_full_KV_bytes=s+8580*p+32768*v[2],
                fixed_K8_V_only_sensitivity_bytes=s+8580*p+16384*v[2]))
    need(len(solved)==1,"conditional 32K inversion")
    return dict(common_page_candidates=candidates,conditional_solution=solved[0])

def audit(path):
    b,h=unpack(path)
    def read(n):return json.loads(b[n],parse_float=Fraction)
    tr=read('benchmarks/v72_8_real_llm_626heads_tree_benchmark.json')
    geo=read('benchmarks/v72_8_real_llm_key_geometry_and_cascade.json')
    sy=read('benchmarks/v72_8_synthetic_1m_tree_benchmark.json')
    a=tr['architectures'];m=geo['modes'];N=geo['head_page_pairs']
    need(len(a)==len(m)==5 and N==64992 and tr['heads_32k']==98,'cohort')
    dense=a[0]['total_dense_bytes'];sinks=dense-32768*N
    for x in a+m:
        need(x['heads_certified']==x['heads_total']==tr['total_real_heads']==626 and
             x['sound_violations']==0 and x['pages_available']==N,'reported head totals')
    for x in a:
        n=x['total_summary_bytes'];v=x['total_raw_bytes']
        need(n==x['nodes_visited']*x['bytes_per_node'] and v==x['pages_opened']*32768 and
             dense==x['total_dense_bytes'] and v+n+sinks==x['total_bytes'] and
             fits(x['total_byte_reduction_pct'],dense-x['total_bytes'],dense),'tree totals')
    results={}
    for x in m:
        v=x['v_pages_opened'];k=x['k_exact_pages'];b8=x['k_promo_pages']
        need(fits(x['v_pages_opened_pct'],v,N),'V coverage')
        used=sinks+N*x['k_index_bytes_per_page']+4096*b8+16384*(k+v)
        need(fits(x['total_byte_reduction_pct'],dense-used,dense),'cascade totals')
        results[x['name']]=used
    syn=[r for v in sy['regimes'] for r in v['results']]
    need(len(syn)==sy['total_regime_queries']==49 and
        all(r['certified'] and r['sound_ok'] for r in syn) and
        sy['near_cancellation_50q_stress']['queries']*3==sy['stress_queries_checked']==150 and
        sy['total_sound_violations']==0,'synthetic aggregate')
    graph=read('lantern_checks_v72_8/formal_checks_graph.json')
    flags=graph['flagships']
    new={x['name'].split('.')[-1] for x in flags if x['module']=='LanternCore.V728AdaptiveMmrTree'}
    src=b['lantern_checks_v72_8/LanternCore/V728AdaptiveMmrTree.lean'].decode()
    need(len(flags)==graph['flagship_count']==51 and len(new)==10 and
         set(re.findall(r'^theorem (\w+)',src,re.M))==new and
         all(not x['uses_classical_choice'] for x in flags if x['module']=='LanternCore.V728AdaptiveMmrTree'),'Lean source join')
    return dict(scope='pinned aggregate arithmetic and static source comparison only',archive_sha256=PIN,
         manifests=h,raw_rkv_files=sum(n.endswith('.rkv') for n in b),flagships=len(flags),
         new_declarations=sorted(new),reported_choice_flags=sum(x['uses_classical_choice'] for x in flags),
         reported_checks=len(syn)+150+sum(x['heads_total']for x in a+m),reported_heads=626,
         dense_bytes=dense,sink_bytes=sinks,mode_bytes=results,
         fixed_K8_V_only_sensitivity_bytes=sinks+8580*N+16384*m[2]['v_pages_opened'],
         synthetic_bytes_per_node=sorted(set(x['bytes_per_node']for x in syn)),
         subgroup=infer32(a,m,N,sinks))
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
