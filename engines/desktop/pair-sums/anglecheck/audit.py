"""Independent CPU replay of two post hoc p=200 guards. No search or decisions imported."""
import argparse, collections, gzip, hashlib, itertools, json, math, random, struct, sys
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace as Bag

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'crosscheck'))
import recheck as a
from recheck import need, dot, ss, up, ceilroots, mv, desc, sha, encode, seal, S, E, rn, words
from latent import rows, queries, FAMILIES

PINS={
 'angular':('ac72988c34a4e4b60b8af556d41f3ed5588fd8da544576c728c50c62654421d2',
 'e05d575c6f89980d0e660ab19e1c4ab06973d748edefc077b738037a8a40b40f',
 'f525005d552f2714471fa188f581d0cddb2cc901fd9c87f4fa8a6519240b7e71'),
 'precision200':('06613288837149c59700f588ea201e0e206374240c6ec94e4dbbc09e66256c29',
 '294f9327989f1eddf16df81b94f61a668dc64efbaf852655b0ca102c0bf67440',
 'b0425a53ae91b8d55e15d1991419c76f459f8f445e9be693ca3bce377667ae3d')}
LADDER=(4,12,32,64,96,128,160,192,224,256)
old_match=a.match
def possible_pairs(v,m):
    # A single odd multiplicity group forces the ordinary fallback.
    return [] if any(n%2 for n in collections.Counter(m).values()) else old_match(v,m)
# Extend the earlier read-only verifier in process memory for imbalanced fixtures.
a.match=possible_pairs

def levels(b):
    out=[]
    for j in range(1<<b):
        count=(32>>b)+(j==1<<(b-1))
        lo=len(out)-16
        out.extend([(j,2*lo+count-1)]*count)
    need(len(out)==33,'alphabet')
    return out

def upper(g):
    cap=a.spectral_cap(g)
    a.positive_upper(g,cap)
    return cap

def geometry(st):
    n,m,v=st.n,st.m,st.v
    paired=st.paired
    pairs=possible_pairs(v,m)
    if pairs:
        dif=[[x-y for x,y in zip(v[i],v[j])] for i,j in pairs]
        D=a.gram(dif,[m[i] for i,j in pairs],n)
        T=[[2*x-y for x,y in zip(g,d)] for g,d in zip(st.G0,D)]
        ld,lt=upper(D),upper(T)
    else:ld=lt=0
    switch=ld>0 and 100*lt<=ld
    need(not paired or (switch and pairs==st.pairs),'pair eligibility')
    b=4 if paired else 3
    lut=levels(b)
    centers=[None]*len(v)
    data=bytearray()
    groups=collections.defaultdict(list)
    entries=[i for i,j in pairs] if paired else list(range(len(v)))
    for i in entries:
        packed,H=zip(*(lut[x+16] for x in v[i]))
        data.extend(sum(t<<(k*b) for k,t in enumerate(packed)).to_bytes(8*b,'little'))
        centers[i]=H
    if paired:
        for i,j in pairs:
            delta=[x+y for x,y in zip(v[i],v[j])]
            need(m[i]==m[j] and ss(delta)<=1,'bad pair')
            data.append(sum(k+1+64*(x<0) for k,x in enumerate(delta) if x))
            # Reconstruct both endpoints independently of the packed adjustment.
            centers[j]=[2*x-y for x,y in zip(delta,centers[i])]
            groups[m[i]].append((i,j))
    R=[[2*x-z for x,z in zip(row,h)] for row,h in zip(v,centers,strict=True)]
    need(max(abs(x) for row in R for x in row)<=32>>b,'half center')
    subset=[groups[k] for k in sorted(groups)]
    if paired:
        need(all(all(x+y==0 for x,y in zip(R[i],R[j])) for i,j in pairs),'residual antisymmetry')
        G=[a.gram([R[i] for i,j in cells],[1]*len(cells),1) for cells in subset]
    else:
        mu=[dot(m,t) for t in zip(*R)]
        G=[[[z-x*y for y,z in zip(mu,row)] for x,row in zip(mu,a.gram(R,m,n))]]
    caps=list(map(upper,G))
    cross={}
    for i,j in itertools.combinations(range(len(G)),2):
        tr=sum(dot(x,y) for x,y in zip(G[i],G[j]))
        need(tr>=0,'negative squared coupling')
        cross[i,j]=min(tr,caps[i]*caps[j])
    sc=[n,len(m),len(pairs),int(switch),int(paired),b,2,st.L0,lt,ld,len(G),*caps,*cross.values()]
    ctrl=struct.pack('<'+'q'*len(sc)+'64i',*sc,*st.U)
    pf=b''.join(struct.pack('<HH',i,j) for i,j in pairs)
    mats=b''.join(a.signed(z,2 if paired else 4) for g in G for i,row in enumerate(g) for z in row[:i+1])
    comps={k:st.meta['ordered_components'][k] for k in ('D64','histogram')}
    comps.update(coded=desc(data),pairs=desc(pf),control=desc(ctrl),residual_matrix=desc(mats))
    meta=dict(key=st.key,bits=b,entries=len(entries),matrix_count=len(G),multiplicity=n,
              ordered_components=comps,paired=paired,physical_rows=len(v),units=2)
    return Bag(pairs=pairs,lt=lt,ld=ld,groups=subset,caps=caps,cross=cross,G=G,
               H=[a.packet(c,168) for c in centers],bytes=len(data),meta=meta,
               base=seal(['precision',comps]))

