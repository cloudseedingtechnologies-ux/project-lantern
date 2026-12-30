"""Receipt binding, without notebook execution. Reconstruct the reported compile input as text only."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unpack import need,pin,S
def h(b):return sha256(b).hexdigest()
def inspect(root,nb):
    # Only parse literal strings in the pinned template. Never run notebook code.
    cell=''.join(nb['cells'][2]['source']);seq=cell.splitlines()
    fields={n.targets[0].id:n.value.value for n in ast.walk(ast.parse(cell))if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant)}
    cu=next((root/'swarm/gpu_v72_11').glob('*.cu'));src=cu.read_text()
    r=json.loads((S/'M5.json').read_bytes())
    need(pin(cu)==r['v72_11_cu_sha256'] and r['pinned_v72_11_sha256']==pin(S/'swarm.zip'),'input')
    need([x['pass']for x in r['d128_launch_bounds_relaxations']]==['loop_fold',1,2],'path')
    a,b=src.index(fields['t2_start']),src.index(fields['t2_end'])
    text=src[:a]+fields['t2_2d']+src[b:]
    for stream in ['stream','0']:
        old=f'v711_tier2_splitk_tile_kernel<<<dim3(t2_blocks), 128, 0, {stream}>>>('
        need(text.count(old)==1,old)
        text=text.replace(old,old.replace('dim3(t2_blocks)','dim3(H_q, k_split)'))
    needle='const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));\n'
    need(text.count(needle)==2 and text.count(fields['atk10_old'])==1,'fold')
    text=text.replace(needle,'').replace(fields['atk10_old'],fields['atk10_new'],1)
    for old,new in [('128, 4','128, 2'),('128, 2','128')]:
        a=f'__launch_bounds__({old}) void v711_tier2_splitk_reduce_kernel'
        need(text.count(a)==1,'bounds')
        text=text.replace(a,a.replace(old,new))
    return dict(base=pin(cu),reconstructed_compile_input=h(text.encode()),bytes=len(text.encode()),status='INFERRED, NO ARCHIVED FINAL SOURCE HASH OR BINARY CHECK')
def audit(root):
    z=json.loads((S/'pinned.ipynb').read_bytes())
    md=z['metadata']['lantern_mission5'];need(md['v711_sha256']==pin(S/'swarm.zip'),'notebook source')
    e=root/'sync/evidence_engine_v2_2';j=json.loads((e/'audit_v72_11_live_receipt.json').read_bytes())
    a=j['v2_2_evaluation']
    for f,p in a['bindings'].items():need(pin(e/'bound_inputs'/f)==p,f)
    graph=json.loads((e/'lantern_v72_11_graph_v2_2.json').read_bytes())
    need(h(json.dumps(graph,sort_keys=True,separators=(',',':')).encode())==a['model_sha256'],'canonical model digest')
    counts=0
    nodes=graph['nodes']
    for n in nodes:
        for binding in n.get('bind',[]):
            f=binding['file']
            need(binding['sha256']==a['bindings'][f],f)
            v=json.loads((e/'bound_inputs'/f).read_bytes())
            for part in binding['path']:v=v[part]
            need(type(v)==type(binding['value']) and v==binding['value'],(f,binding['path']))
            counts+=1
    obs={n['id'] for n in nodes if n['kind']=='observed'}
    def reachable(initial):
        live=set(initial)
        for _ in nodes:
            for n in nodes:
                if n['kind']=='claim' and any(set(q)<=live for q in n['routes']):live.add(n['id'])
        return live-set(initial)
    core=reachable(obs)
    need(core==set(a['evidence_core']['core_certified_claims']),'route support')
    leave=j['assumption_withdrawal_sensitivity']['leave_one_out']
    need({r['withdrawn_root']for r in leave}==obs,'all withdrawals')
    for r in leave:
        kept=reachable(obs-{r['withdrawn_root']})
        need(kept<=core and core-kept==set(r['dropped_core_claims']),'withdrawal')
    claims=a['claims']
    need(all((k in a['evidence_core']['core_certified_claims'])==v['survives_in_core']for k,v in claims.items()),'claim status')
    need(claims['claim.real_v72_production_gate']['core_status']=='HOLD_OPEN','production')
    path=root/'sync/mission5_a100_receipts'
    links=[p for p in path.iterdir() if (root/'M5'/p.name).is_file()]
    same=[p.name for p in links if pin(p)==pin(root/'M5'/p.name)]
    return dict(checked_values=counts,withdrawals=len(leave),checked_bindings=len(a['bindings']),core=len(a['evidence_core']['core_certified_claims']),claims=len(claims),
        production=claims['claim.real_v72_production_gate']['core_status'],scope='Bound receipt checks, no external custody or full chain attestation',
        matching_mission_files=len(same),missing_in_sync=sorted(p.name for p in (root/'M5').iterdir() if p.name not in same),
        source=inspect(root,z),notebook_cells=[h(''.join(c['source']).encode())for c in z['cells']])
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
