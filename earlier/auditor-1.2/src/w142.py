"""Read-only diagnostic lane for a fixed, synthetic W142 campaign.

The producer's gate is an observation to test. It cannot grant a certificate.
Both variants remain quarantined. No C++ execution or model contact in this module.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import struct

ARCHIVE = '60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd'
EXPERIMENT = 'df86b55d7cfa3b1d0fa15f6d94dd5ceadf3410e55cd5c4a85459be50c894264c'
VARIANTS = ('original', 'isolated_change')
MODES = ('FP64', 'FP32', 'BF16')
S = 1 << 112
WORD = 1 << 128


def need(yes, why):
    if not yes:
        raise ValueError(why)


def registered():
    targets = {}
    def put(kind, n, mode=0, value=F(1), scale=1.0):
        targets[(kind,n,mode)] = (value, F(scale))
    for n in (544,32767,32768,32769,32804,65535,65536,65537):
        put('gap1', n)
        put('uniform', n)
    for mode in range(3):
        put('dot_big',2,mode,F(1,2),0.1)
        put('dot_small',2,mode,F(0),0.1)
        put('dot_control',2,mode,F(1,2),0.125)
        put('dot_zero',2,mode,F(0))
        put('near65536',2,mode)
        put('at65536',2,mode)
        if mode:
            put('gap1',32804,mode)
    for n in (32769,65536):
        put('tiny',n)
        put('gap128',n)
        put('zero',n,value=F(0))
    return targets


def _decode(token,n):
    need(len(token)==n*16, 'incorrect transcript field length')
    raw = bytes.fromhex(token)
    need(raw.hex()==token, 'noncanonical byte text')
    floats = struct.unpack(f'<{n}d',raw)
    need(all(map(isfinite,floats)), 'nonfinite capture')
    if n>1:
        need(not any(floats[1:]), 'unexpected nonzero tail')
    return F(floats[0])


def _rounded(x, mode):
    """Exact RNE on normal scalars in these fixtures. No double rounding."""
    if mode==0 or not x:
        return x
    need(F(2)**-126 <= abs(x) < F(2)**127, 'outside normal fixture range')
    exp = abs(x.numerator).bit_length()-x.denominator.bit_length()
    exp -= abs(x) < F(2)**exp
    unit = F(2)**(exp - (23 if mode==1 else 7))
    return round(x/unit)*unit


def examine(key, record, expected):
    kind,n,mode = key
    y,scale = expected
    ok, gate, scale_text, bw, ba, budget, pre, delivered = record
    need(ok=='1' and gate in ('0','1'), 'invalid helper or gate result')
    need(_decode(scale_text,1)==scale, 'scale changed')
    bw,ba,budget = [_decode(x,1) for x in (bw,ba,budget)]
    need(bw>=0 and ba>=0 and budget>=bw+ba, 'incomplete budget')
    h,z = [_decode(x,64) for x in (pre,delivered)]
    need(_rounded(h,mode)==z, 'return format mismatch')
    exact = 100*(y-z)**2 <= y*y
    covers = (y-h)**2 <= budget*budget
    accepted = gate=='1'
    # Mathematical sufficient test using the supplied pre-output bound, not its validity.
    inequality = abs(99*h-100*z)+99*budget <= 10*abs(z)
    need(not accepted or inequality, 'gate inconsistent with exact sufficient test')
    scaled = kind in ('dot_big','dot_small')
    result = 'FALSE ACCEPT' if accepted and not exact else 'CORRECT ACCEPT' if accepted else 'DECLINE'
    return dict(fixture=kind,tokens=n,mode=MODES[mode],scale=str(scale),target=str(y),
                output_f64le_sha256=sha256(bytes.fromhex(delivered)).hexdigest(),
                proxy=str(h),delivered=str(z),error2=str((y-z)**2),pre_error2=str((y-h)**2),
                weight=str(bw),arithmetic=str(ba),pre_ceiling=str(budget),
                gate=accepted,exact_conditional_inequality=inequality,
                ceiling_contains_proxy_error=covers,within_tolerance=exact,observation=result,
                assumption='exact scaled dot' if scaled else 'unit or exact power-of-two scale',
                direct_helper_only=True,certification_credit=False)


def read(data):
    assignments = registered()
    rows = {}
    for line in data.decode('ascii').splitlines():
        fields = line.split(' ')
        need(len(fields)==11, '11 fields required')
        key=(fields[0],int(fields[1]),int(fields[2]))
        need(key in assignments and key not in rows, 'unknown or duplicated capture')
        rows[key] = examine(key,fields[3:],assignments[key])
    need(set(rows)==set(assignments), 'missing capture')
    return rows


def _div(n, changed):
    """Independent mathematical model of the two divider loops for a unit term."""
    den = n*S
    need(S<=den<WORD, 'outside comparison domain')
    r = S
    q = 0
    for _ in range(112):
        doubled = 2*r if changed else 2*r % WORD
        bit = doubled >= den
        q = 2*q + bit
        r = doubled - den*bit
    return q,r==0


def astra_rows(rows, recorded, changed):
    divs = []
    need([d['n'] for d in recorded['div']]==[16384,32767,32768,32769,32803,32804,65535], 'divisor inventory')
    for raw in recorded['div']:
        n = raw['n']
        v, remainder = divmod(S,n)
        q, exact = _div(n,changed)
        row = dict(n=n,q=q,exact=exact,floor=v,exact_expected=not bool(remainder),
                   match=(q,exact)==(v,not bool(remainder)))
        need(row==raw, 'Astra quotient discrepancy')
        divs.append(row)
    need([x['n'] for x in recorded['tier']]==[544,32768,32769,32804,65536], 'gate inventory')
    for r in recorded['tier']:
        a = rows['gap1',r['n'],0]
        for field,ours in (('h0','proxy'),('z0','delivered'),('b_weight','weight'),('b_arithmetic','arithmetic')):
            need(F(float(r[field]))==F(a[ours]),'different native scalar')
        need(r['ok'] and r['gate']==a['gate'] and r['within_tau']==a['within_tolerance'] and
             r['false_acceptance']==(a['observation']=='FALSE ACCEPT'), 'different gate diagnosis')
    return divs


def _expect(rows, changed):
    bad = {('near65536',2,m) for m in range(3)}
    bad.update((kind,2,m) for m in range(3) for kind in ('dot_big','dot_small'))
    bad.update({('uniform',65537,0),('tiny',65536,0)})
    if changed:
        decline = {('uniform',65536,0),('gap1',65537,0)}
    else:
        bad.update(('uniform',n,0) for n in (32769,32804,65535,65536))
        bad.update(('gap1',32804,m) for m in range(3))
        bad.update({('gap1',32769,0),('gap1',65537,0),('tiny',32769,0)})
        decline = {('gap1',65535,0),('gap1',65536,0),('gap128',32769,0),('gap128',65536,0)}
    need({k for k,r in rows.items() if r['observation']=='FALSE ACCEPT'}==bad, 'unexpected wrong-accept set')
    need({k for k,r in rows.items() if not r['gate']}==decline, 'unexpected declines')
    need(all(not rows[k]['ceiling_contains_proxy_error'] for k in bad), 'failed premise')
    need(rows['near65536',2,0]['delivered']=='5/4', 'two-token carry')
    need(rows['uniform',65537,0]['delivered']=='65537', 'sum carry')
    if not changed:
        need(rows['uniform',32769,0]['pre_ceiling']=='0' and
             rows['uniform',32769,0]['delivered']=='0', 'exact zero bypass')


def transcript(folder,driver):
    log=json.loads((folder/'native.json').read_bytes())
    need(log['driver']==sha256(driver.read_bytes()).hexdigest() and
         log['archive']==ARCHIVE and log['experimental_407']==EXPERIMENT and
         log['optimization_agrees'] is True, 'provenance discrepancy')
    out={}
    for variant in VARIANTS:
        trial=[]
        for opt in ('O0','O3'):
            name=f'{variant}-{opt}.txt'
            raw=(folder/name).read_bytes()
            need(sha256(raw).hexdigest()==log['transcripts'][name], 'transcript hash mismatch')
            trial.append(raw)
        need(trial[0]==trial[1], 'optimization results disagree')
        out[variant] = trial[0]
    return out


def evaluate(root):
    base=root/'evidence'
    astra=json.loads((base/'astra-q112-local.json').read_bytes())
    info=dict(scope='direct helper plus gate only',production='HOLD',credit=False,variants={})
    residual = F(3*0.1)-3*F(0.1)
    need(residual==F(1,2**55) and residual*(1<<60)==32, 'scale residual')
    info['scale_discrepancy']=dict(small=str(residual),large='32',router_scale='1',contract_dependent=True)
    for which,data in transcript(base/'native',root/'native/capture.cpp').items():
        rows = read(data)
        changed = which=='isolated_change'
        _expect(rows,changed)
        divs = astra_rows(rows,astra[which],changed)
        results=list(rows.values())
        bad=[r for r in results if r['observation']=='FALSE ACCEPT']
        info['variants'][which]=dict(rows=results,counts=dict(Counter(r['observation'] for r in results)),
            unit_scale_wrong=sum(r['scale']=='1' for r in bad),
            contract_conditional_wrong=sum(r['assumption']=='exact scaled dot' for r in bad),
            unsupported_ceilings=sum(not r['ceiling_contains_proxy_error'] for r in results),
            divider=divs,astra_tier_cases_matched=5)
    return info

