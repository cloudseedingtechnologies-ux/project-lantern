"""Offline native v1.2 and read-only v1.1 bridge. One registered synthetic run."""
import json
import os
import struct
import sys
from pathlib import Path
import lineage
import linkage
import timing
import toy
from receiver import (PASS, FAIL, HOLD, NA, V11, V12, encode, sha, need, equal, check,
                      profile, combine, bind, evidence, spec, validate_spec, checker_sources, IDS)

GATES = ('transfer','registration','agreement','numerical','certificate','lineage',
         'resources','deadline','sustainable','downstream')
FILES = ('plan.json','observer.json','response.json')
MANIFEST = 'checksums.json'
ERRORS = (ValueError, KeyError, TypeError, OverflowError, OSError, IndexError, AttributeError,
          RecursionError, ArithmeticError)
LIMIT = 8*1024*1024


def dump(path, data):
    raw = json.dumps(data, sort_keys=True, indent=2, allow_nan=False).encode()+b'\n'
    with Path(path).open('xb') as target:
        target.write(raw)


def decode(b):
    def unique(items):
        data = dict(items)
        need(len(data)==len(items), 'duplicate JSON key')
        return data
    def invalid(_):
        raise ValueError('use integer JSON or canonical rational strings')
    def integer(s):
        need(len(s) <= 24, 'oversize JSON integer')
        return int(s)
    need(type(b) is bytes and len(b) <= LIMIT, 'invalid document size')
    return json.loads(b.decode('utf-8'), object_pairs_hook=unique,
                      parse_float=invalid, parse_constant=invalid, parse_int=integer)


def read(p):
    need(not p.is_symlink() and p.is_file() and p.stat().st_size<=LIMIT, 'file type or size / '+p.name)
    with p.open('rb') as f:
        data = f.read(LIMIT+1)
    need(len(data) <= LIMIT, 'oversized '+p.name)
    return data


def example(schema=V12):
    lp,lo,lr = lineage.example()
    tp,to,tr = timing.example()
    plan = dict(profile=profile(schema), timing=tp, lineage=lp, heads={})
    observer = dict(profile=profile(schema), timing=to, lineage=lo, heads={})
    response = dict(profile=profile(schema), timing=tr, lineage=lr, heads={})
    for i,q in enumerate(IDS):
        data = [(380 if j==0 else 370 if j==1 else 255+((j*5+i)%31))+r*5+i*6
                if r<3 else -12345 for r in range(4) for j in range(64)]
        b = struct.pack('<256h', *data)
        kind = ('budget','direct','budget','direct','finite','direct')[i]
        s = spec(q, sha(b), kind, [-8,0,8] if kind=='finite' else [], plan['profile']['task'],
                 schema=schema, required=(schema==V12))
        out = toy.run(b,q=='q2')
        plan['heads'][q] = s
        observer['heads'][q] = dict(capture=bind(s,out),
            reference=['0','10'] if kind=='budget' or schema==V12 else None)
        response['heads'][q] = dict(spec=s, input=b.hex(), output=out.hex(), task_label=0,
                                    proof=evidence(s,b,out,kind))
    return plan,observer,response


def material(records):
    files = {k:encode(v)+b'\n' for k,v in zip(FILES,records,strict=True)}
    sums = {k:sha(b) for k,b in files.items()}
    pins = {k:sums[k] for k in FILES[:2]}
    files[MANIFEST] = encode(sums)+b'\n'
    return files,pins


def store(root, records):
    root.mkdir(mode=0o700)
    sub, cust = root/'submission', root/'custody'
    sub.mkdir()
    cust.mkdir()
    files,pins = material(records)
    for n,b in files.items():
        with (sub/n).open('xb') as f:
            f.write(b)
    dump(cust/'pins.json', pins)


