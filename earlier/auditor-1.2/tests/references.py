"""Three independent axes of reference evidence. No network or native code."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import struct
import audit
import oracle12
import receiver as n
import toy
from numerics import PASS, FAIL, HOLD, NA, need

QS = ('q0','q1','q4')
DIRECT = ('q1','direct')
TABLE = {
    'wide':(['0','10'], PASS),
    'above':(['1000','1000'], FAIL),
    'below':(['0','0'], FAIL),
    'wide_integer':(['0','9'*100], PASS),
    'inverted':(['2','1'], FAIL),
    'negative':(['-1','10'], FAIL),
    'negative_zero':(['-0','10'], FAIL),
    'padded':(['00','10'], FAIL),
    'reducible':(['0','20/2'], FAIL),
    'denominator_zero':(['0','10/0'], FAIL),
    'unicode':(['０','10'], FAIL),
    'extra':(['0','5','10'], FAIL),
    'boolean':([False,'10'], FAIL),
    'too_long':(['0','9'*101], FAIL),
    'object':({'lo':'0','hi':'10'}, FAIL),
    'null':(None, NA),
    'omitted':(None, NA)
}
PROOF = {'exact':PASS,'omitted':HOLD,'null':HOLD,'string':FAIL,'empty':FAIL,
         'edited':FAIL,'wrong_head':FAIL,'resealed_bad_math':FAIL}
CAPTURE = {'same':PASS,'missing':HOLD,'wrong':FAIL,'extra':FAIL}


def copy_json(x):
    # Detach construction-time aliases between plan, observer, claim and proof.
    return audit.decode(n.encode(x))


def choose(name, expected, actual, **extra):
    return dict(id=name, expected=expected, actual=actual, **extra, **{'pass':n.equal(expected,actual)})


def rebuild(c,q,*,binary=None,returned=None,policy=None,ds=None):
    p,o,r = c
    s = copy_json(p['heads'][q])
    row = r['heads'][q]
    if policy is not None:
        s['reference_required'] = policy
    if ds is not None:
        s['delta_q8'] = ds
    if binary is None:
        binary = bytes.fromhex(row['input'])
    if returned is None:
        returned = toy.run(binary,s['route']=='dense')
    s['input_sha256'] = n.sha(binary)
    p['heads'][q] = s
    row.update(spec=copy_json(s), input=binary.hex(),output=returned.hex(),
               task_label=max(range(64),key=n.unpack(returned).__getitem__),
               proof=n.evidence(copy_json(s),binary,returned,s['registered_kind']))
    o['heads'][q]['capture'] = n.bind(copy_json(s),returned)
    return c


def original(root):
    """Twelve historical anchored cases, then a separate twelve-case native replication."""
    originals = json.loads((root/'evidence/astra-auditor-local.json').read_bytes())['additional']
    rows=[]
    for schema in (n.V11,n.V12):
        base = audit.example(schema)
        previous = None
        for i,(q,high,present) in enumerate(product(QS,(False,True),(True,False))):
            ref = ['1000','1000'] if high else ['0','10']
            p,o,r = c = copy_json(base)
            o['heads'][q]['reference'] = ref
            if not present:
                r['heads'][q]['proof']=None
            data,anchors = audit.material(c)
            if not present:
                need(previous==anchors,'pin change between proof-on and proof-off')
            previous = anchors
            rr = audit.score(data,anchors)
            h = rr['heads'][q]
            old = originals[i]
            oracle = oracle12.analyze(bytes.fromhex(r['heads'][q]['input']), bytes.fromhex(r['heads'][q]['output']),
                                      p['heads'][q]['route'],ref)
            expect11 = HOLD if not present else FAIL if high else PASS
            need((q,present,ref,expect11,present and not high,str(oracle['error2']))==
                 (old['head'],old['proof_present'],old['reference'],old['gate'],old['accepted'],old['error2']),
                 'historical fixture mismatch')
            if schema==n.V11:
                need(old['anchors']==anchors, 'historical pair custody mismatch')
            proof = PASS if present else HOLD
            expected = dict(proof_presence=proof,proof_verification=proof,reference_consistency=FAIL if high else PASS,
                            certificate=FAIL if high else proof,numerical=PASS,agreement=PASS,
                            accepted=present and not high,error2=str(oracle['error2']))
            actual = {k:h[k] for k in expected if k!='accepted'}
            actual['accepted']=rr['certified_numerical_acceptance']
            need(oracle['reference_consistency']==expected['reference_consistency'], 'independent reference check')
            rows.append(choose(f'{schema}.{q}.{"conflict" if high else "wide"}.{"proof" if present else "none"}',
                               expected, actual, anchors=anchors, schema=schema, head=q, reference=ref,
                               proof_kind=h['kind'], proof_present=present, v11_recorded=expect11 if schema==n.V11 else None,
                               reason=h['reference_check']['reason']))
    return rows


def change_proof(row, form):
    if form=='exact':
        return
    if form=='null':
        row['proof']=None
    elif form=='omitted':
        del row['proof']
    elif form=='string':
        row['proof']='the arithmetic was checked'
    elif form=='empty':
        row['proof']={}
    elif form=='edited':
        row['proof']['statement_sha256']='0'*64
    elif form in ('wrong_head','resealed_bad_math'):
        proof=row['proof']
        payload,kind=proof['payload'],proof['proof_kind']
        if form=='wrong_head':
            proof['binding']['head']=1
        elif kind=='direct':
            payload['deficit']=['1000','1000']
            payload['verdict']=FAIL
        elif kind=='budget':
            payload['terms']['omitted_mass']='0'
        else:
            payload['deficits'][0]='1000'
        row['proof']=n.seal(proof['binding'],kind,payload)
    else:
        raise AssertionError(form)


def exhaustive():
    """Whole product on the declared finite alphabet, using independent expected labels."""
    counts=Counter()
    receipt=sha256()
    anomalies=[]
    total=0
    for schema,policy in ((n.V11,None),(n.V12,False),(n.V12,True)):
        base = audit.example(schema)
        for q in QS:
            p,o,r = rebuild(copy_json(base),q,policy=policy)
            spec,proto,obs = p['heads'][q],r['heads'][q],o['heads'][q]
            for label,(ref,expected_ref) in TABLE.items():
                independent = oracle12.analyze(bytes.fromhex(proto['input']),bytes.fromhex(proto['output']),
                                                spec['route'],ref)
                need(independent['reference_consistency']==expected_ref, 'independent interval expectation')
                for proof,capture in product(PROOF,CAPTURE):
                    request = deepcopy(proto)
                    change_proof(request,proof)
                    witness = deepcopy(obs)
                    witness['reference']=ref
                    if label=='omitted':
                        del witness['reference']
                    if capture=='missing':
                        del witness['capture']
                    if capture=='wrong':
                        witness['capture']['output_sha256']='0'*64
                    if capture=='extra':
                        witness['unregistered']=True
                    evaluated=n.check(spec,request,witness)
                    expected=expected_ref
                    if expected==NA and policy:
                        expected=HOLD
                    if label in ('wide','above','below','wide_integer') and capture in ('wrong','missing'):
                        expected=HOLD
                    pp=PROOF[proof]
                    cert=(FAIL if FAIL in (expected,pp) else HOLD if HOLD in (expected,pp) else PASS)
                    agree=CAPTURE[capture]
                    desired=dict(identity=PASS, agreement=agree,
                                 proof_presence=HOLD if pp==HOLD else PASS, proof_verification=pp,
                                 reference_consistency=expected,numerical=PASS,specified_fp=PASS,certificate=cert,
                                 delivered_numerical=PASS if capture=='same' else HOLD,
                                 delivered_downstream=PASS if capture=='same' else HOLD,
                                 claim=PASS if pp==PASS else HOLD,
                                 certified_numerical_acceptance=cert==PASS and agree==PASS)
                    actual={k:evaluated[k] for k in desired}
                    key=(schema,policy,q,label,proof,capture)
                    receipt.update(n.encode([key,desired,actual])+b'\n')
                    total+=1
                    if not n.equal(desired,actual):
                        anomalies.append(dict(key=key,expected=desired,actual=actual))
                    counts['certificate '+actual['certificate']]+=1
                    counts['reference '+actual['reference_consistency']]+=1
                    counts['certified']+=actual['certified_numerical_acceptance']
                    if capture=='same' and label in ('above','below') and proof in ('omitted','null'):
                        counts['retained_known_conflicts']+=actual['reference_consistency']==FAIL
                    if capture=='extra' and label in ('above','below') and proof in ('omitted','null'):
                        counts['retained_extra_field_conflicts']+=actual['reference_consistency']==FAIL and agree==FAIL
    need(total==3*3*len(TABLE)*len(PROOF)*len(CAPTURE), 'incomplete reference grid')
    return dict(cases=total,matched=total-len(anomalies),probes_sha256=receipt.hexdigest(),
                counts=dict(counts),mismatches=anomalies,
                levels=dict(registrations=['legacy optional','native optional','native required'],
                            heads=list(QS),references=list(TABLE),proofs=list(PROOF),capture=list(CAPTURE)))


def fixtures(name):
    c=copy_json(audit.example())
    if name=='clean':
        return c
    if name=='missing-conflict':
        c[1]['heads']['q1']['reference']=['1000','1000']
        del c[2]['heads']['q1']['proof']
    elif name=='proved-conflict':
        c[1]['heads']['q1']['reference']=['1000','1000']
    elif name=='known-wrong':
        rebuild(c,'q1',returned=bytes(128))
        c[1]['heads']['q1']['reference']=['0','100']
    elif name=='equality':
        binary=boundary('second')
        rebuild(c,'q1',binary=binary)
    elif name=='timing-conflict':
        c[1]['timing']['outcomes']['q0']=['done',1000]
        del c[1]['timing']['phase_counts']['cold']
    else:
        raise ValueError('unknown illustration')
    return c


def boundary(name):
    if name=='first':
        a,b,c=[52,4,68],[-204,4,-188],[206,6,212]
    elif name=='second':
        a,b,c=[4,48,24],[4,48,24],[8,88,16]
    else:
        raise ValueError('unknown boundary')
    return struct.pack('<256h',*(a+[0]*61+b+[0]*61+c+[0]*125))

