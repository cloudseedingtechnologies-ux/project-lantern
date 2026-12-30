"""Lantern 1.2 • statement binding, proof replay and evidence judgments."""
import hashlib
import json
from pathlib import Path

from numerics import (PASS, FAIL, HOLD, NA, TERMS, need, analyze, origin, unpack, interval,
                      rational, classify, assess_reference, reference, gate, root_upper, Q)

IDS = tuple('q'+str(i) for i in range(6))
ATTEMPTS = dict(zip(IDS, (1, 2, 2, 1, 1, 1), strict=True))
V11_CHECKER = 'a2bd82f00cf6115c19cfd115a7d697506b8eb06fdac514a50b39d41842e835be'
V11 = 'lantern/1.1'
V12 = 'lantern/1.2'
KINDS = ('direct', 'finite', 'budget')
BAD = (ValueError, KeyError, TypeError, ArithmeticError, AttributeError, RecursionError)


def encode(x):
    return json.dumps(x, allow_nan=False, sort_keys=True, separators=(',', ':')).encode('ascii')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def equal(x, y):
    return encode(x) == encode(y)


def combine(states):
    """A known failure outlives missing evidence. Ignore optional, absent claims."""
    opts = set(states)
    need(opts <= {PASS, FAIL, HOLD, NA}, 'unknown verdict state')
    return next((s for s in (FAIL, HOLD, PASS) if s in opts), NA)


def checker_sources():
    here = Path(__file__).resolve().parent
    return {k: sha((here/k).read_bytes()) for k in ('receiver.py', 'numerics.py')}


def profile(schema=V12):
    need(schema in (V11, V12), 'unsupported schema')
    here = Path(__file__).resolve().parent
    old = schema == V11
    return dict(schema=schema, kind='synthetic', run='run-A', trial='trial-1',
                algorithm='two-lane/1', build={'source_sha256':sha((here/'toy.py').read_bytes()),
                'artifact':'toy.py interpreted directly','runtime':'CPython 3.12 or 3.13',
                'flags':'-IBS','device':'simulated CPU'},
                checker='exact-1.1.0' if old else 'exact-1.2.0',
                checker_sha256=V11_CHECKER if old else sha(encode(checker_sources())),
                shape=[4,64], input_format='i16le Q8 row-major', scores='exp(s * ln 2)',
                score_exponents=[2,1,0,6], mask=[True,True,True,False],
                precision='binary16le', output_shape=[64], stage='consumer',
                contract='L2 exact real <= 1/10 relative, zero exact',
                task='argmax-first-coordinate-on-ties')


def rawhex(s, n):
    need(type(s) is str and len(s) == 2*n, 'byte length')
    b = bytes.fromhex(s)
    need(b.hex() == s, 'noncanonical bytes')
    return b


def spec(q, digest, kind, delta, task, *, schema=V12, required=False):
    attempt = ATTEMPTS[q]
    item = dict(profile(schema), query_id=q, head=0, input_sha256=digest, attempt=attempt,
                delivery_id=f'{q}.a{attempt}', route='dense' if q=='q2' else 'active',
                registered_kind=kind, delta_q8=delta, task=task)
    if schema == V12:
        item['reference_required'] = required
    return item


def validate_spec(q, s, schema):
    need(type(s) is dict and s['registered_kind'] in KINDS, 'unregistered proof type')
    ds = s['delta_q8']
    if s['registered_kind'] == 'finite':
        # A displacement lives in a wider domain than the stored final value.
        limit = 32767 if schema == V11 else 65535
        need(q != 'q2' and type(ds) is list and 1 < len(ds) <= 32 and
             all(type(x) is int and abs(x) <= limit for x in ds) and
             0 in ds and len(set(ds)) == len(ds), 'finite scope')
    else:
        need(ds == [], 'unexpected completion domain')
    rawhex(s['input_sha256'], 32)
    need(s['task'] in (profile(schema)['task'], None), 'unknown task')
    req = s.get('reference_required', False)
    need(type(req) is bool, 'invalid reference policy')
    need(equal(s, spec(q, s['input_sha256'], s['registered_kind'], ds, s['task'],
                       schema=schema, required=req)), 'head identity or numerical contract')


