"""Dense review only, never consulted by the solver. Python 3.12 standard library."""
import collections,csv,hashlib,json,random,re,struct,sys
from functools import cache
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_frozen as cf

def need(condition,message):
    if not condition:
        raise ValueError(message)

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def unique_object(items):
    need(len(set(k for k,v in items)) == len(items),'duplicate JSON name')
    return dict(items)

def vector(x):
    need(type(x) is str and re.fullmatch('[0-9a-fA-F]{256}',x),'invalid vector text')
    b=bytes.fromhex(x)
    cf.from_bf16(b)
    return b

def key_of(doc):
    need(type(doc) is dict and all(k in doc for k in ('key','old','new','accept','route')),'record shape')
    k=doc['key']
    need(type(k) is list and len(k)==6 and type(k[0]) is str, 'key')
    family_type=str if k[0] in cf.ROUTES else int
    need(type(k[1]) is family_type and all(type(x) is int for x in k[2:]),'typed key')
    need(type(doc['accept']) is bool and type(doc['old_pass']) is bool and type(doc['route']) is str and doc['route'],'status')
    return tuple(k)

def table(path):
    out={}
    for line in path.read_bytes().splitlines(keepends=True):
        doc=json.loads(line,object_pairs_hook=unique_object)
        k=key_of(doc)
        need(k not in out,'duplicate key')
        out[k]=(vector(doc['old']),vector(doc['new']),doc['accept'],doc['route'],sha(line),doc['old_pass'])
    return out

def prior(v22):
    files={}
    for name,pin in list(cf.PINS.items())+[("poly.json","7c0d7ca025af113a381b60e1b8f2f6c72247cc8217d4b3cdf345e517c462f783")]:
        files[name]=(v22/name).read_bytes()
        need(sha(files[name])==pin,"v22 pin "+name)
    jobs,init,mixed=cf.generate()
    need(init==json.loads(files["fixtures.json"])['latent_inputs_sha256'],'prior initial input')
    need(mixed==json.loads(files['observations/transfer.json'])['latent_sha256'],'prior transfer input')
    ref={}
    for ix,raw in enumerate(files['observations/directional.jsonl'].splitlines(),1):
        *ident,methods=json.loads(raw)
        gate,truth,ppb,old=methods['d64']
        k=tuple(ident)
        need(k not in ref,'prior duplicate')
        ref[k]=(ix,vector(old),gate,truth,ppb)
    need(len(jobs)==len(ref)==1728 and jobs.keys()==ref.keys(),'prior coverage')
    need(sha(b''.join(b for _,b,_,_,_ in ref.values()))=='b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074','old bytes')
    coeff={(e['radius'],e['degree']):e['coefficients_Q32'] for e in json.loads(files['poly.json'])['polynomials']}
    return jobs,ref,coeff

def bf16_rational(num,den):
    # Binary search among nonnegative BF16 magnitudes. Select the nearer neighbor;
    # when exactly equidistant, magnitude-word parity implements ties to even.
    need(den>0 and abs(num)<=den,'magnitude')
    def scaled(w):
        exponent,fraction=divmod(w,128)
        return ((128+fraction)<<(exponent-1)) if exponent else fraction
    a,b=0,0x3f80
    value=abs(num)<<133
    while b-a>1:
        c=(a+b)//2
        if scaled(c)*den<=value:a=c
        else:b=c
    d0=value-den*scaled(a)
    d1=den*scaled(b)-value
    chosen=a if (d0<d1 or (d0==d1 and a%2==0)) else b
    return chosen | (0x8000 if num<0 and chosen else 0)

