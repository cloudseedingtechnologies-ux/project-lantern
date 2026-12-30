"""Transport, independently held anchors, cross-checks, and ten separate verdicts."""
from pathlib import Path
import json, os, struct
from receiver import (encode, equal, need, sha, profile, bind, evidence, check, IDS,
                      ATTEMPTS, PASS, FAIL, HOLD, NA)
import timing, lineage, toy

GATES=('transfer','registration','agreement','numerical','certificate','lineage',
       'resources','deadline','sustainable','downstream')
FILES=('plan.json','observer.json','response.json')
MANIFEST='checksums.json'
ERRORS=(ValueError,KeyError,TypeError,OverflowError,OSError,IndexError,AttributeError,RecursionError,ArithmeticError)

def dump(file,data):
    with file.open('xb') as f:
        f.write(json.dumps(data,sort_keys=True,indent=2,allow_nan=False).encode()+b'\n')

def decode(b):
    def unique(items):
        d=dict(items)
        need(len(d)==len(items),'duplicate JSON key')
        return d
    def invalid(x):
        raise ValueError('floating JSON forbidden, use integers or rational strings')
    return json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_float=invalid,parse_constant=invalid)

def read(path):
    need(not path.is_symlink() and path.is_file() and path.stat().st_size<=8*1024*1024,'bad file or size '+path.name)
    return path.read_bytes()

def combine(states):
    opts=set(states)
    return next((s for s in (FAIL,HOLD,PASS) if s in opts),NA)

def spec(q,digest,kind,delta,task):
    attempt=ATTEMPTS[q]
    return dict(profile(),query_id=q,head=0,input_sha256=digest,attempt=attempt,
                delivery_id=f'{q}.a{attempt}',route='dense' if q=='q2' else 'active',
                registered_kind=kind,delta_q8=delta,task=task)

def example():
    lp,lo,lr=lineage.example()
    tp,to,tr=timing.example()
    plan=dict(profile=profile(),timing=tp,lineage=lp,heads={})
    obs=dict(profile=profile(),timing=to,lineage=lo,heads={})
    rec=dict(profile=profile(),timing=tr,lineage=lr,heads={})
    for i,q in enumerate(IDS):
        # The large fourth row is masked. The first pair of coordinates is close.
        data=[(380 if j==0 else 370 if j==1 else 255+((j*5+i)%31))+r*5+i*6
              if r<3 else -12345 for r in range(4) for j in range(64)]
        b=struct.pack('<256h',*data)
        kind=('budget','direct','budget','direct','finite','direct')[i]
        s=spec(q,sha(b),kind,[-8,0,8] if kind=='finite' else [],profile()['task'])
        out=toy.run(b,q=='q2')
        plan['heads'][q]=s
        obs['heads'][q]=dict(capture=bind(s,out),reference=['0','10'] if kind=='budget' else None)
        rec['heads'][q]=dict(spec=s,input=b.hex(),output=out.hex(),task_label=0,proof=evidence(s,b,out,kind))
    return plan,obs,rec

def material(records):
    files={k:encode(v)+b'\n' for k,v in zip(FILES,records,strict=True)}
    sums={k:sha(b) for k,b in files.items()}
    pins={k:sums[k] for k in FILES[:2]}
    files[MANIFEST]=encode(sums)+b'\n'
    return files,pins

def store(root,records):
    root.mkdir(mode=0o700)
    sub=root/'submission'
    cust=root/'custody'
    sub.mkdir()
    cust.mkdir()
    files,pins=material(records)
    for n,b in files.items():
        with (sub/n).open('xb') as f:
            f.write(b)
    dump(cust/'pins.json',pins)

def inventory(sub):
    need(sub.is_dir() and not sub.is_symlink(),'submission directory')
    need(set(p.name for p in sub.iterdir())==set(FILES)|{MANIFEST},'inventory incomplete or extra')
    return {n:read(sub/n) for n in (*FILES,MANIFEST)}

def registration(plan):
    need(set(plan)=={'profile','timing','lineage','heads'} and equal(plan['profile'],profile()),'unsupported registration or build')
    need(equal(plan['lineage'],lineage.example()[0]),'unregistered fallback design')
    need(equal(plan['timing'],timing.example()[0]),'unregistered timing design')
    need(set(plan['heads'])==set(IDS),'head inventory')
    for q,s in plan['heads'].items():
        need(s['registered_kind'] in ('budget','direct','finite'),'unknown checker')
        ds=s['delta_q8']
        if s['registered_kind']=='finite':
            need(q!='q2' and type(ds) is list and 1<len(ds)<=32 and all(type(x) is int and abs(x)<=32767 for x in ds)
                 and 0 in ds and len(set(ds))==len(ds),'finite scope')
        else:
            need(ds==[],'unexpected completion domain')
        h=s['input_sha256']
        need(type(h) is str and len(h)==64 and bytes.fromhex(h).hex()==h,'input pin')
        need(s['task'] in (profile()['task'],None),'unexpected task')
        need(equal(s,spec(q,h,s['registered_kind'],ds,s['task'])),'head or numerical contract')