def bind(specification, out):
    return dict(specification, output_sha256=sha(out), output_bytes=len(out))


def seal(binding, kind, payload):
    core = dict(binding=binding, proof_kind=kind, payload=payload)
    return dict(core, statement_sha256=sha(encode(core)))


def evidence(specification, binary, out, kind):
    """Generate a proposed proof. The receiver independently checks the payload."""
    a = analyze(binary, out, specification['route']=='dense')
    if kind == 'direct':
        payload = dict(deficit=[str(a['deficit'])]*2, verdict=a['decision'])
    elif kind == 'budget':
        payload = dict(terms={k:str(v) for k,v in a['terms'].items()}, bound=str(sum(a['terms'].values())))
    elif kind == 'finite':
        payload = dict(deficits=[str(analyze(binary,out,False,d)['deficit']) for d in specification['delta_q8']])
    else:
        raise ValueError('unsupported proof type')
    return seal(bind(specification,out), kind, payload)


def _verify_proof(s, binary, out, a, proof):
    """Pure proof replay. No observer or reference decisions live here."""
    need(type(proof) is dict, 'malformed proof')
    kind = proof['proof_kind']
    payload = proof['payload']
    need(kind == s['registered_kind'], 'proof kind does not match registration')
    need(equal(proof, seal(bind(s,out), kind, payload)), 'stale proof identity, payload or digest')
    need(type(payload) is dict, 'malformed payload')
    if kind == 'direct':
        need(set(payload)=={'deficit','verdict'}, 'interval layout')
        l, u = interval(payload['deficit'])
        need(l <= a['deficit'] <= u, 'deficit excludes actual value')
        verdict = classify(l,u)
        need(verdict == payload['verdict'], 'unjustified interval verdict')
        return dict(proof_verification=HOLD if verdict==HOLD else PASS, claim=verdict,
                    proof_reason='interval straddles decision' if verdict==HOLD else 'direct signed enclosure')
    if kind == 'finite':
        need(s['route']=='active' and len(s['delta_q8'])>1 and 0 in s['delta_q8'], 'completion domain')
        ds = [analyze(binary,out,False,t)['deficit'] for t in s['delta_q8']]
        need(equal(payload, dict(deficits=list(map(str,ds)))), 'incomplete or incorrect universal replay')
        worst = max(ds)
        index = ds.index(worst)
        return dict(proof_verification=PASS, claim=classify(worst,worst), proof_reason='all registered completions replayed',
                    completion_count=len(ds), worst_deficit=str(worst), worst_delta=s['delta_q8'][index])
    need(kind=='budget' and set(payload)=={'terms','bound'}, 'unknown proof or budget layout')
    need(type(payload['terms']) is dict and set(payload['terms'])==set(TERMS), 'incomplete arithmetic budget')
    need(a['fp']==PASS, 'stage chain does not reach these exact return bytes')
    parts = {k:rational(v) for k,v in payload['terms'].items()}
    need(all(parts[k]>=0 and parts[k]**2>=a['term2'][k] for k in TERMS), 'understated arithmetic contribution')
    total = sum(parts.values())
    b = rational(payload['bound'])
    need(b>=total and b*b>=a['error2'], 'claimed bound lacks complete support')
    decision = gate(b,a['h2'])
    return dict(proof_verification=PASS, claim=decision, bound=str(b), sum_terms=str(total),
                proof_reason='complete sufficient budget' if decision==PASS else 'valid ceiling, sufficient test unresolved')


