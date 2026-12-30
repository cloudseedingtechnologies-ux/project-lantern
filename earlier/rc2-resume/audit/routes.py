"""Local supplement to the immutable receiver. Exercise route coverage and paired
reporting with synthetic objects only. No parsing of candidate submissions. Neither a
simulated route tag nor a synthetic proof establishes native observation or provenance.
"""
from collections import Counter, defaultdict
from pathlib import Path
import csv,io,json,hashlib,os,sys,struct
from itertools import product
H=lambda b:hashlib.sha256(b).hexdigest()
BIN=lambda obj:(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
MODES=('FP64','FP32','BF16')
ROUTES=('WIRE','PUBLIC_STORE')
STATES='AWR'
PASS,FAIL,HOLD='PASS','FAIL','HOLD'
BRANCH='cobalt-build4'
def need(t,msg):
    if not t:raise ValueError(str(msg))
def put(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,'write '+str(p))
def key(x):
    need(type(x['index']) is int and type(x['fallback']) is bool and x['format'] in MODES,'identity type')
    return x['index'],x['stored'],x['format'],x['fallback']
def pinned():
    base=Path('pinned-intake')
    manifest=(base/'SHA256SUMS').read_bytes()
    need(H(manifest)=='1d61fd94fb3fc402eda0211d86bd8b33b6cbc605b0a734dfea727867e300c7d7','intake freeze')
    for line in manifest.decode().splitlines():
        d,p=line.split('  ',1)
        need(H((base/p).read_bytes())==d,'intake '+p)
    frames={f['index']:f for f in map(json.loads,(base/'FRAME-IDENTITIES.jsonl').read_bytes().splitlines())}
    keys=[]
    with (base/'REQUESTS.csv').open() as f:
        for r in csv.DictReader(f):
            i=int(r['index']);t=frames[i]
            need(r['fallback'] in ('0','1') and r['query_sha256']==t['query_sha256'] and r['stored_sha256']==t['stored_sha256'] and t['wire_sha256']==r['reference_wire_sha256'],'input binding')
            keys.append((i,r['stored_sha256'],r['format'],r['fallback']=='1'))
    need(len(set(keys))==len(keys)==3708 and len(frames)==618,'count')
    prior=Path('original-scores/results.jsonl').read_bytes()
    need(H(prior)=='62bce52bbd839be201373f638669c7b785dc5df1d363b72f7ffabff48098dd4d','sealed baseline')
    old={}
    for x in map(json.loads,prior.splitlines()):
        k=key(x)
        need(k not in old and key(x['archived407'])==k,'baseline key')
        need(all(x[n]['outcome']=='M' and x[n]['full']==HOLD for n in ('carbon413',BRANCH)),'preflight columns')
        old[k]=x['archived407']
    need(keys==list(old) and sum(v['full']==PASS for v in old.values())==324,'baseline schedule')
    return keys,frames,old
def disposition(components):
    c=set(components)
    return FAIL if FAIL in c else PASS if c=={PASS} else HOLD
def check_proof(route,observed,records,locks,keys):
    """Assess associations only. One proof object may explicitly cover multiple
    routes. Native validity requires a separate, independently anchored review.
    The fixture address always includes the index of the possibly repeated tensor.
    """
    need(route in ROUTES,'route')
    expected=set(keys);seen=set();duplicates=0
    for actual,k in observed:
        if actual!=route or k not in expected or k in seen or type(k[3]) is not bool or type(k[0]) is not int:duplicates+=1
        else:seen.add(k)
    missing=expected-seen
    slots=defaultdict(list)
    for k in keys:slots[k[0]].append(k)
    bindings={};bad=0;absent=0;seen_i=set();seen_p=set()
    for rec in records:
        i=rec['index'];p=rec['proof_bytes']
        if type(i) is not int or i not in slots or i in seen_i:
            bad+=1;continue
        seen_i.add(i)
        if p is None or not rec.get('applies') or (i,route) not in locks:
            absent+=1;continue
        if route not in rec['applies']:
            # A record for the other route never establishes this route.
            absent+=1;continue
        if not p or H(p) in seen_p:
            bad+=1;continue
        seen_p.add(H(p))
        digest=H(p)
        scope=rec['applies'][route]
        if digest!=locks[i,route]['raw'] or H(BIN(scope))!=locks[i,route]['association']:
            bad+=1;continue
        stable=(scope['route']==route and scope['index']==i and type(scope['index']) is int and
                scope['candidate_pins']==locks[i,route]['candidate_pins'] and scope['stored']==slots[i][0][1] and
                len(scope['calls'])==6 and sorted(scope['calls'])==sorted(locks[i,route]['calls']) and
                scope['physical_capture']==locks[i,route]['physical_capture'])
        if not stable:bad+=1;continue
        bindings[i]=digest
    absent+=len(set(slots)-seen_i)
    state=FAIL if bad or duplicates else HOLD if missing or absent else PASS
    return dict(association_test=state,expected=len(expected),observed=len(seen),missing=len(missing),invalid_observations=duplicates,
                bound_fixtures=len(bindings),missing_proof_or_route=absent,invalid_proofs=bad)
def synthetic(keys,frames,route):
    quartet=[H(('SYNTHETIC-'+s).encode()) for s in ('source','adapter','build','policy')]
    locks={};evidence=[];obs=[(route,k) for k in keys]
    for i in range(618):
        frame=frames[i]
        # Commit to explicit independent mock route labels even when the exercise
        # deliberately uses identical reference frames. No PUBLIC_STORE is inferred.
        d=H(BIN(['synthetic-only',route,frame]))
        cs=[H(BIN(['synthetic-only',quartet,route,k,d])) for k in keys[i*6:i*6+6]]
        scope=dict(route=route,index=i,stored=frame['stored_sha256'],physical_capture=d,calls=cs,candidate_pins=quartet)
        proof=BIN(['synthetic-only',i,route,cs])
        locks[i,route]=dict(raw=H(proof),calls=list(cs),association=H(BIN(scope)),physical_capture=d,candidate_pins=list(quartet))
        evidence.append(dict(index=i,proof_bytes=proof,applies={route:scope}))
    return obs,evidence,locks
def count_transitions(keys,base,trial):
    """Only comparable outcomes enter the 3x3 table. Preserve unpaired rows."""
    need(len(set(keys))==len(keys) and set(base)==set(keys) and set(trial)<=set(base),'paired keys')
    groups=defaultdict(list)
    for k in keys:groups[k[2]+('/ON' if k[3] else '/OFF')].append(k)
    groups['all']=keys
    out={}
    for name,group in groups.items():
        bins={a+'->'+b:[] for a,b in product(STATES,repeat=2)}
        extra=defaultdict(list);guard=defaultdict(list);delta=defaultdict(list)
        for k in group:
            x=base[k];y=trial.get(k,dict(outcome='M',full=HOLD))
            if 'index' in y:need(key(y)==k,'result identity')
            a=x['outcome'];b=y['outcome'];id=x['id']
            need(a in set(STATES) and b in set('AWRMX?'),'outcome')
            if b in set(STATES):bins[a+'->'+b].append(id)
            else:extra[b].append(id)
            if x['full']==PASS:
                group_label='unpaired' if b not in set(STATES) else 'refused' if b=='R' else {PASS:'retained',FAIL:'evidence_failure',HOLD:'unresolved'}[y['full']]
                guard[group_label].append(id)
            if b in set('AW') and a in set('AW'):
                for field in ('proxy','w_contains','w_feasible','output_charge','format_ok'):
                    left=x.get(field,'NA');right=y.get(field,HOLD)
                    if left!=right:delta[field+' '+left+'->'+right].append(id)
            if x['full']!=PASS and y['full']==PASS and b=='A':delta['new_full'].append(id)
            if b=='R':delta['refusal_feasibility_'+x['feasible']].append(id)
        need(sum(map(len,bins.values()))+sum(map(len,extra.values()))==len(group),'exhaustive')
        full=sum(x['full']==PASS for x in (base[k] for k in group))
        need(sum(map(len,guard.values()))==full,'full pass exposure')
        cnt={k:len(v) for k,v in bins.items()}
        out[name]=dict(n=len(group),transitions=cnt,ids=bins,unpaired=extra,at_risk=full,guard=guard,component_changes=delta,
                       accurate_lost=cnt['A->W']+cnt['A->R'],new_accurate=cnt['W->A']+cnt['R->A'],
                       wrong_fixed=cnt['W->A'],wrong_withheld=cnt['W->R'],new_wrong=cnt['A->W']+cnt['R->W'],
                       new_refusal=cnt['A->R']+cnt['W->R'],rescued=cnt['R->A'])
    return out
def selftest(keys,frames,old):
    tests=[]
    def ok(name,t):
        need(t,name);tests.append(name)
    both={r:synthetic(keys,frames,r) for r in ROUTES}
    results={}
    for r in ROUTES:
        obs,proofs,locks=both[r];other=both[ROUTES[1-ROUTES.index(r)]]
        def check(o=obs,p=proofs,l=locks):return check_proof(r,o,p,l,keys)
        good=check(obs[::-1],proofs[::-1])
        ok('complete reverse-order '+r,good['association_test']==PASS and good['observed']==3708 and good['bound_fixtures']==618)
        results[r]=good
        ok('observation absent '+r,check(obs[:-1])['association_test']==HOLD and check(obs[:-1])['missing']==1)
        ok('duplicate observation '+r,check(obs[:-1]+[obs[0]])['association_test']==FAIL)
        ok('other route receipt '+r,check([other[0][0],*obs[1:]])['association_test']==FAIL)
        ok('unbound proof '+r,check(p=[dict(proofs[0],applies={}),*proofs[1:]])['association_test']==HOLD)
        ok('absent proof '+r,check(p=proofs[1:])['association_test']==HOLD)
        ok('wrong proof scope '+r,check(p=other[1])['bound_fixtures']==0 and check(p=other[1])['association_test']==HOLD)
        ok('same-index replay '+r,check(p=[proofs[0],*proofs[:-1]])['association_test']==FAIL)
        ok('no observation lock '+r,check(l={})['association_test']==HOLD)
        ok('altered proof '+r,check(p=[dict(proofs[0],proof_bytes=proofs[0]['proof_bytes']+b' '),*proofs[1:]])['association_test']==FAIL)
        ok('full failure survives missing proof '+r,disposition([PASS,FAIL,HOLD])==FAIL)
        ok('valid only with complete evidence '+r,disposition([PASS,HOLD])==HOLD and disposition([PASS,PASS])==PASS)
        ok('same tensor distinct indices '+r,keys[6*8][1]==keys[6*24][1] and check(obs[:48]+[obs[6*24]]+obs[49:])['association_test']==FAIL)
        one=dict(proofs[0]);scope=dict(one['applies'][r]);one['applies']={r:scope}
        scope['calls']=scope['calls'][1:]
        ok('incomplete switch list '+r,check(p=[one,*proofs[1:]])['association_test']==FAIL)
        # Shared underlying proof is permissible only with an explicit route map,
        # intact bytes and separately anchored six-setting scope for this route.
        shared=BIN(['synthetic-only','two routes explicitly',0])
        document=dict(proofs[0],proof_bytes=shared,applies={**proofs[0]['applies'],**other[1][0]['applies']})
        separate=dict(locks);separate[0,r]=dict(locks[0,r],raw=H(shared))
        ok('shared proof explicitly scoped '+r,check(p=[document,*proofs[1:]],l=separate)['association_test']==PASS)
    # Exercise every direction for every mode and switch using synthetic labels.
    labels={};pool=defaultdict(list)
    for k in keys:pool[k[2],k[3],old[k]['outcome']].append(k)
    for m,b,a in product(MODES,(True,False),STATES):
        for k,t in zip(pool[m,b,a][:3],STATES):
            labels[k]=dict(outcome=t,full=PASS if t=='A' else 'NO_DELIVERY' if t=='R' else FAIL)
    mat=count_transitions(keys,old,labels)
    for g,d in mat.items():
        v=6 if g=='all' else 1
        ok('paired gains and losses '+g,set(d['transitions'].values())=={v} and d['accurate_lost']==d['new_accurate']==d['new_refusal']==d['new_wrong']==2*v and len(d['unpaired']['M'])==d['n']-9*v)
    empty=count_transitions(keys,old,{})['all']
    ok('missing is never refused',len(empty['unpaired']['M'])==3708 and len(empty['guard']['unpaired'])==324 and not sum(empty['transitions'].values()))
    return dict(scope='Synthetic checks of association and accounting only. No measured WIRE or PUBLIC_STORE records. No numerical or provenance credit.',test_count=len(tests),passed=tests,association=results,paired_synthetic={k:dict(n=v['n'],transitions=v['transitions'],unpaired=len(v['unpaired']['M'])) for k,v in mat.items()})
def main(dest):
    os.umask(0o077)
    keys,frames,old=pinned()
    tests=selftest(keys,frames,old)
    missing=dict(indexed_identities_required=3708,received_for_scoring=0,unpaired=3708,unique_settings=3420,full_pass_keys_unpaired=324,full_pass_settings_unpaired=252,refusals=None,gains=None,losses=None,paired=None,status='HOLD')
    ready={'scope':'No candidate output supplied in this run. Null means unmeasured, not zero. The reference wire hash alone cannot bind a PUBLIC_STORE run.',
      'build4_zip_pin':'b4d5127277217261455bc5f92a36a2a7b117e5e44a23188e1c6644c8e4e61749',
      'build4_pin_verified':False,
      'build4':{r:dict(missing,native_proof_coverage_required=618,explicit_route_binding='required',native_proofs_checked=0) for r in ROUTES},
      'carbon413':dict(missing,source_header_verified=True,source_pin='7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa'),
      'addendum':dict(pin='925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478',historical_calls=180,status='HOLD',paired=None,gains=None,losses=None),
      'observational_custody':'UNRESOLVED','real_V72':'HOLD','archived_407':'QUARANTINE','#426':'PAUSED'}
    stream=io.StringIO();w=csv.writer(stream,lineterminator='\n')
    w.writerow(['index','stored_sha256','format','fallback','archived_outcome','archived_full','build4_WIRE','build4_PUBLIC_STORE','carbon413'])
    for k in keys:w.writerow([*k[:3],int(k[-1]),old[k]['outcome'],old[k]['full'],'INCOMPLETE','INCOMPLETE','INCOMPLETE'])
    dest.mkdir(mode=0o700);put(dest/'unpaired.csv',stream.getvalue().encode())
    for p,obj in [('readiness',ready),('synthetic-controls',tests)]:put(dest/(p+'.json'),(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
    print('Synthetic association and transition checks passed',tests['test_count'])
    print('No native observations. Measured comparisons remain on HOLD.')
if __name__=='__main__':main(Path(sys.argv[1]))