def link(plan,obs,ledger):
    need(equal(ledger['metrics']['delivered_attempts'],ATTEMPTS),'delivery attempt cross-link')
    for q,s in plan['heads'].items():
        need(ledger['metrics']['delivery_ids'][q]==s['delivery_id'],'delivery ID cross-link')
    spans=obs['timing']['spans']
    jobs=obs['lineage']['work']
    activities={x['task_id']:[x['query_id'],'hot' if x['role']=='hot' else 'fallback',x['worker']] for x in jobs}
    need(equal(activities,plan['timing']['activities']),'work/phase binding')
    starts={t[0]:(t[4],t[5]) for t in spans}
    need(set(starts)==set(activities) and len(starts)==len(spans),'incomplete span cross-link')
    times=sorted(t for pair in starts.values() for t in pair)
    need(len(set(times))==len(times),'ambiguous logical order for this fixture')
    for j in jobs:
        a,b=starts[j['task_id']]
        need([times.index(a),times.index(b)]==[j['begin'],j['end']],'logical/physical order mismatch')
    for q in IDS:
        done,t=obs['timing']['outcomes'][q]
        need(done=='done' and t>=starts[plan['heads'][q]['delivery_id']][1],'completion/lineage discrepancy')

def score(files,pins):
    g=dict.fromkeys(GATES,HOLD)
    report=dict(verdicts=g,scope='synthetic / one registered run',certified_numerical_acceptance=False,reasons=[])
    stage='transfer'
    try:
        need(set(files)==set(FILES)|{MANIFEST},'transfer inventory')
        hashes={n:sha(files[n]) for n in FILES}
        need(equal(decode(files[MANIFEST]),hashes),'transfer digest')
        report['sha256']=hashes
        g[stage]=PASS
        if pins is None:
            report['reasons'].append('No detached pins')
            return report
        stage='registration'
        need(set(pins)==set(FILES[:2]) and pins[FILES[0]]==hashes[FILES[0]],'plan custody mismatch')
        plan=decode(files[FILES[0]])
        registration(plan)
        rec=decode(files[FILES[2]])
        need(set(rec)==set(plan) and equal(rec['profile'],plan['profile']),'reported build or record layout')
        need(type(rec['heads']) is dict and not (set(rec['heads'])-set(IDS)),'unexpected returned head')
        g[stage]=PASS
        stage='agreement'
        need(pins[FILES[1]]==hashes[FILES[1]],'observer custody mismatch')
        obs=decode(files[FILES[1]])
        need(set(obs)==set(plan) and equal(obs['profile'],plan['profile']),'observed build or layout')
        need(type(obs['heads']) is dict and not (set(obs['heads'])-set(IDS)),'unexpected observed head')
        rows={q:check(plan['heads'][q],rec['heads'].get(q),obs['heads'].get(q)) for q in IDS}
        report['heads']=rows
        g['registration']=combine(d['identity'] for d in rows.values())
        for gate in ('numerical','certificate','downstream'):
            g[gate]=combine(d[gate] for d in rows.values())
        g['agreement']=combine(d['agreement'] for d in rows.values())
        stage='lineage'
        led=report['ledger']=lineage.evaluate(plan['lineage'],obs['lineage'],rec['lineage'])
        g[stage]=led['lineage']
        g['agreement']=combine([g['agreement'],led['agreement']])
        stage='resources'
        correct={q:d['numerical'] if d['agreement']==PASS else HOLD for q,d in rows.items()}
        tm=report['time']=timing.evaluate(plan['timing'],obs['timing'],rec['timing'],correct)
        for key in ('resources','deadline','sustainable'):
            g[key]=tm[key]
        g['agreement']=combine([g['agreement'],tm['timing']])
        if led['lineage']==tm['timing']==PASS:
            try:
                link(plan,obs,led)
            except ERRORS as e:
                g['agreement']=FAIL
                report['reasons'].append(str(e))
        report['certified_numerical_acceptance']=all(d.get('certified_numerical_acceptance') for d in rows.values()) and all(
            g[k]==PASS for k in ('transfer','registration','agreement','lineage'))
    except ERRORS as exc:
        g[stage]=FAIL
        report['reasons'].append(stage+' / '+str(exc))
    return report

def audit(sub,pins):
    try:
        files=inventory(sub)
    except ERRORS as exc:
        r=score({},None)
        r['reasons'].append(str(exc))
        return r
    try:
        cust=decode(read(pins)) if pins else None
    except ERRORS as exc:
        r=score(files,None)
        r['reasons'].append('pins / '+str(exc))
        return r
    return score(files,cust)

def recover(partial,clean,pins,dest):
    """Preserve a failed receipt. Copy a clean snapshot only into a new directory."""
    dest.mkdir(mode=0o700)
    first=audit(partial,pins)
    dump(dest/'interrupted.json',first)
    need(first['verdicts']['transfer']==FAIL,'source already complete, do not replace')
    files=inventory(clean)
    held=read(pins)
    replay=score(files,decode(held))
    dump(dest/'candidate.json',replay)
    need(all(replay['verdicts'][k]==PASS for k in ('transfer','registration','agreement')),'candidate custody failure')
    new=dest/'fresh'
    new.mkdir()
    for name,data in files.items():
        with (new/name).open('xb') as f:
            f.write(data)
    need(inventory(new)==files and held==read(pins),'recovery readback mismatch')
    final=audit(new,pins)
    dump(dest/'recovered.json',final)
    need(equal(final,replay),'inconsistent fresh receiver')
    return final

