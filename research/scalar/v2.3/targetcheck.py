"""Post-run confirmation audit. No calls to generators, readers, tables or referee."""
from pathlib import Path
from hashlib import sha256
from decimal import Decimal, Context, ROUND_HALF_EVEN
from functools import lru_cache
from math import isqrt
import csv, json, lzma, struct

ROOT = Path(__file__).resolve().parent
CTX = Context(prec=96, rounding=ROUND_HALF_EVEN)
S = 10**90
def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def rows(file):
    with (ROOT/file).open() as f:
        return list(csv.DictReader(f))

def key(r):
    return (r['panel'], r['name'], r['family'], int(r['m']), r['raw'], int(r['q']))

def index(records):
    tab = {}
    for r in records:
        k = key(r)
        need(k not in tab, 'duplicate identity')
        tab[k] = r
    return tab

@lru_cache(None)
def weight(t):
    # Decimal.exp is correctly rounded. For |x| <= 4, exp(x)<81, so at
    # precision 96 absolute error is <= 5e-95. Rounding to a tick adds
    # <= 0.5 at scale 10^90. Thus one integer tick on either side suffices.
    need(abs(t) <= 2048,'exponent')
    w = CTX.exp(CTX.divide(Decimal(t), Decimal(512)))
    return int(CTX.to_integral_value(CTX.scaleb(w, Decimal(90))))

def unpack(z):
    need(0 <= z < 65536 and (z & 32767) < 32640, 'nonfinite BF16')
    e, f = divmod(z & 32767,128)
    return (-1 if z >> 15 else 1) * (f if not e else (128+f) << (e-1))

def bounds(table, q, words):
    # All weights at one key are identical. Combine signed rows exactly
    # before enclosing each coordinate and its delivery residual separately.
    need(len(words)==4 and 1<=abs(q)<=16,'format')
    z = [unpack(w) for w in words]
    if all(not any(c[1:]) for c in table.values()):
        need(not any(z), 'zero target')
        return 'zero', 0
    d2 = e2 = 0
    for j in range(4):
        n = a = r = b = 0
        for k, c in table.items():
            t = k*q
            w = weight(t)
            u = c[1+j] << 126  # v/128 in units of 2^-133
            v = u - c[0]*z[j]
            n += w*u
            r += w*v
            if t:
                a += abs(u)
                b += abs(v)
        d2 += max(0,abs(n)-a)**2
        e2 += (abs(r)+b)**2
    need(d2>0 and 100*e2<=d2,'inclusive norm inequality unresolved or failed')
    return 'signal', 1+isqrt((10**24*e2)//d2) if e2 else 0

def main():
    manifest = (ROOT/'old/SHA256SUMS').read_bytes()
    need(sha256(manifest).hexdigest()=='b9e595da63b84c6326aa2fab11fab801517e3d96d8398eb11477ab248710a54d','v2.2 source')
    pins = {s[66:]:s[:64] for s in manifest.decode().splitlines()}
    for p in ('group/queries.csv','group/events.jsonl.xz','group/builds.csv','inputs.bin.xz'):
        need(sha256((ROOT/'old'/p).read_bytes()).hexdigest()==pins[p],p)
    blob = lzma.decompress((ROOT/'old/inputs.bin.xz').read_bytes())
    builds = rows('old/group/builds.csv')
    need(len(blob)==20480*len(builds)==4587520,'raw length')
    tables = {}
    for i,r in enumerate(builds):
        if r['panel']!='confirm':continue
        buf = blob[20480*i:20480*(i+1)]
        need(sha256(buf).hexdigest()==r['raw'] and r['raw'] not in tables,'physical identity')
        h = {}
        for k,*v in struct.iter_unpack('<5h',buf):
            need(all(-128<=x<=128 for x in (k,*v)),'range')
            c = h.setdefault(k,[0]*5)
            for j,x in enumerate([1]+v):c[j]+=x
        tables[r['raw']] = h
    old = index(r for r in rows('old/group/queries.csv') if r['panel']=='confirm' and r['method']=='G')
    with lzma.open(ROOT/'old/group/events.jsonl.xz','rt') as f:
        events = index(x for x in map(json.loads,f) if x['panel']=='confirm' and x['method']=='G')
    new = [r for r in rows('results/ledger.csv') if r['panel']=='confirm']
    tab = {a:index(r for r in new if r['method']==a)for a in 'GPX'}
    hits = index(rows('results/recovery50.csv'))
    need(len(tables)==32 and len(old)==128 and len(new)==384 and len(hits)==50,'counts')
    need(old.keys()==events.keys() and all(t.keys()==old.keys() for t in tab.values()),'cohort')
    need(hits.keys()=={k for k in old if old[k]['yes']=='0'},'target identities')
    log = {'zero':0,'signal':0,'retained':0,'all_P_X_word_differences':0,'recovered_P_X_word_differences':0}
    peak = {'P':0,'X':0}
    for k,r in old.items():
        g,p,x = (tab[a][k] for a in 'GPX')
        old_w = events[k]['event']['words']
        need(events[k]['tree']==r['tree']==g['tree'] and g['yes']==r['yes']==str(int(bool(old_w))),'old vote')
        need(old_w==[int(w,16)for w in g['words'].split()],'old words')
        need(p['yes']==x['yes']=='1','delivery')
        for a,row in [('P',p),('X',x)]:
            phase,pptr = bounds(tables[k[4]],k[5],[int(w,16) for w in row['words'].split()])
            if k in hits:peak[a]=max(peak[a],pptr)
        log['all_P_X_word_differences']+=p['words']!=x['words']
        if k in hits:
            t=hits[k]
            need(t['P_word']==p['words'] and t['P']==p['stage'] and t['original']==r['stop'],'target event')
            need(t['P_credits']==p['cost'] and t['X_credits']==x['cost'],'target invoice')
            log[phase]+=1
            log['recovered_P_X_word_differences']+=p['words']!=x['words']
        else:
            need(g['words']==p['words'],'previous delivery changed')
            log['retained']+=1
    need((log['zero'],log['signal'],log['retained'])==(32,18,78),'target split')
    print(json.dumps(dict(result='PASS',confirmed=128,recovered=50,peak_recovery_relative_error_upper_times_1e12=peak,**log),sort_keys=True))
if __name__=='__main__':main()