def check(s, record, observed):
    """Assess one already registered head. Missing proof must not erase a known conflict."""
    d = dict.fromkeys(('identity','agreement','numerical','certificate','claim','downstream',
                       'specified_fp','proof_verification','reference_consistency'), HOLD)
    d.update(certified_numerical_acceptance=False, kind=s['registered_kind'], reasons=[])
    issues = d['reasons']
    proof = record.get('proof') if type(record) is dict else None
    d['proof_presence'] = HOLD if proof is None else PASS
    if proof is None:
        d['proof_reason'] = 'missing proof'
        issues.append('missing proof')
    if s['task'] is None:
        d['downstream'] = NA

    # Check input authority independently of the observer.
    binary = out = a = None
    if record is None:
        issues.append('missing head')
    else:
        try:
            need(type(record) is dict and set(record)<={'spec','input','output','proof','task_label'}, 'record layout')
            need(equal(record['spec'], s), 'registration mismatch')
            binary = rawhex(record['input'], 512)
            need(sha(binary)==s['input_sha256'], 'input mismatch')
            first = origin(binary)
            need(all(-32768 <= first+t <= 32767 for t in s['delta_q8']), 'inadmissible completion')
            d['identity'] = PASS
        except BAD as exc:
            d['identity'] = FAIL
            issues.append('identity / '+str(exc))
    if d['identity'] == PASS:
        if record.get('output') is None:
            issues.append('missing return')
        else:
            try:
                out = rawhex(record['output'],128)
                a = analyze(binary,out,s['route']=='dense')
            except BAD as exc:
                d.update(numerical=FAIL, specified_fp=FAIL, agreement=FAIL)
                issues.append('return / '+str(exc))
                if proof is not None:
                    d.update(proof_verification=FAIL, proof_reason='invalid output bytes')
    if a is not None:
        d.update(numerical=a['decision'], specified_fp=a['fp'], decimal70=a['decimal70'], decimal120=a['decimal120'],
                 point_disagreement=any(a[k]!=a['decision'] for k in ('decimal70','decimal120')),
                 error2=str(a['error2']), target2=str(a['target2']), deficit=str(a['deficit']),
                 label=a['received_label'], target=a['expected_label'])
        if s['task'] is not None and 'task_label' in record:
            d['downstream'] = PASS if equal(record['task_label'], d['label']) and d['label']==d['target'] else FAIL

    # A reference speaks only for the pinned consumer's own bytes. A missing or
    # malformed capture does not prevent arithmetic on a well-formed submitted head.
    matching = False
    ref = None
    if observed is None:
        issues.append('missing consumer capture')
    elif type(observed) is not dict:
        d['agreement'] = FAIL
        issues.append('malformed observer head')
    else:
        ref = observed.get('reference')
        extra = bool(set(observed) - {'capture','reference'})
        if extra:
            d['agreement'] = FAIL
            issues.append('extra observer field')
        if observed.get('capture') is None:
            issues.append('missing consumer binding')
        elif out is not None and a is not None:
            matching = equal(observed['capture'],bind(s,out))
            if not matching:
                d['agreement'] = FAIL
                issues.append('different observed delivery')
            elif not extra:
                d['agreement'] = PASS

    # Crucially this block precedes every proof-presence decision.
    detail = assess_reference(ref, a['error2'] if a is not None else None,
                              required=s.get('reference_required', False) or type(observed) is not dict,
                              matched=matching)
    d['reference_check'] = detail
    d['reference_consistency'] = detail['status']
    if detail['status'] in (FAIL, HOLD):
        issues.append('reference / '+detail['reason'])
    if a is not None and proof is not None:
        try:
            d.update(_verify_proof(s, binary, out, a, proof))
        except BAD as exc:
            d.update(proof_verification=FAIL, proof_reason=str(exc))
        if d['proof_verification'] != PASS:
            issues.append('proof / '+d['proof_reason'])
    if proof is not None and 'proof_reason' not in d:
        d['proof_reason'] = 'registered input and finite output required for replay'
    if 'bound' in d and detail.get('well_formed') and matching:
        d['bound_vs_reference'] = reference(*interval(ref, nonnegative=True), rational(d['bound']))
    else:
        d['bound_vs_reference'] = NA
    # Legacy ceiling alias. A supplied direct or finite reference is present
    # even when no budget ceiling exists. Use reference_check for its status.
    d['reference'] = d['bound_vs_reference'] if detail['observed'] else 'absent'
    d['delivered_numerical'] = d['numerical'] if d['agreement'] == PASS else HOLD
    d['delivered_downstream'] = d['downstream'] if d['agreement']==PASS or d['downstream']==NA else HOLD
    # A proof of failure is valid evidence. An inconclusive claim cannot certify.
    d['certificate'] = combine([d['proof_presence'], d['proof_verification'],
                                d['reference_consistency'], HOLD if d['claim']==HOLD else NA])
    d['certified_numerical_acceptance'] = all(d[k]==PASS for k in
                                            ('identity','agreement','numerical','certificate','claim'))
    return d
