"""Independent control differences and synthetic data-quality trials for v1.0.0.
Requires the separately checked original release. No real benchmark inputs."""
import json,sys,subprocess,hashlib,shutil
from pathlib import Path
from collections import Counter,defaultdict
from itertools import zip_longest
def require(x,y):
 if not x:raise ValueError(y)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,x):
 with p.open('x') as f:print(json.dumps(x,indent=2,sort_keys=True),file=f)
def fields(a,b):return {k:[a.get(k),b.get(k)] for k in sorted(set(a)|set(b)) if k not in a or k not in b or a[k]!=b[k]}
def snapshot(d):
 return {p.name:digest(p) for p in sorted(d.iterdir()) if p.is_file()}
def difference(a,b):
 out={'before':snapshot(a),'after':snapshot(b),'differences':{}}
 for name in ('plan.json','observer-pins.json','checksums.json'):
  out['differences'][name]=fields(load(a/name),load(b/name))
 for name in ('runs.jsonl','events.jsonl','witness.jsonl'):
  diff=[]
  with (a/name).open() as f,(b/name).open() as g:
   for i,(x,y) in enumerate(zip_longest(f,g),1):
    if x!=y:
     x,y=map(json.loads,(x,y))
     diff.append(dict(line=i,run=x['run_id'],query=x.get('query_id'),fields=fields(x,y)))
  out['differences'][name]=diff
 return out
def invariants(d):
 outputs=defaultdict(set);inputs=set();refs=set();proofs=set();pregen=0;arrivals=defaultdict(list)
 for ln in (d/'witness.jsonl').open():
  w=json.loads(ln)
  if w['record']!='query':continue
  require(w['certificate']=='certified' and w['proof_checked'] and w['bound_ppm']==w['hp_error_ppm']==0 and w['fp_agree'],'toy control')
  inputs.add(w['input_sha256']);refs.add(w['reference_sha256']);proofs.add(w['proof_sha256'])
  outputs[w['input_sha256']].add(w['output_sha256'])
  arrivals[w['run_id']].append((w['arrival_ns'],w['query_id'],w['context_id']))
  pregen+=int(w['proof_sha256']==hashlib.sha256(b'demo-only').hexdigest())
 return dict(unique_inputs=len(inputs),reference_ids=len(refs),proof_ids=len(proofs),proofs_matching_demo_label=pregen,
             distinct_arrival_id_context_sequences=len(set(tuple(x) for x in arrivals.values())),
             zero_error_input_groups_with_distinct_output_ids={k:sorted(v) for k,v in outputs.items() if len(v)>1})
def run(root,work,out):
 F=root/'fixtures';v=F/'valid';pin=v/'observer-pins.json';anchors=load(pin)
 require(anchors=={'plan.json':'01687dd0a17682cf89ee4c4c96cdc47a8c2683e5751a2d2785aee24f65d9c5dc','witness.jsonl':'2e9c704646750032c58c139a5dfad6f62651d7e609157ff17c5144cef415c6b1'},'baseline')
 work.mkdir();out.mkdir()
 control=load(v/'result.json')
 diff={name:difference(F/pre,F/name) for pre,name in [('valid','colluding_observer'),('too_few','observer_changed')]}
 diff['comparison']={k:invariants(F/k) for k in ('valid','colluding_observer')}
 diff['positive_vs_replacement_top_level_result_fields']=list(fields(control,load(F/'colluding_observer/result.json')))
 dump(out/'differences.json',diff)
 summary={}
 def score(name,d,pins):
  verdict=out/(name+'.json')
  r=subprocess.run([sys.executable,'-IBS',str(root/'auditor/lantern.py'),'audit',str(d),'--pins',str(pins),'--out',str(verdict)],capture_output=True,text=True)
  require(verdict.exists(),r.stderr)
  result=load(verdict)
  info={'exit':r.returncode,'reason':result.get('reason'),'qualified':result['has_qualified_point'],'scope':result.get('scope')}
  if result.get('valid_structure'):
   info.update({k:result[k]==control[k] for k in ('comparisons','highest_observed','contract')})
   first=result['runs'][0]
   info.update(first_run=first['run_id'],recorded_busy_ns=first['traffic_and_time']['busy_union_ns'],span_ns_by_name=first['span_ns_by_name'],observed_fallback_ns=first['traffic_and_time']['fallback_ns'],first_run_p99_ns=first['queue_inclusive_ns']['p99'])
  summary[name]=info
  print(name,info,flush=True)
 score('baseline',v,pin)
 score('replacement',F/'colluding_observer',F/'colluding_observer/observer-pins.json')
 score('original',F/'colluding_observer',pin)
 score('observer_only',F/'observer_changed',F/'observer_changed/observer-pins.json')
 cases=['output_mismatch','wrong_finish','counter_error','status_error','out_of_range_span','missing_spans','phase_labels','covered_time','extra_numerical','extra_resource','extra_session','run_budget','reordered_events']
 for name in cases:
  d=work/name;d.mkdir()
  for s in ('plan.json','witness.jsonl','runs.jsonl'):shutil.copyfile(v/s,d/s)
  # These are synthetic QA records only. The original detached observer pins
  # are read directly from the fixture. No pin or witness is generated here.
  if name=='run_budget':
   lines=(v/'runs.jsonl').read_bytes().splitlines(keepends=True)
   row=json.loads(lines[0]);row['budget']['threads']+=1
   lines[0]=(json.dumps(row,sort_keys=True)+'\n').encode();(d/'runs.jsonl').write_bytes(b''.join(lines))
  with (v/'events.jsonl').open('rb') as f,(d/'events.jsonl').open('xb') as g:
   lines=f.readlines()
   if name=='reordered_events':lines.reverse()
   for i,line in enumerate(lines):
    if i>0 and name not in ('missing_spans','phase_labels','covered_time'):g.write(line);continue
    x=json.loads(line)
    if name=='output_mismatch':x['output_sha256']=json.loads((F/'colluding_observer/events.jsonl').open().readline())['output_sha256']
    elif name=='wrong_finish':x['finish_ns']-=1
    elif name=='counter_error':x['V_bytes']+=1
    elif name=='status_error':x['correctness_status']='fail'
    elif name=='out_of_range_span':x['spans'][0]['finish_ns']=x['finish_ns']+1
    elif name=='missing_spans':del x['spans'],x['busy_ns']
    elif name=='phase_labels':
     for s in x['spans']:s['name']='fallback'
    elif name=='covered_time':
     x['spans']=[dict(name='compute',start_ns=x['start_ns'],finish_ns=x['finish_ns'])]
     x['busy_ns']=x['finish_ns']-x['start_ns']
    elif name=='extra_numerical':x.update(hp_error_ppm=1000000,bound_ppm=1000000,proof_checked=False)
    elif name=='extra_resource':x.update(peak_threads=99,peak_memory_bytes=10**11)
    elif name=='extra_session':x.update(cluster_id='different-session',kind='measured')
    else:g.write(line);continue
    g.write((json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode())
  manifest={f:digest(d/f) for f in ('plan.json','witness.jsonl','events.jsonl','runs.jsonl')}
  require(all(manifest[f]==anchors[f] for f in anchors),'changed anchor')
  dump(d/'checksums.json',manifest)
  score(name,d,pin)
  summary[name]['same_plan_and_witness']=True
  summary[name]['transport']=manifest
  require(all(digest(d/f)==anchors[f] for f in anchors) and load(pin)==anchors,'anchor drift')
 dump(out/'summary.json',summary)
if __name__=='__main__':run(*(Path(s).resolve() for s in sys.argv[1:4]))