def inventory(sub):
    need(sub.is_dir() and not sub.is_symlink(), 'submission directory')
    need(set(p.name for p in sub.iterdir()) == set(FILES)|{MANIFEST}, 'inventory incomplete or extra')
    return {n:read(sub/n) for n in (*FILES,MANIFEST)}


def registration(plan):
    need(type(plan) is dict and set(plan)=={'profile','timing','lineage','heads'}, 'plan layout')
    schema = plan['profile']['schema']
    need(equal(plan['profile'], profile(schema)), 'unsupported registration or build')
    need(equal(plan['lineage'], lineage.example()[0]), 'unregistered fallback design')
    need(equal(plan['timing'], timing.example()[0]), 'unregistered timing design')
    need(type(plan['heads']) is dict and set(plan['heads'])==set(IDS), 'head inventory')
    for q,s in plan['heads'].items():
        validate_spec(q,s,schema)
    return schema


def _document(doc, plan, label):
    need(type(doc) is dict and not set(doc)-set(plan), label+' layout')
    need(equal(doc.get('profile'),plan['profile']), label+' build')
    heads = doc.get('heads',{})
    need(type(heads) is dict and not set(heads)-set(IDS), label+' head inventory')
    return doc


def _detach(report, pins, name):
    if pins is None or (type(pins) is dict and not set(pins)-set(FILES[:2]) and name not in pins):
        report['reasons'].append('missing detached pin / '+name)
        return HOLD
    if (type(pins) is not dict or set(pins)-set(FILES[:2]) or
            pins.get(name) != report['sha256'][name]):
        report['reasons'].append('detached pin mismatch or layout / '+name)
        return FAIL
    return PASS


def _initial():
    return dict(verdicts=dict.fromkeys(GATES,HOLD),
                scope='synthetic only / submitted bytes / no historical attestation',
                receiver='1.2.0', checker_sources=checker_sources(),
                certified_numerical_acceptance=False, reasons=[])


def _time(plan, obs, rec, rows, report):
    # Link terminal work BEFORE granting deadline credit. Keep the original
    # outcome measurements, separating unsupported completions from actual errors.
    cross = report['cross_checks'] = linkage.evaluate(plan,obs,rec)
    eligible = cross['per_query']
    # One consumer-bound wrong return can never become an on-time success.
    # Missing chronology removes positive credit but cannot erase this fact.
    correct = {q:d['delivered_numerical'] if eligible.get(q)==PASS or
                  d['delivered_numerical']==FAIL else HOLD for q,d in rows.items()}
    tm = timing.evaluate(plan['timing'], obs.get('timing',{}), rec.get('timing',{}), correct)
    for key in ('resources','deadline'):
        tm[key] = combine([tm[key],cross[key]])
    tm['timing'] = combine([tm['timing'],cross['agreement']])
    tm['point_screen'] = combine([tm['point_screen'],tm['timing'],tm['resources'],tm['deadline']])
    tm['sustainable'] = FAIL if tm['point_screen']==FAIL else HOLD
    if tm['sustainable'] == FAIL:
        tm['reasons'] = [x for x in tm['reasons'] if not x.startswith('sustainable HOLD')]
    tm['invalid_for_performance_claims'] = any(tm[k]!=PASS for k in ('timing','resources','deadline'))
    report['time'] = tm
    return tm


