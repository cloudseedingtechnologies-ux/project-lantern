"""Astra. Offline review. Arguments Cobalt root, notebook, Astra A100 v25 root, absent tick ledger."""
from pathlib import Path
from hashlib import sha256
from decimal import Decimal as D
import ast,json,math,csv,sys,zipfile

def require(v,msg):
    if not v: raise ValueError(msg)
def h(b):return sha256(b).hexdigest()
def pin(p,want):require(h(p.read_bytes())==want,str(p))
def data(p):return json.loads(p.read_bytes())
def manifest(p):
    names=set()
    for line in (p/'SHA256SUMS').read_text().splitlines():
        digest,n=line.split(None,1)
        n=n.removeprefix('*')
        require(n not in names and (p/n).resolve().is_relative_to(p.resolve()),n)
        names.add(n)
        pin(p/n,digest)
    require(names=={str(i.relative_to(p)) for i in p.rglob('*') if i.is_file() and i!=p/'SHA256SUMS'},'file coverage')
    return len(names)

def graph(c):
    root=c/'evidence_engine_v2_3'
    r=data(root/'audit_v72_12_live_receipt.json')
    e=r['v2_3_evaluation']
    g=data(root/'lantern_v72_12_graph_v2_3.json')
    require(h(json.dumps(g,sort_keys=True,separators=(',',':')).encode())==e['model_sha256'],'graph pin')
    for n,w in e['bindings'].items():pin(root/'bound_inputs'/n,w)
    seen=set()
    fields=0
    for n in g['nodes']:
        for b in n.get('bind',[]):
            f=b['file']
            require(b['sha256']==e['bindings'][f],f)
            v=data(root/'bound_inputs'/f)
            for k in b['path']:v=v[k]
            require(type(v)==type(b['value']) and v==b['value'],f)
            seen.add(f)
            fields+=1
    require(seen==set(e['bindings']),'unused binding')
    obs={n['id'] for n in g['nodes'] if n['kind']=='observed'}
    claims={n['id']:n['routes'] for n in g['nodes'] if n['kind']=='claim'}
    def reach(src):
        live=set(src)
        while True:
            new={k for k,v in claims.items() if any(set(r)<=live for r in v)}-live
            if not new:return live&claims.keys()
            live|=new
    base=reach(obs)
    require(base==set(e['evidence_core']['core_certified_claims']),'core')
    drops=r['assumption_withdrawal_sensitivity']['leave_one_out']
    require({d['withdrawn_root'] for d in drops}==obs,'withdrawals')
    for d in drops:
        require(base-reach(obs-{d['withdrawn_root']})==set(d['dropped_core_claims']),'drop')
    whatif=reach(obs|{'v72_12.colab_mission6.live_gpu_receipts'})
    return dict(files=len(seen),fields=fields,withdrawals=len(drops),reached=len(base),claims=len(claims),
                open=sorted(claims.keys()-base),hypothetical_add_live_only_open=sorted(claims.keys()-whatif))

def controls():
    # Conditional on a certified zero proposal. Model the host's reference, not the GPU.
    out=[]
    require(5**512 > 2**(512+600),'(5/2)^512>2^600')
    for gap in [512,800]:
        w=math.exp(-gap)
        y=w/(4099.0+w)
        s=y*y
        n=math.sqrt(s)
        ok=100*s<=n*n
        require(ok and s==0 and (y>0)==(gap==512),'binary64 control')
        out.append(dict(gap=gap,ref_hex=y.hex(),norm2_hex=s.hex(),host_model_pass=ok,real_pass=False,exact_relative_error=1))
    def test(a,b):return 100*(a-b)**2<=a*a
    require(test(0,0) and not test(0,1) and test(160,176) and not test(160,177),'boundary')
    return dict(tails=out,exact_controls=['0 to 0 PASS','0 to 1 FAIL','10 to 11 PASS','10 to 11.0625 FAIL'])

def costs(a):
    p=a/'Lantern_A100_layers.csv'
    pin(p,'198a385e79ab9aec2c8a7619840fe0670448046740e6f2fe5f437133db02d65d')
    rr=[r for r in csv.DictReader(p.read_text().splitlines()) if (r['T'],r['B'])==('131076','8')]
    require(sorted(int(r['L']) for r in rr)==[0,7,14,21,27],'strata')
    def avg(k):return sum(D(r[k]) for r in rr)/5
    remains=avg('candidate_ms')-avg('s0_ms')-avg('select_ms')
    return dict(mission=5,stat='mean of 5 layer medians, ms',dense=str(avg('gqa_ms')),v11=str(avg('candidate_ms')),
                subtract_frontend_illustrative=str(remains),replace_with_600us_illustrative=str(remains+D('.6')),
                t15_t2_mean=str(avg('t15_ms')+avg('t2_ms')),rkv_bytes_planned_m6_7b=5*sum(32+256*28+512*4*t for t in [4100,8196,16388,32772,65540,131076]))

def ticks(a,c,out):
    p=set(data(a/'ticks/prior.json')['positive_24'])
    u=p|{r[0] for r in data(a/'ticks/panel.json')['certificates']}
    e=data(c/'tick131_attack/tick131_receipt.json')['extension_results']['milestone_full_mixed_multiplicity_extension']
    v=p|{127}|set(e['sheared_new_positive_ticks'])|{r['tick'] for r in e['unsheared_new_records']}
    union=sorted(u|v)
    sig=h(b''.join(t.to_bytes(19,'big') for t in union))
    require(sig=='0e5929eaf2a9b92c94a936a406b6f0530b96a1128cdc1eaacf26da05c3cb7212','union')
    with out.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['positive_tick_decimal','in_Astra','in_Cobalt','in_inherited_1520'])
        for t in union:w.writerow([t,int(t in u),int(t in v),int(t in p)])
    return dict(signed=2*len(union)+1,first_missing=next(t for t in range(1,200) if t not in u|v),positive_sha256=sig)
def main(c,nb,a,out):
    pin(c/'gpu_v72_12/lantern_v72_12_d128_gpu.cu','1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6')
    pin(nb,'2da2a679db58e273eb61b001d8bce217d24c37dcfe0c2d60dd0fafc64f190e01')
    cells=[ast.parse(''.join(z['source'])) for z in data(nb)['cells'] if z['cell_type']=='code']
    cp=c/'astralis_checkpoint_000026/000026'
    pin(cp/'SHA256SUMS','bdbff6efa3fa47f76ddcff57726f05ec068d07ab8044b71c0bb8c430dfd22df8')
    with zipfile.ZipFile(a/'sources/sync.zip') as z:parent=h(z.read('astralis_checkpoint_000025/000025/SHA256SUMS'))
    require(parent in (cp/'CHECKPOINT.md').read_text(),'parent')
    l=data(c/'lean_v72_12/formal_checks_graph_v72_12.json')
    f=l['flagships']
    lean=dict(exported=len(f),without_choice=sum(not i['uses_classical_choice'] for i in f),sorryAx=sum(i['uses_sorryAx'] for i in f),gates=sum(l['gates'].values()))
    result=dict(cobalt_files=manifest(c),parent_manifest_entries=len((a/"SHA256SUMS").read_text().splitlines()),checkpoint_files=manifest(cp),parent_manifest=parent,
                notebook_parsed=len(cells),graph=graph(c),lean_export_only=lean,reporting_model=controls(),timing=costs(a),ticks=ticks(a,c,out))
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