def bind(geo,arm):
    tag=['angular',200,geo.base] if arm=='angular' else ['precision200',geo.base,200]
    return dict(geo.meta,arm=arm,seal=seal(tag))

def energy(r,m,n):
    bias=dot(r,m)
    value=n*sum(c*y*y for y,c in zip(r,m,strict=True))-bias*bias
    need(value>=0,'centered energy')
    return bias,value

def base(x,g):
    s=x.st
    a0,A=energy(x.R,s.m,s.n)
    center=[s.n*t+a0*u for t,u in zip(x.N,s.U)]
    radius=up(A*s.L0)
    if g.pairs and A:
        dd=s.n*sum(s.m[i]*(x.R[i]-x.R[j])**2 for i,j in g.pairs)
        pp=2*A-dd
        need(pp>=0,'symmetric component')
        budget=min(g.ld+g.lt,2*s.L0)
        lower,upper=max(0,budget-g.ld),min(g.lt,budget)
        point=F(pp*budget,2*A)
        if lower<=point<=upper:val=up(2*A*budget)
        else:
            endpoint=max(lower,min(upper,point))
            val=up(pp*endpoint)+up(dd*(budget-endpoint))
        radius=min(radius,(val+1)//2)
    return Bag(hat=center,rad=radius,units=1,Q=[])

def mixed(Q,caps,cross):
    need(len(Q)==len(caps)>0 and set(cross)==set(itertools.combinations(range(len(Q)),2)),'incomplete blocks')
    return up(dot(Q,caps)+2*sum(up(Q[i]*Q[j]*v) for (i,j),v in cross.items()))

def fit(x,g,idx,co):
    s=x.st
    n,m=s.n,s.m
    r,Vf=x.fitted(idx,co)
    a0,A=energy(r,m,n)
    centered=[w*(n*y-a0) for w,y in zip(m,r)]
    need(sum(centered)==0 and 36*sum(map(abs,centered))<1<<167,'centering')
    correction=a.unpack(dot(centered,g.H),168)
    center=[2*(n*y+a0*u)+v for y,u,v in zip(Vf,s.U,correction)]
    if s.paired:
        Q=[sum((centered[i]-centered[j])**2 for i,j in group) for group in g.groups]
    else:Q=[A]
    radius=mixed(Q,g.caps,g.cross)
    # Audit with the exact raw polynomial contraction. The decision only uses the cap.
    truth=a.unpack(dot(s.w,x.P),128)
    residual=[2*n*t-h for t,h in zip(truth,center)]
    need(ss(residual)<=radius**2,'actual polynomial residual outside bound')
    return Bag(hat=center,rad=radius,units=2,Q=Q,residual=residual)

def parameters(x,f,z,p):
    s=x.st
    n,d=s.n,f.units
    K=S*(p*p-1)
    scale=16*p*p*n
    ne=n*E
    need(d in (1,2) and x.D>ne and p in (10,200) and len(z)==64,'guard domain')
    B=[K*y-scale*d*x.D*t for y,t in zip(f.hat,z,strict=True)]
    common=d*ne*up(ss(K*u-scale*t for u,t in zip(s.U,z,strict=True)))
    tail=K*d*up(ne*ne*s.L0)
    factor=(16*n*d*p)**2*ss(z)
    low=math.isqrt(factor*(x.D-ne)**2)-common-tail
    high=up(factor*(x.D+ne)**2)+common+tail
    return B,ss(B),low,high,K

def rational(b,c,L,h,h2):
    yield b+c*c*L+2*c*up(h)
    if not h or not c:return
    shift=up(h)
    for _ in range(3):
        tau=L+F(shift,c)
        yield b+c*c*tau+h/tau+h2/(tau*(tau-L))
        shift=ceilroots((h2+(L*h-h2)*((tau-L)/tau)**2)/L)

def reject(B,G,u,b,c,L,h,h2,high):
    if a.strict_sum(b,c*c*h,b*high**2):return True
    if not c or not h:return False
    for shift in (0,up(h)):
        scale=L*c+shift
        d=[scale*t-c*y for t,y in zip(B,u)]
        q=dot(d,mv(G,d))
        cap=scale**2*h-2*scale*c*h2+c*c*L*h2
        need(0<=q<=cap,'dual direction')
        if a.strict_sum(dot(B,d),c*c*cap,ss(d)*high**2):return True
    return False

def guard(x,g,f,z,p,directional=True):
    B,b,lo,hi,k=parameters(x,f,z,p)
    radius=k*f.rad
    if lo>=up(b)+radius:return 'PASS',0,'radius'
    if p==10 and up(b)>hi+radius:return 'MISS',0,'radius'
    if not directional or not f.Q or (p==200 and lo<0):return 'HOLD',0,None
    need(len(f.Q)==len(g.G)==len(g.caps)>0,'matrix count')
    H=0
    for q,G,L in zip(f.Q,g.G,g.caps,strict=True):
        u=mv(G,B)
        h,h2=dot(B,u),ss(u)
        need(0<=h<=L*b and 0<=h2<=L*h and h*h<=b*h2,'moments')
        H+=k*up(q*h)
    need(k*abs(dot(B,f.residual))<=H,'actual directional residual outside bound')
    if lo>=0 and b+2*H+radius**2<=lo**2:return 'PASS',1,'direction'
    if p==10 and b>H and (b-H)**2>b*hi**2:return 'MISS',1,'direction'
    if len(f.Q)>1:return 'HOLD',1,None
    c=k*up(f.Q[0])
    if lo>=0:
        limit=min(rational(b,c,L,h,h2))
        need(ss(t+k*y for t,y in zip(B,f.residual))<=limit,'actual ellipsoid support')
        if limit<=lo**2:return 'PASS',2,'rational'
    if p==10 and reject(B,G,u,b,c,L,h,h2,hi):return 'MISS',2,'dual'
    return 'HOLD',2,None

def valid(ids,co):
    need(type(ids)==list and type(co)==list and len(ids)==len(co)<=256 and
        all(type(i)==int and 0<=i<a.NC for i in ids) and len(ids)==len(set(ids)) and
        all(type(c)==int and abs(c)<1<<62 for c in co),'support domain')

def readproof(witness,uid,angular,limit):
    if not witness or json.loads(witness[0])[0]!=uid:
        need(not angular,'missing angular binding')
        return []
    raw=witness.popleft()
    packet=json.loads(raw)
    a.same(packet,raw)
    if angular:
        _,idx,hist=packet
        need(type(idx)==type(hist)==list,'bad list')
        ladder=[]
        prev=0
        for k,v in hist:
            need(type(k)==int and prev<k<=len(idx) and len(v)==k,'bad prefix')
            valid(idx[:k],v)
            ladder.append((idx[:k],v))
            prev=k
        need(prev==len(idx),'trailing ids')
        return ladder
    _,hist=packet
    need(type(hist)==list and hist,'ladder')
    slots=sorted(set(min(limit,n) for n in LADDER))
    prev=[]
    ladder=[]
    for t,(r,idx,co) in enumerate(hist):
        valid(idx,co)
        need(type(r)==int and t<len(slots) and r==slots[t] and idx[:len(prev)]==prev and len(idx)<=r,'bad rung')
        need(len(idx)==r or t==len(hist)-1,'trailing short prefix')
        ladder.append((idx,co))
        prev=idx
    return ladder

def reconstruct(x,g,meta,u,d,witness):
    arm=meta['arm']
    angular=arm=='angular'
    uid=seal([meta['seal'],x.key,u,d,x.qm,x.D,x.old])
    steps=readproof(witness,uid,angular,meta['entries'])
    need(min(x.ticks)<max(x.ticks) and not (g.groups and all(x.ticks[i]==x.ticks[j] for i,j in g.pairs)),
         'exact-group input outside this audit')
    pre=guard(x,g,base(x,g),x.Z,10,False)[0]
    data=dict(key=x.key,id=uid,seal=meta['seal'],old_hex=x.old,method='HOLD',original=pre,initial=pre,
        hex=None,rungs=len(steps),attempted=sum(len(v) for i,v in steps),terms=len(steps[-1][0]) if steps else 0,
        code_bytes=g.bytes if pre!='PASS' else 0)
    if angular:
        data.update(direction_attempts=0,direction_shortcut=0,rational_shortcut=0)
    else:
        data.update(kind='bounded',pre=pre,code_passes=len(steps)+int(pre!='PASS'),gram_tests=0,
                    rescue_tests=0,scratch_vector_bytes=1024*meta['entries'] if pre!='PASS' else 0)
    def first(f,z):
        flag,level,route=guard(x,g,f,z,10)
        if not angular:
            data['gram_tests']+=int(level>0)
            data['rescue_tests']+=int(level==2)
        return flag
    z=None
    route='refusal'
    if pre=='PASS':
        need(not steps,'unused proof after original success')
        data['method']='old'
        z=x.Z
        route='old'
    else:
        for t,(ids,co) in enumerate([([],[])]+steps):
            need(z is None,'trailing witness')
            f=fit(x,g,ids,co)
            if data['original']=='HOLD' or (not t and not angular):
                flag=first(f,x.Z)
                if flag!='HOLD':
                    need(data['original'] in ('HOLD',flag),'contradictory original')
                    data['original']=flag
            if not t:data['initial']=data['original']
            if data['original']=='PASS':
                data['method']='old'
                z=x.Z
                route='old'
            elif data['original']=='MISS':
                for tilt in (0,1):
                    den=32*40000*x.st.n*x.D
                    proposal=tuple(rn((40000-tilt)*v,den) for v in f.hat)
                    tag,level,label=guard(x,g,f,proposal,200,angular)
                    if angular:data['direction_attempts']+=int(level>0)
                    if tag=='PASS':
                        need(proposal!=x.Z and first(f,proposal)=='PASS','inconsistent delivery')
                        if level:data[label+'_shortcut']+=1
                        data['method']=(('mean','tilt') if angular else ('code_mean','code_tilted'))[tilt]
                        route=label
                        z=proposal
                        break
    data['hex']=None if z is None else words(z)
    return data,z,route,steps

def additional(recs):
    if 'family' in recs[0]:
        yield from a.blocks('extension',recs)
        return
    for spec in recs:
        family=spec['kind']
        n=spec['n']
        seed=spec['row_seed']
        weights={'unit':[],'signed':[],'coherent':[],'dominant':[256]*2,
                 'tiers':[64,64,8,8],'imbalanced':[2]}[family]
        mult=weights+[1]*(n-len(weights))
        fixture=rows(FAMILIES.index(family) if family in FAMILIES else 2,seed,family in ('dominant','tiers'))
        cells=[(*r,m) for m,r in zip(mult,fixture[:n],strict=True)]
        for order in ('original','permuted'):
            head=(order,seed,n)
            if order=='permuted':random.Random(spec['shuffle']).shuffle(cells)
            yield head,list(cells),list(queries(head,spec['offset']))

def open_set(path,mode):
    streams=(path/'states.jsonl').read_bytes()
    decisions=(path/'decisions.jsonl').read_bytes()
    witness=gzip.decompress((path/'witness.jsonl.gz').read_bytes())
    pins=tuple(sha(s) for s in (streams,decisions,witness))
    if mode in PINS:need(PINS[mode]==pins,'incorrect evidence digest')
    if (path/'decision_lock.json').exists():
        lock=json.loads((path/'decision_lock.json').read_bytes())
        need(lock==dict(states=pins[0],decisions=pins[1],witness_uncompressed=pins[2],
                        records=len(decisions.splitlines())),'decision lock')
    stacks=[collections.deque(buf.splitlines(keepends=True)) for buf in (streams,decisions,witness)]
    return Bag(mode=mode,pins=pins,states=stacks[0],records=stacks[1],witness=stacks[2],
        stats=collections.Counter(),routes=collections.Counter(),paths=collections.Counter(),
        split=collections.defaultdict(collections.Counter),pairs={},uids=set(),
        changes={},cases=set(),peak=(0,None),digest=hashlib.sha256())

def note(db,x,g,meta,u,d,box,group,old):
    data,z,route,steps=reconstruct(x,g,meta,u,d,db.witness)
    status,lo,hi=old
    need(status!='HOLD' and data['original'] in (status,'HOLD'),'old dense disagreement')
    changed=z is not None and z!=x.Z
    if changed:
        need(status==data['original']=='MISS','changed a good answer')
        state,l,h=box.check(z,200)
        need(state=='PASS','incorrect replacement')
    elif z is None:
        l=h=None
        need(data['method']=='HOLD','silent refusal')
    else:
        l,h=lo,hi
        need(status==data['original']=='PASS','inaccurate retention')
    a.same(data,db.records.popleft())
    need(data['id'] not in db.uids,'duplicate query')
    db.uids.add(data['id'])
    tag=x.key if group=='main' else x.key[1:]
    invariant=seal([u,d,steps,lo,hi,l,h,route,{k:v for k,v in data.items() if k not in ('key','id')}])
    if group!='main':
        if x.key[0]=='permuted':
            need(db.pairs.pop(tag,None)==invariant,'order drift')
        else:
            need(tag not in db.pairs,'duplicate prefix')
            db.pairs[tag]=invariant
    db.stats['routes']+=1
    db.stats['physical_changes']+=int(changed)
    db.stats['physical_refusals']+=int(z is None)
    db.digest.update(encode([x.key,lo,hi,l,h,invariant])+b'\n')
    if group!='main' and x.key[0]=='permuted':return
    db.stats['distinct_queries']+=1
    db.stats['correct_originals']+=int(status=='PASS')
    db.stats['support_total']+=data['terms']
    db.stats['support_peak']=max(db.stats['support_peak'],data['terms'])
    db.stats['total_columns_with_repetition']+=data['attempted']
    db.stats['refusals']+=int(z is None)
    db.stats['refused_accurate_original']+=int(z is None and status=='PASS')
    db.stats['refused_inaccurate_original']+=int(z is None and status=='MISS')
    db.stats['replacements']+=int(changed)
    kind='paired_'+str(len(g.groups)) if g.groups else ('ordinary' if g.pairs else 'unpartitioned')
    db.routes[data['method']]+=1
    db.paths[route]+=1
    db.split[kind][route]+=1
    if changed:
        db.changes[tag]=(data['hex'],h,data['terms'],data['attempted'])
        if h>db.peak[0]:db.peak=(h,x.key)
        if steps and not db.cases:mutations(x,g,meta,u,d,box,data,z,steps,db.cases)


def expect_reject(cases,name,call):
    try:call()
    except ValueError:
        cases.add(name)
        return
    raise ValueError('control escaped '+name)

def mutations(x,g,meta,u,d,box,data,z,steps,cases):
    uid=data['id']
    for k,v in [('hex',data['hex'][:-4]+format(int(data['hex'][-4:],16)^1,'04x')),
                ('original','PASS'),('id','e'*64),('old_hex','0000'*64)]:
        expect_reject(cases,'changed '+k,lambda:a.same(data,encode(dict(data,**{k:v}))+b'\n'))
    ids,co=steps[-1]
    expect_reject(cases,'duplicate feature',lambda:valid(ids+[ids[0]],co+[0]))
    expect_reject(cases,'invalid integer',lambda:valid(ids,[True]+co[1:]))
    def zeroed():
        changed=([uid,ids,[[len(t),[0]*len(t)] for _,t in steps]] if meta['arm']=='angular'
                 else [uid,[[min(r,meta['entries']),i,[0]*len(t)] for r,(i,t) in zip(LADDER,steps)]])
        r,_,_,_=reconstruct(x,g,meta,u,d,collections.deque([encode(changed)+b'\n']))
        a.same(data,encode(r)+b'\n')
    expect_reject(cases,'zeroed corrections',zeroed)
    bad=tuple(rn(t*197,200*S) for t in z)
    need(box.check(bad,10)[0]=='PASS' and box.check(bad,200)[0]=='MISS','tight control')
    f=fit(x,g,ids,co)
    need(guard(x,g,f,bad,200)[0]!='PASS','tight control escaped')
    cases.add('10 percent only')
    wrong=Bag(**vars(f))
    wrong.hat=[v//2 for v in f.hat]
    need(guard(x,g,wrong,z,200)[0]!='PASS','half scale control escaped')
    cases.add('missing factor two')
    test=Bag(**vars(f))
    test.hat=[2*v for v in f.hat]
    need(guard(x,g,test,z,200)[0]!='PASS','double scale control escaped')
    cases.add('doubled center')

def report(db):
    need(not db.states and not db.records and not db.witness and not db.pairs,'trailing records')
    if db.mode in PINS:need((db.stats['routes'],db.stats['distinct_queries'],db.stats['replacements'])==
                            (4032,2880,119),'development scope')
    return dict(inputs=dict(zip(('states','decisions','witness_uncompressed'),db.pins)),
                counts=dict(db.stats),methods=dict(db.routes),paths=dict(db.paths),
                by_structure=dict(db.split),peak_change_ppq_and_key=db.peak,
                controls=sorted(db.cases),record_digest=db.digest.hexdigest())

def verify(args):
    poly={(c['radius'],c['degree']):c['coefficients_Q32'] for c in json.loads(
        a.pin(args.sources/'v22/poly.json','poly.json'))['polynomials']}
    if args.rows:
        where=args.rows if args.rows.is_dir() else args.rows.parent
        arms=[open_set(where,args.mode)]
    else:arms=[open_set(ROOT/label,mode) for label,mode in zip(('angular','posthoc'),PINS,strict=True)]
    if args.seeds:
        need(args.rows,'--seeds requires --rows')
        raw=args.seeds.read_bytes()
        blocks=[('additional',additional(json.loads(raw)))]
    else:
        raw=a.pin(ROOT/'receipts/extension.json','extension.json')
        blocks=[('main',a.blocks('main')),('sensitivity',a.blocks('sensitivity')),
                ('extension',a.blocks('extension',json.loads(raw)))]
    for group,pool in blocks:
        for prefix,rs,qs in pool:
            if args.verbose:print(prefix,file=sys.stderr,flush=True)
            s=a.Stream(prefix,rs,poly)
            g=geometry(s)
            for db in arms:
                mode=('angular' if len(g.G)==1 else 'precision200') if db.mode=='hybrid' else db.mode
                db.meta=bind(g,mode)
                a.same(db.meta,db.states.popleft())
                db.stats['streams']+=1
            for key,u,d in qs:
                x=s.query(key,u,d)
                box=a.DenseBox(x)
                old=box.check(x.Z,10)
                for db in arms:
                    try:note(db,x,g,db.meta,u,d,box,group,old)
                    except Exception as e:raise ValueError((db.mode,key)) from e
            s.polyvalue.cache_clear()
    rec=dict(seeds_sha256=sha(raw),poly_sha256=a.PINS['poly.json'],runs={db.mode:report(db) for db in arms})
    if len(arms)==2:
        p,q=(db.changes for db in arms)
        need(p.keys()==q.keys(),'changed subset drift')
        counts=collections.Counter()
        for key in p:
            counts['same_words']+=int(p[key][0]==q[key][0])
            for j,k in enumerate(['error','terms','attempted'],1):
                if j==1 and p[key][0]!=q[key][0]:
                    need(abs(p[key][1]-q[key][1])>=2,'unresolved order')
                flag='lower' if p[key][j]<q[key][j] else 'higher' if p[key][j]>q[key][j] else 'equal'
                counts['angular_'+k+'_'+flag]+=1
        rec['distinct_replacements']=dict(counts)
    return rec

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('sources',nargs='?',type=Path,default=ROOT/'sources')
    parser.add_argument('--rows',type=Path)
    parser.add_argument('--seeds',type=Path)
    parser.add_argument('--mode',default='hybrid',choices=('angular','precision200','hybrid'))
    parser.add_argument('--verbose',action='store_true')
    result=verify(parser.parse_args())
    print(json.dumps(result,sort_keys=True,indent=2))