def score(files, pins):
    report = _initial()
    g = report['verdicts']
    stage = 'transfer'
    try:
        need(set(files)==set(FILES)|{MANIFEST}, 'transfer inventory')
        sums = {n:sha(files[n]) for n in FILES}
        need(equal(decode(files[MANIFEST]),sums), 'transfer digest')
        report['sha256'] = sums
        g[stage] = PASS
        stage = 'registration'
        plan_status = _detach(report,pins,FILES[0])
        observer_status = _detach(report,pins,FILES[1])
        report['custody'] = dict(plan=plan_status,observer=observer_status)
        if plan_status != PASS:
            g[stage] = plan_status
            if observer_status == FAIL:
                g['agreement'] = FAIL
            return report
        plan = decode(files[FILES[0]])
        report['submitted_schema'] = registration(plan)
        rec = _document(decode(files[FILES[2]]),plan,'producer')
        g['registration'] = PASS

        # No unanchored observer claim, including a reference, may earn credit.
        stage = 'agreement'
        obs = {}
        if observer_status == PASS:
            try:
                obs = _document(decode(files[FILES[1]]),plan,'observer')
            except ERRORS as exc:
                observer_status = FAIL
                report['reasons'].append('observer / '+str(exc))
        rows = report['heads'] = {q:check(plan['heads'][q],rec.get('heads',{}).get(q),
                                          obs.get('heads',{}).get(q)) for q in IDS}
        g['registration'] = combine(d['identity'] for d in rows.values())
        for gate in ('numerical','certificate','downstream'):
            g[gate] = combine(d[gate] for d in rows.values())
        report['evidence'] = {k:combine(d[k] for d in rows.values())
                              for k in ('proof_presence','proof_verification','reference_consistency','delivered_numerical',
                                        'specified_fp','claim','delivered_downstream')}
        g['agreement'] = combine([observer_status,*[d['agreement'] for d in rows.values()]])
        stage = 'lineage'
        led = report['ledger'] = lineage.evaluate(plan['lineage'],obs.get('lineage'),rec.get('lineage'))
        g['lineage'] = led['lineage']
        g['agreement'] = combine([g['agreement'],led['agreement']])
        if observer_status == PASS:
            stage = 'resources'
            tm = _time(plan,obs,rec,rows,report)
            for key in ('resources','deadline','sustainable'):
                g[key] = tm[key]
            g['agreement'] = combine([g['agreement'],tm['timing']])
        report['certified_numerical_acceptance'] = (
            all(d['certified_numerical_acceptance'] for d in rows.values()) and
            all(g[k]==PASS for k in ('transfer','registration','agreement','lineage')))
    except ERRORS as exc:
        g[stage] = FAIL
        report['reasons'].append(stage+' / '+str(exc))
    return report


def audit(sub,pins):
    try:
        files = inventory(sub)
    except ERRORS as exc:
        r = score({},None)
        r['reasons'].append(str(exc))
        return r
    if pins is None:
        return score(files,None)
    try:
        cust = decode(read(pins))
        need(type(cust) is dict, 'pins must be an object')
    except ERRORS as exc:
        # Preserve the difference between a missing pin file and a malformed one.
        unavailable = not pins.exists() and not pins.is_symlink()
        r = score(files,None if unavailable else False)
        r['reasons'].append('pins / '+str(exc))
        return r
    return score(files,cust)


def recover(partial, clean, pins, dest):
    """Fresh receiver after interrupted transport. No automatic scientific promotion."""
    # No writes inside a submitted tree. In particular, a partial tree may not
    # become the recovery target itself or contain generated evidence.
    for p in (partial, clean):
        need(not dest.resolve().is_relative_to(p.resolve()), 'use an external recovery directory')
    dest.mkdir(mode=0o700)
    first = audit(partial,pins)
    dump(dest/'interrupted.json', first)
    need(first['verdicts']['transfer']==FAIL, 'partial already complete')
    files = inventory(clean)
    anchor = read(pins)
    replay = score(files,decode(anchor))
    dump(dest/'candidate.json',replay)
    need(all(replay['verdicts'][k]==PASS for k in ('transfer','registration','agreement')),
         'candidate transport, registration or custody failure')
    fresh = dest/'fresh'
    fresh.mkdir()
    for name,data in files.items():
        with (fresh/name).open('xb') as f:
            f.write(data)
    need(inventory(fresh)==files and anchor==read(pins), 'recovery readback mismatch')
    final = audit(fresh,pins)
    dump(dest/'recovered.json',final)
    need(equal(final,replay), 'inconsistent fresh receiver')
    return final
