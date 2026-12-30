"""Independent exact replay of weighted Lantern proposals. No receiver or search imports."""
from pathlib import Path
from types import SimpleNamespace as Bag
from collections import Counter,defaultdict
import sys,random,json,math,struct,argparse,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'anglecheck'))
import audit as review
from audit import a,need,ss,dot,up
from audit import desc,sha,seal,encode,words,rn,S,E,mv
from latent import rows,queries

SEEDS={
    'repair':'4001baae65b257b52271f6c889face1a328ef8fa2baeee9337dace7ba62f4a89',
    'challenge':'a8e4dd81a137f0824d1ab75e5e867a87f9200dc2bf030d693ea02a8c7c9dfad1'}
PRIOR='a233edc3adfdb233a59ee6e3874928fb970ae79a390cb88ead81fa4c3cea3cc5'
LOCKS={
    'repair0':'b4e99d65209d628b5c62bcb2d52ba5aa7eeba57ffe253c00b4005c1ab351c4b3',
    'repair4':'eca52f4da1b577530cdfa920c704ac882bf94af59572688106d9ffdb6ee38b21',
    'test0':'42dbc00cf3705dd55ffc879fb11bd622ca367acc5138073211065e5afcf65c3d',
    'test4':'ef5f5f8395e5536fb1a29f63689e0137663ecd0ca3df6310377b0e5da4f962f2',
}

def panels(root,scope):
    filename='confirm/streams.json' if scope=='repair' else 'weighted/challenge.json'
    raw=(root/filename).read_bytes()
    need(sha(raw)==SEEDS[scope],'recipe digest')
    seen=set()
    for spec in json.loads(raw):
        if scope=='repair':
            if spec['kind']!='imbalanced':continue
            n,seed=spec['n'],spec['row_seed']
            off,perm=spec['offset'],spec['shuffle']
            m,alt=[2]+[1]*(n-1),False
        else:
            n,seed=spec['rows'],spec['seed']
            off,perm=spec['query'],spec['permutation']
            m,alt=spec['masses'],spec['transfer']
        need(seed not in seen and n in (128,512) and len(m)==n and
             all(type(v)==int and v>0 for v in m) and sum(m)<=1024,'input domain')
        seen.add(seed)
        table=[(*r,m[i]) for i,r in enumerate(rows(2,seed,alt)[:n])]
        for label in ('original','permuted'):
            if label=='permuted':random.Random(perm).shuffle(table)
            prefix=(label,seed,n)
            yield spec['kind'],prefix,list(table),list(queries(prefix,off))
    need(len(seen)==(4 if scope=='repair' else 24),'seed count')