def d64_reader(coeff,powers):
    # Rebuild the old proxy directly from its per-row kernel. No packed moments.
    @cache
    def poly(T,m,x):
        return sum(c*x**i*32**(6-i) for i,c in enumerate(coeff[T,m]))
    axis={}
    for d in range(-64,65):
        lo,hi=powers[4*abs(d)]
        if d<0:lo,hi=cf.S**2//hi,-(-cf.S**2//lo)
        need((lo<<20)//cf.S==(hi<<20)//cf.S,'old axis floor')
        axis[d]=((lo<<20)//cf.S)-(1<<20)-(d<<14)
    def regenerate(key,job):
        rows,u,r=job
        route,_,n,_,T,g=key
        acc=[0]*64
        D=0
        for k,(a,b,v) in enumerate(rows[:n]):
            core=sum(x*y for x,y in zip(a,u))
            signed=sum((g*t*w<<15)+(8 if abs(t)==4 else abs(t))*axis[(g if t>0 else -g)*w]
                       for t,w in zip(b,r) if t)
            kernel=(poly(T,6,core)<<23)+poly(T,4,core)*signed
            mass=256 if route=='two_cell' and k<2 else 1
            weight=mass*kernel
            D+=weight
            for i,x in enumerate(v):acc[i]+=x*weight
        return struct.pack('>64H',*(bf16_rational(t,16*D) for t in acc))
    return regenerate

def parser_checks():
    key=['initial','coherent',64,0,1,0]
    entry=dict(key=key,accept=True,old_pass=True,route='control',old='0000'*64,new='0000'*64)
    need(key_of(entry)==tuple(key),'positive controlled key')
    cases=[('bool_coordinate',lambda:key_of(dict(entry,key=key[:-1]+[False]))),
           ('float_coordinate',lambda:key_of(dict(entry,key=key[:-1]+[0.0]))),
           ('numeric_accept',lambda:key_of(dict(entry,accept=1))),
           ('short_vector',lambda:vector('0000'*63)),
           ('nonfinite_last_word',lambda:vector('0000'*63+'7fc1')),
           ('duplicate_field',lambda:json.loads('{"accept":true,"accept":false}',object_pairs_hook=unique_object))]
    for name,attempt in cases:
        try:attempt()
        except ValueError:continue
        raise ArithmeticError('failed control '+name)
    return [name for name,_ in cases]

def code(v):
    return json.dumps(v,separators=(',',':'),sort_keys=True)

def run(v22,answers,dest):
    need(not dest.exists(),'fresh output directory required')
    jobs,ref,coeff=prior(v22)
    extra,transfer_sha=fresh()
    need(len(extra)==576 and not jobs.keys() & extra.keys(),'fresh count')
    jobs.update(extra)
    evidence=table(answers)
    need(jobs.keys()==evidence.keys(),'full key set')
    need(sha(b''.join(evidence[k][0] for k in sorted(extra)))=='c5f297a9945a59843335616a318548fa4e9367c8849956bd0d3ca2deac41e441','historical transfer bytes')
    powers=cf.exp_grid()
    sanity=cf.checks(powers)+parser_checks()
    regenerate=d64_reader(coeff,powers)
    verdicts={}
    report={}
    routes={}
    high={}
    accepted_hash=hashlib.sha256()
    changed_words=collections.Counter()
    for k,job in jobs.items():
        old,new,accepted,route,linehash,oldpass=evidence[k]
        sample=cf.stream(k,job)
        derived=regenerate(k,job)
        need(old==derived,'D64 direct reproduction '+str(k))
        prev,a,b=cf.evaluate(sample,cf.from_bf16(old),powers)
        curr,c,d=cf.evaluate(sample,cf.from_bf16(new),powers) if old!=new else (prev,a,b)
        if k in ref:
            ix,b0,gate,truth,ppb=ref[k]
            need(derived==b0 and prev==(truth==1) and (b+999999)//1000000==ppb,'historical tie '+str(k))
            cohort='historical'
            kind='prior_pass' if gate else ('prior_correct_deferral' if prev else 'prior_miss')
        else:
            ix=gate=None
            cohort='fresh'
            kind='fresh_prior_correct' if prev else 'fresh_prior_wrong'
        if accepted:
            accepted_hash.update(new)
        changed=sum(old[j:j+2]!=new[j:j+2] for j in range(0,128,2))
        labels=('all',cohort,k[0],kind)
        for label in labels:
            counts=report.setdefault(label,collections.Counter())
            counts['rows']+=1
            counts['old_accurate']+=prev
            counts['new_accurate']+=curr
            counts['delivered']+=int(accepted)
            counts['false_deliveries']+=int(accepted and not curr)
            counts['unchanged_accurate_replacement']+=int(accepted and prev and not changed)
            counts['same_proof_old_pass']+=int(oldpass)
            counts['same_proof_false_old_pass']+=int(oldpass and not prev)
            counts['either_certified']+=int(oldpass or accepted)
            counts['certified_replacement_only']+=int(not oldpass and accepted)
            counts['prior_accurate_requiring_change']+=int(prev and not oldpass and accepted)
            counts['both_certified']+=int(oldpass and accepted)
            counts['old_only']+=int(oldpass and not accepted)
            counts['accurate_deferred']+=int(curr and not accepted)
            counts['incorrect_deferred']+=int(not curr and not accepted)
            counts['changed_vectors']+=int(changed>0)
            counts['changed_words']+=changed
            counts['wrong_to_correct_delivered']+=int(accepted and not prev and curr)
            counts['accuracy_regressions']+=int(prev and not curr)
            if d is not None and accepted:
                if label not in high or d>high[label]['upper_ppq']:
                    high[label]=dict(key=k,upper_ppq=d,lower_ppq=c)
        routes.setdefault(cohort,collections.Counter())[route]+=1
        changed_words[changed]+=1
        verdicts[k]=dict(key=k,source_line_sha256=linehash,v22_receipt_line=ix,
            d64_sha256=sha(old),candidate_sha256=sha(new),route=route,accepted=accepted,
            old_accurate=prev,old_pass=oldpass,new_accurate=curr,changed_words=changed,old_lower_ppq=a,
            old_upper_ppq=b,new_lower_ppq=c,new_upper_ppq=d)
    paired=collections.Counter()
    for k in extra:
        if k[0]!='original':continue
        counterpart=('permuted',)+k[1:]
        u,v=verdicts[k],verdicts[counterpart]
        paired['pairs']+=1
        paired['old_word_disagreements']+=int(u['d64_sha256']!=v['d64_sha256'])
        paired['new_word_disagreements']+=int(u['candidate_sha256']!=v['candidate_sha256'])
        paired['accept_disagreements']+=int(u['accepted']!=v['accepted'])
        paired['old_pass_disagreements']+=int(u['old_pass']!=v['old_pass'])
        paired['accuracy_disagreements']+=int(u['new_accurate']!=v['new_accurate'])
        paired['route_disagreements']+=int(u['route']!=v['route'])
        paired['both_accurate_delivered']+=int(all(r['accepted'] and r['new_accurate'] for r in (u,v)))
    need(paired['pairs']==288,'pairing')
    dest.mkdir(mode=0o700,parents=True)
    out=''.join(code(v)+'\n' for v in verdicts.values()).encode('ascii')
    summary=dict(rows=len(verdicts),error_units='1e-15',transfer_input_sha256=transfer_sha,
        answers_sha256=sha(answers.read_bytes()),verdicts_sha256=sha(out),
        canonical_accepted_bytes_sha256=accepted_hash.hexdigest(),totals=report,
        max_accepted_relative=high,route_counts=routes,paired=paired,
        changed_words_histogram=changed_words,controls=sanity,control_count=len(sanity),
        direct_D64_matches=len(verdicts),frozen_v22_matches=len(ref))
    (dest/'verdicts_v24.jsonl').write_bytes(out)
    (dest/'summary_v24.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:report[k] for k in ('historical','prior_miss','fresh')}))
    print(json.dumps(paired))
    need(not report['all']['false_deliveries'] and not report['all']['same_proof_false_old_pass'],'inaccurate accepted output')

def fresh():
    # Reimplement the four extra paired families specified by transfer.py.
    # The SHA-256 input stream is JSON-L of [seed,order,rows,draws], no spaces.
    jobs={}
    digest=hashlib.sha256()
    for index in range(4):
        seed=23301+index
        rng=random.Random(seed)
        rows=[]
        for i in range(512):
            a=tuple(rng.randrange(-8,9) for _ in range(3))
            b=[0]*61
            if i<61:
                b[i]=rng.choice((-4,4))
            elif i<64:
                a=tuple(8*int(j+61==i) for j in range(3))
            else:
                for _ in range(rng.randint(1,4)):
                    b[rng.randrange(61)]+=rng.choice((-1,1))
            v=[rng.randrange(-16,17) for _ in range(64)]
            if i%2:
                v=[-j for j in rows[-1][2]]
                if i>=64:
                    a=tuple(min(8,max(-8,j+rng.choice((-1,0,0,1)))) for j in rows[-1][0])
                    v[i%64]=min(16,max(-16,v[i%64]+1))
            rows.append((a,tuple(b),tuple(v)))
        permuted=list(rows)
        random.Random(23401+index).shuffle(permuted)
        need(rows!=permuted and collections.Counter(rows)==collections.Counter(permuted),'exact row permutation')
        draws=list(cf.queries(230+index,512))
        for order,ordered in [('original',rows),('permuted',permuted)]:
            digest.update((code([seed,order,ordered,draws])+'\n').encode('ascii'))
            for draw,T,g,u,r in draws:
                jobs[order,seed,512,draw,T,g]=(ordered,u,r)
    return jobs,digest.hexdigest()

if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: python3 -IBS check_v24.py V22 ANSWERS.jsonl NEW_FOLDER')
    run(*map(Path,sys.argv[1:]))
