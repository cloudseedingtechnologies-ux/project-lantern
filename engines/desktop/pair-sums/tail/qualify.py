"""Deterministic functional qualification. Optional --witness ID prints the complete proof."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from certified import Tables,Sealed,np,require,rounded,word_value,packet
import synthetic as st,oracle
from compare import Dense


def digest(o):
    return hashlib.sha256(json.dumps(o,separators=(',',':'),sort_keys=True).encode()).hexdigest()


def icheck(lo,hi,a,b):
    require((int(lo)<<oracle.BITS)<=a<<31<=b<<31<=(int(hi)<<oracle.BITS),'weight containment')


def exact_checks(tables,lookup):
    # Test the entire finite BF16 lattice and every finite adjacent tie.
    for i,n in enumerate(lookup):
        if n is None:continue
        require(word_value(i)==n and rounded(n,1)==(i if n else 0),'finite lattice round trip')
    for i in range(0x7f7f):
        x=lookup[i]+lookup[i+1]
        tie=i+(i&1)
        require(rounded(x,2)==tie and rounded(-x,2)==tie+32768,'nearest-even tie')
    # Independent exponential checks at carry boundaries and off-grid points.
    exact=oracle.Context(prec=512);real=oracle.Context(prec=126)
    points={(1<<k)+i for k in range(30) for i in (-1,0,1)}
    points.update(map(int,np.random.Generator(np.random.PCG64(7011312)).integers(0,1<<29,size=512)))
    gaps=[((m<<1)+o)<<(266-25) for m in sorted(points) for o in (0,1)]
    refs=[oracle.bracket(x,exact,real) for x in gaps]
    for t in tables:
        g=np.array([min(1<<29,x>>242) for x in gaps],np.int64)
        lo,hi=t.endpoints(g,np.array([x==0 for x in gaps]))
        for i,(a,b) in enumerate(refs):icheck(lo[i],hi[i],a,b)
    # Largest permitted packet tests aggregate signed arithmetic without a reference scan.
    q=np.zeros(64,np.uint16);k=np.zeros((32772,64),np.uint16);v=np.full_like(k,0x7f7f)
    v[0]=0x7bff
    proof=Sealed(k,v).evaluate(q,tables[0])
    expected=(32771*lookup[0x7f7f]+lookup[0x7bff])<<proof['denominator_bits']
    require(proof['N']==[expected]*64 and proof['R']==[0]*64 and proof['delivered']=='7f7f'*64,'maximum rows')
    return dict(finite_words=65280,halfway_points=2*0x7f7f,grid_probes_per_mode=len(gaps),
                max_rows=32772,max_shape_exact_numerator=True)


def rejects(t):
    _,q,k,v,_=next(st.cases())
    neg=[]
    for i in range(3):
        arrays=[q.copy(),k.copy(),v.copy()]
        arrays[i].flat[0]=[0x7f80,0x7fc1,0xff80][i]
        neg.append(tuple(arrays))
    neg.extend(((q[:-1],k,v),(q,k[:,:63],v),(q,k,v[:1]),(q.astype(np.float32),k,v),(q,k[:0],v[:0])))
    for a,b,c in neg:
        try:Sealed(b,c).evaluate(a,t)
        except ValueError:pass
        else:raise AssertionError('invalid BF16 packet accepted')
    _,q,k,v,_=next(x for x in st.cases() if x[0]=='ten_percent_equal')
    kv=Sealed(k,v)
    proof=kv.evaluate(q,t)
    def bound(record,q,k,v):
        return record==Sealed(k,v).evaluate(q,t)
    require(bound(proof,q,k,v) and proof['slack']==0,'equality control')
    for bad in (dict(proof,delivered='0000'*64),{k:v for k,v in proof.items() if k!='R'},
                dict(proof,denom=list(map(lambda x:x+1,proof['denom'])))):
        require(not bound(bad,q,k,v),'unbound proof')
    v[0,0]=0x0003
    require(not bound(proof,q,k,v) and proof==kv.evaluate(q,t),'packet identity')
    return dict(input_rejected=len(neg),changed_word_rejected=True,missing_proof_rejected=True,
                changed_denominator_rejected=True,wrong_packet_rejected=True,sealed_copy_unchanged=True)


def reordering(t):
    _,qq,k,v=st.block(2)
    rng=np.random.Generator(np.random.PCG64(7011315))
    order=rng.permutation(len(k))
    perm=rng.permutation(64)
    mask=(rng.integers(0,2,size=64,dtype=np.uint16)<<15)
    original=Sealed(k,v);shuffled=Sealed(k[order],v[order])
    signed=Sealed(k,v[:,perm]^mask)
    for q in qq:
        a=original.evaluate(q,t);b=shuffled.evaluate(q,t);c=signed.evaluate(q,t)
        require(a['identity']!=b['identity'] and
                {k:x for k,x in a.items() if k!='identity'}=={k:y for k,y in b.items() if k!='identity'},'row permutation')
        av=[word_value(int(a['trial'][i:i+4],16)) for i in range(0,256,4)]
        cv=[word_value(int(c['trial'][i:i+4],16)) for i in range(0,256,4)]
        require(c['result']==a['result']=='PASS' and c['slack']==a['slack'] and
                cv==[(-1 if m else 1)*av[j] for j,m in zip(perm,mask)],'signed permutation')
    return dict(cancellation_row_shuffles=len(qq),signed_value_permutations=len(qq))


def check(name,q,k,v,expected,tables,lookup,large=False):
    ref=oracle.reference(q,k,v,lookup)
    data={}
    # Compare scores and every bound, separately from the final error check.
    kv=Sealed(k,v)
    _,qo,qw,_=packet(q,(64,))
    g,zero,scores,path=kv.scores(q,qo,qw)
    shift=kv.ko+qo if path=='i64' else 0
    require([int(x)<<shift for x in scores]==ref['scores'],'exact logits')
    for table in tables:
        lo,hi=table.endpoints(g,zero)
        for i,s in enumerate(ref['scores']):
            icheck(lo[i],hi[i],*ref['weights'][s])
        p=kv.evaluate(q,table)
        if expected:require(p['result']==expected,name+' expected status')
        a=p
        while a:
            require(oracle.contained(ref,a),'enclosure '+name)
            a=a.get('prior_attempt')
        result=oracle.verdict(ref,p['trial'])
        if p['result']=='PASS':
            require(p['delivered']==p['trial'] and result['status']=='PASS','false delivery '+name)
        else:require(p['delivered'] is None,'HOLD cannot deliver')
        if name=='ten_percent_equal':require(result['at_boundary'] and p['slack']==0,'boundary')
        if name=='ties_across_bins':require(p['trial'][:12]=='3f803f820080','tie words')
        if name=='resolution_retry':require('prior_attempt' in p,'retry')
        if name=='two_group_cancellation':require(p['stage']=='equal_scores','group charge')
        data[table.mode]=dict(result=p['result'],trial_bf16=p['trial'],reference=result,
            attempts=1+int('prior_attempt' in p)+int('prior_attempt' in p.get('prior_attempt',{})),
            denominator_bits=p['denominator_bits'],stage=p['stage'],tails=p['tail'],proof_sha256=digest(p))
    if large:
        un=Dense(k,v).evaluate(q)
        require(un['identity']==p['identity'],'packet parity')
        data['dense']=dict(trial_bf16=un['trial'],reference=oracle.verdict(ref,un['trial']),result='UNCHECKED')
        baseline=Sealed(k,v,full=True).evaluate(q,tables[0])
        require(oracle.contained(ref,baseline),'fixed 31-bit proof')
        result=oracle.verdict(ref,baseline['trial'])
        require(baseline['result']==expected and (expected=='HOLD' or result['status']=='PASS'),'fixed 31-bit release')
        data['full']=dict(trial_bf16=baseline['trial'],reference=result,result=baseline['result'],proof_sha256=digest(baseline))
    return dict(id=name,input_words_sha256=p['identity'],rows=len(k),arithmetic=path,
                reference_sha256=digest({k:v for k,v in ref.items() if k in ('Nlo','Nhi','Dlo','Dhi')}),methods=data)


def fixtures():
    for a in st.cases():yield (*a,False)
    for a in st.fuzz():yield (*a,False)
    for j in range(6):
        name,qq,k,v=st.block(j) if j<5 else st.tail()
        for i,q in enumerate(qq):yield (name+'_'+str(i),q,k,v,'PASS' if j<5 else 'HOLD',True)


def run():
    from collections import Counter
    t=[Tables(mode) for mode in ('chunks','bits')]
    lookup=oracle.scalar_table()
    controls=dict(arithmetic=exact_checks(t,lookup),negative=rejects(t[0]),reorder=reordering(t[0]))
    data=[check(*x[:5],t,lookup,x[5]) for x in fixtures()]
    summary={}
    for mode in ('chunks','bits','full','dense'):
        rows=[r['methods'][mode] for r in data if mode in r['methods']]
        summary[mode]=dict(calls=len(rows),decisions=dict(Counter(x['result'] for x in rows)),
            trial_truth=dict(Counter(x['reference']['status'] for x in rows)))
    return dict(controls=controls,summary=summary,source='synthetic, one CPU, exact scale 1',records=data)


if __name__=='__main__':
    args=sys.argv[1:]
    if not args:r=run()
    elif len(args) in (2,3) and args[0]=='--witness':
        name,q,k,v,_,_=next(x for x in fixtures() if x[0]==args[1])
        mode=args[2] if len(args)==3 else 'chunks'
        r=Sealed(k,v,full=mode=='full').evaluate(q,Tables('chunks' if mode=='full' else mode))
    else:raise SystemExit('qualify.py [--witness id [chunks|bits|full]]')
    print(json.dumps(r,sort_keys=True,indent=2))