def projection_gram(R,d,beta):
    """Construct the Gram from projected rows instead of a rank-one downdate."""
    M=[dot(d,c) for c in zip(*R)]
    T=[[beta*x-yi*v for x,v in zip(row,M)] for yi,row in zip(d,R)]
    cols=list(zip(*T))
    need(all(dot(d,c)==0 for c in cols),'unremoved direction')
    need(max(ss(c) for c in cols)<1<<87,'projected product lanes')
    packed=[a.packet(row,88) for row in T]
    G=[]
    for col in cols:
        nums=a.unpack(dot(packed,col),88)
        need(all(x%beta==0 for x in nums),'Gram integrality')
        G.append([x//beta for x in nums])
    return M,G,T

def prepare(s,bits,enabled):
    v,m,n=s.v,s.m,s.n
    pairs=review.old_match(v,[1]*len(v))
    need(len(pairs)*2==len(v) and bits in (0,4),'partition')
    deltas=[];codes=bytearray();symbols=[]
    H=[];R=[]
    lut=review.levels(4)
    d=[(m[i]-m[j]) if enabled else 0 for i,j in pairs]
    beta=ss(d) or 1
    for i,j in pairs:
        delta=[x+y for x,y in zip(v[i],v[j])]
        need(ss(delta)<=1,'unit symbol')
        symbols.append(sum(k+1+64*(val<0) for k,val in enumerate(delta) if val))
        deltas.append(delta)
        if bits:
            entry,center=zip(*(lut[x+16] for x in v[i]))
            codes.extend(bytes(entry[t]+16*entry[t+1] for t in range(0,64,2)))
        else:center=delta
        H.append(center)
        R.append([2*x-y for x,y in zip(v[i],center)])
    codes.extend(symbols)
    M,G,T=projection_gram(R,d,beta)
    L=review.upper(G)
    # Reconstruct M from only the retained total, pair sums, masses and codes.
    if enabled:
        M2=[2*u for u in s.U]
        for (_,j),w,delta,h in zip(pairs,d,deltas,H):
            M2=[a0-2*m[j]*t-w*b for a0,t,b in zip(M2,delta,h)]
        need(M2==M,'total unavailable')
    else:need(not any(M),'ablation is not centered')
    # Impute both endpoints using the known component along d. The retained
    # representation permits this algebra without the unknown error rows.
    endpoints=[None]*len(m)
    for (i,j),y,h,delta in zip(pairs,d,H,deltas):
        endpoints[i]=[beta*t+y*mu for t,mu in zip(h,M)]
        endpoints[j]=[2*beta*b-z for b,z in zip(delta,endpoints[i])]
    unit=2*beta
    for (i,j),Ti in zip(pairs,T):
        need(all((unit*x-y)==t for x,y,t in zip(v[i],endpoints[i],Ti)) and
             all((unit*x-y)==-t for x,y,t in zip(v[j],endpoints[j],Ti)),'imputation')
    ctrl=[n,len(m),len(pairs),0,1,bits,unit,s.L0,0,0,1,L]
    state=dict((k,s.meta['ordered_components'][k]) for k in ('D64','histogram'))
    lower=[z for i,r in enumerate(G) for z in r[:i+1]]
    width=next(w for w in (2,4,8) if max(map(abs,lower))<2**(8*w-1))
    state.update(pairs=desc(b''.join(struct.pack('<HH',i,j) for i,j in pairs)),
                 control=desc(struct.pack('<12q64i',*ctrl,*s.U)),coded=desc(codes),
                 residual_matrix=desc(b''.join(a.signed(t,width) for t in lower)))
    name=('weighted' if enabled else 'ablation')+str(bits)
    meta=dict(bits=bits,arm=name,entries=len(pairs) if bits else 0,gram_width=width,
              imbalance_norm2=ss(d),nonzero_imbalances=sum(t!=0 for t in d),
              matrix_count=1,multiplicity=n,paired=True,physical_rows=len(v),units=unit,
              ordered_components=state,seal=seal([name,200,width,state]),
              serialized_bytes=sum(desc_[0] for desc_ in state.values()))
    return Bag(pairs=pairs,beta=beta,d=d,G=G,L=L,meta=meta,size=len(codes),
               packed=[a.packet(row,224) for row in endpoints],maxend=max(abs(z) for row in endpoints for z in row),
               err=[a.packet(row,224) for row in R])

def initial(x):
    s=x.st
    bias,A=review.energy(x.R,s.m,s.n)
    center=[s.n*y+bias*t for y,t in zip(x.N,s.U)]
    return Bag(center=center,rad=up(A*s.L0),unit=1)

def fit(x,g,idx,co):
    s=x.st
    n=s.n
    beta=g.beta
    r,Vf=x.fitted(idx,co)
    wr=[w*t for w,t in zip(s.m,r)]
    c=[wr[i]-wr[j] for i,j in g.pairs]
    alpha=dot(g.d,c)
    t=[beta*z-alpha*y for y,z in zip(g.d,c)]
    Q,rem=divmod(n*n*ss(t),beta)
    need(rem==0 and Q==n*n*(beta*ss(c)-alpha**2) and dot(t,g.d)==0,'projected energy')
    need(max(g.maxend*sum(map(abs,wr)),33*sum(map(abs,t)))<1<<223,'contraction lane')
    imputed=a.unpack(dot(g.packed,wr),224)
    center=[n*(2*beta*v+h) for v,h in zip(Vf,imputed)]
    # Cross-check by a separate raw contraction and the projected error.
    true=a.unpack(dot(s.w,x.P),128)
    J=[n*h for h in a.unpack(dot(g.err,t),224)]
    need(all(u+j==2*n*beta*v for u,j,v in zip(center,J,true)),'center identity')
    need(ss(J)<=Q*g.L,'projection radius')
    return Bag(center=center,unit=2*beta,rad=up(Q*g.L),Q=Q,J=J)

def guard(x,g,f,z,p):
    """Check the norm and concentration of the already rounded answer."""
    s=x.st;n=s.n;d=f.unit
    k=S*(p*p-1)
    C=16*n*p*p
    need(p in (10,200) and len(z)==len(f.center)==64 and d>0 and x.D>n*E,'scale')
    B=[k*v-C*d*x.D*y for v,y in zip(f.center,z)]
    b=ss(B)
    A=16*n*p*d
    common=d*n*E*up(ss(k*t-C*y for t,y in zip(s.U,z)))
    centered=k*d*up(s.L0*(n*E)**2)
    lo=math.isqrt(ss(z)*(A*(x.D-n*E))**2)-common-centered
    hi=up(ss(z)*(A*(x.D+n*E))**2)+common+centered
    R=k*f.rad
    if up(b)+R<=lo:return 'PASS',0,'radius'
    if p==10 and up(b)>hi+R:return 'MISS',0,'radius'
    if d==1 or (p==200 and lo<0):return 'HOLD',0,None
    u=mv(g.G,B)
    h,h2=dot(B,u),ss(u)
    need(0<=h<=g.L*b and 0<=h2<=g.L*h and h*h<=b*h2,'moment inequalities')
    need(dot(f.J,B)**2<=f.Q*h,'actual directional support')
    shift=k*up(f.Q*h)
    if lo>=0 and b+2*shift+R**2<=lo**2:return 'PASS',1,'direction'
    if p==10 and b>shift and (b-shift)**2>b*hi**2:return 'MISS',1,'direction'
    c=k*up(f.Q)
    if lo>=0:
        upper=min(review.rational(b,c,g.L,h,h2))
        need(ss(t+k*y for t,y in zip(B,f.J))<=upper,'rational support')
        if upper<=lo**2:return 'PASS',2,'rational'
    if p==10 and review.reject(B,g.G,u,b,c,g.L,h,h2,hi):return 'MISS',2,'dual'
    return 'HOLD',2,None


LOCKS.update(unc0='25a8b43919242872a49a06ce080d6808195185b6da89c72b85ea3472d417dc12',
             unc4='5ceef1a34fbe674dbba5a0f700638fbed872a0dd928a97d1c3996337f6b9734a')

def recover(db,x,g,u,d,pre):
    uid=seal([g.meta['seal'],x.key,u,d,x.qm,x.D,x.old])
    steps=review.readproof(db.witness,uid,True,256)
    need(min(x.ticks)<max(x.ticks),'constant score outside these panels')
    need(not steps or pre!='PASS','unused proposal')
    data=dict(key=x.key,id=uid,seal=g.meta['seal'],old_hex=x.old,original=pre,initial=pre,
              code_bytes=g.size if pre!='PASS' else 0,direction_attempts=0,direction_shortcut=0,
              rational_shortcut=0,terms=len(steps[-1][0]) if steps else 0,rungs=len(steps),
              attempted=sum(len(idxs) for idxs,_ in steps),method='HOLD',hex=None)
    z=None;route='refused'
    if pre=='PASS':z=x.Z
    else:
        for i,(idx,co) in enumerate([([],[])]+steps):
            need(z is None,'unnecessary proposals')
            f=fit(x,g,idx,co)
            if data['original']=='HOLD':
                data['original']=guard(x,g,f,x.Z,10)[0]
            if i==0:data['initial']=data['original']
            if data['original']=='PASS':
                z=x.Z
            if data['original']=='MISS':
                for tweak in (0,1):
                    divisor=16*40000*x.st.n*x.D*f.unit
                    candidate=tuple(rn((40000-tweak)*t,divisor) for t in f.center)
                    status,stage,method=guard(x,g,f,candidate,200)
                    data['direction_attempts']+=int(stage>0)
                    if status!='PASS':continue
                    need(candidate!=x.Z and guard(x,g,f,candidate,10)[0]=='PASS','primary cross-check')
                    z=candidate
                    route=method
                    data['method']='tilt' if tweak else 'mean'
                    if stage:data[route+'_shortcut']+=1
                    break
    if z==x.Z:route=data['method']='old'
    if z is not None:data['hex']=words(z)
    return data,z,route,steps

def consume(db,x,g,u,d,pre,box,old,kind,prior):
    doc,z,route,steps=recover(db,x,g,u,d,pre)
    state,lo,hi=old
    need(state in ('PASS','MISS') and doc['original'] in ('HOLD',state),'incorrect old assertion')
    if z is None:
        a0=b0=None
        need(doc['method']=='HOLD','undocumented refusal')
    elif z==x.Z:
        a0,b0=lo,hi
        need(doc['original']==state=='PASS','inaccurate retention')
    else:
        need(doc['original']==state=='MISS','incorrect replacement')
        output,a0,b0=box.check(z,200)
        need(output=='PASS','incorrect 1/200 result')
    a.same(doc,db.records.popleft())
    uid=doc['id']
    need(uid not in db.uids,'repeated query identity')
    db.uids.add(uid)
    tag=x.key[1:]
    signature=seal([u,d,steps,route,old,a0,b0,{k:v for k,v in doc.items() if k not in ('id','key')}])
    db.digest.update(encode([x.key,uid,signature])+b'\n')
    db.stats['physical_records']+=1
    db.stats['physical_trials_excluding_base']+=int(pre!='PASS')+len(steps)
    db.stats['physical_changed']+=int(z is not None and z!=x.Z)
    if x.key[0]=='permuted':
        need(db.pairs.pop(tag,None)==signature,'permutation disagreement')
        return
    need(tag not in db.pairs and tag not in db.changes,'repeated logical key')
    db.pairs[tag]=signature
    db.changes[tag]=(doc['hex'],b0,doc['terms'],doc['attempted'],kind)
    s=db.stats
    s['distinct']+=1
    s['accurate_old']+=int(state=='PASS')
    s['retained']+=int(z==x.Z)
    s['refused']+=int(z is None)
    s['refused_accurate']+=int(z is None and state=='PASS')
    s['changed']+=int(z is not None and z!=x.Z)
    s['terms']+=doc['terms']
    s['peak_support']=max(s['peak_support'],doc['terms'])
    s['cumulative_attempted']+=doc['attempted']
    db.paths[route]+=1
    db.routes[doc['method']]+=1
    split=db.split[kind]
    split[route]+=1
    split['terms']+=doc['terms']
    split['peak']=max(split['peak'],doc['terms'])
    if z is not None and z!=x.Z:
        if db.peak[0]<b0:db.peak=(b0,tag)
    if prior:
        ref=prior[x.key]
        need(ref['old_hex']==x.old,'incorrect prior alignment')
        s['previously_refused']+=int(ref['hex'] is None)
        s['previously_answered_now_refused']+=int(ref['hex'] is not None and z is None)
        s['prior_delivery_changed']+=int(ref['hex'] is not None and ref['hex']!=doc['hex'])
        if ref['hex'] is None:
            s['recovered_accurate']+=int(z==x.Z)
            s['recovered_miss']+=int(z is not None and z!=x.Z)

def result(db):
    expect=576 if db.mode.startswith('repair') else 3456
    need(not db.states and not db.records and not db.witness and not db.pairs,'trailing records')
    need(db.stats['physical_records']==len(db.uids)==2*db.stats['distinct']==expect,'record count')
    return dict(counts=dict(db.stats),routes=dict(db.paths),methods=dict(db.routes),
                by_kind=dict(db.split),peak_replacement_ppq_and_key=db.peak,
                decision_lock_sha256=LOCKS[db.mode],record_digest=db.digest.hexdigest())

def contrast(projected,ablation):
    p,q=projected.changes,ablation.changes
    need(p.keys()==q.keys(),'comparison domain')
    stats=Counter()
    for t in p:
        w,x=p[t],q[t]
        if w[0] is None or x[0] is None:
            stats['projected_only' if w[0] and not x[0] else 'ablation_only' if x[0] and not w[0] else 'both_refuse']+=1
            continue
        stats['different_words']+=int(w[0]!=x[0])
        for i,name in enumerate(('error','terms','attempted'),1):
            key='lower' if w[i]<x[i] else 'higher' if w[i]>x[i] else 'same'
            if i==1 and w[0]!=x[0] and abs(w[i]-x[i])<2:key='unresolved'
            stats['projected_'+name+'_'+key]+=1
    return dict(stats)

def run(args,scope):
    panel=args.root/'weighted'
    names=('repair0','repair4') if scope=='repair' else ('test0','test4','unc0','unc4')
    books=[]
    for name in names:
        path=panel/name
        need(sha((path/'decision_lock.json').read_bytes())==LOCKS[name],'decision lock pin')
        books.append(review.open_set(path,name))
    prior={}
    if scope=='repair':
        raw=(args.root/'confirm/new/decisions.jsonl').read_bytes()
        need(sha(raw)==PRIOR,'prior comparison pin')
        prior={tuple(r['key']):r for r in map(json.loads,raw.splitlines())}
        need(len(prior)==4608,'prior population')
    poly={(c['radius'],c['degree']):c['coefficients_Q32'] for c in json.loads(
        a.pin(args.sources/'v22/poly.json','poly.json'))['polynomials']}
    for kind,prefix,table,qs in panels(args.root,scope):
        if args.verbose:print(kind,prefix,file=sys.stderr,flush=True)
        canon=sorted(table,key=lambda r:(r[2],r[:2],r[3]))
        if prefix[0]=='original':
            original=canon
            s=a.Stream(prefix,table,poly)
            for db in books:
                db.g=prepare(s,int(db.mode[-1]),not db.mode.startswith('unc'))
                db.stats['max_unit']=max(db.stats['max_unit'],db.g.meta['units'])
                db.stats['max_gram_width']=max(db.stats['max_gram_width'],db.g.meta['gram_width'])
        else:need(canon==original,'input multiset changed after permutation')
        for db in books:
            a.same(dict(db.g.meta,key=prefix),db.states.popleft())
        for key,u,d in qs:
            x=s.query(key,u,d)
            pre=guard(x,None,initial(x),x.Z,10)[0]
            box=a.DenseBox(x)
            old=box.check(x.Z,10)
            for db in books:
                try:consume(db,x,db.g,u,d,pre,box,old,kind,prior)
                except Exception as err:raise ValueError((db.mode,key)) from err
        if prefix[0]=='permuted':s.polyvalue.cache_clear()
    out=dict(seed_sha256=SEEDS[scope],arms={db.mode:result(db) for db in books})
    if scope=='challenge':
        out['projection_comparison']={name:contrast(lhs,rhs) for name,lhs,rhs in
                [('sum',books[0],books[2]),('half',books[1],books[3])]}
    else:out['prior_decisions_sha256']=PRIOR
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('sources',nargs='?',type=Path,default=ROOT/'sources')
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--scope',choices=['repair','challenge','all'],default='all')
    parser.add_argument('--verbose',action='store_true')
    args=parser.parse_args()
    study=['repair','challenge'] if args.scope=='all' else [args.scope]
    doc={k:run(args,k) for k in study}
    doc['poly_sha256']=a.PINS['poly.json']
    print(json.dumps(doc,sort_keys=True,indent=2))

