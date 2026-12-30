"""Independent dossier reader. No candidate modules or dense reference labels.
Rebuild inputs and the moment table with the earlier independent verifier.
Check signed intervals and *strict* midpoint separation by integer products.
Also tests equality of the scalar identity at all 64 raw coordinates."""
from pathlib import Path
import sys,json,gzip,hashlib,random,collections
from math import factorial
from fractions import Fraction
HERE=Path(__file__).resolve().parent
def need(t,r):
    if not t:raise ValueError(r)
def sources(V,kind):
    if kind=='main':
        for h,rs,qs in V.a.blocks('main'):
            if h[1]=='paired':yield h,rs,qs
    else:
        for i in range(24):
            n=(128,256,512)[i//8];mode=(i//2)%4;seed=7131800+i
            rs=V.rows(2,seed,mode in (1,3))[:n]
            mass=[1]*n
            if mode==1:mass[:2]=[128,128]
            if mode>=2:
                draw=random.Random(771302+i)
                for j in draw.sample(range(n),1 if mode==2 else 12):
                    mass[j]=draw.randint(2,5)
            rs=[(*r,w) for r,w in zip(rs,mass,strict=True)]
            for tag in ('original','permuted'):
                if tag=='permuted':random.Random(914502+i).shuffle(rs)
                head=tag,seed,n
                yield head,rs,[t for t in V.queries(head,478011+i) if t[0][5]==16]
def one(V,geom,x,coeff,z):
    a=V.a;s=x.st
    ids,c=coeff
    need(len(ids)==len(c)==len(set(ids))<=len(geom.pairs) and
         all(type(t)==int and 0<=t<6489 for t in ids) and
         all(type(t)==int and 0<abs(t)<2**62 for t in c),'support')
    v=s.v
    r,N=x.fitted(ids,c)
    # Regroup the exact polynomial numerator into the known part and
    # the term that the submitted proof must pay for, using raw data here.
    pairs=geom.pairs
    need(sorted(i for ij in pairs for i in ij)==list(range(len(v))),'coverage')
    diff=[s.m[i]*r[i]-s.m[j]*r[j] for i,j in pairs]
    price=sum(map(abs,diff))
    raw=a.unpack(a.dot(x.P,s.w),128)
    unknown=a.unpack(sum(a.packet(v[i],192)*d for (i,j),d in zip(pairs,diff)),192)
    mid=[h-y for h,y in zip(raw,unknown)]
    check=N[:]
    for i,j in pairs:
        t=[x+y for x,y in zip(v[i],v[j])]
        need(sum(map(abs,t))<=1,'pair sum')
        for l,u in enumerate(t):
            if u:check[l]+=s.m[j]*r[j]*u
    need(check==mid and max(map(abs,unknown))<=16*price,'pair identity')
    E=1-((-32*(1<<85)*3**31)//(29*factorial(31)))
    need(E==a.E==3206557,'Taylor bound')
    rad=16*(price+s.n*E)
    need(z['charge']==rad and z['bits']==max([0]+[abs(t).bit_length() for t in c]),'radius / size')
    # Clear the denominator before taking an interval. This check pays for
    # every possible denominator change directly on the error numerator.
    def reduced(u,p):
        risk_a=risk_b=norm_a=norm_b=0
        for h,w in zip(mid,u,strict=True):
            center=abs(a.S*h-16*x.D*w)
            dist=rad*a.S+16*abs(w)*s.n*E
            risk_a+=max(0,center-dist)**2;risk_b+=(center+dist)**2
            norm_a+=(max(0,abs(h)-rad)*a.S)**2;norm_b+=((abs(h)+rad)*a.S)**2
        return 'PASS' if p*p*risk_b<=norm_a else 'MISS' if p*p*risk_a>norm_b else 'HOLD'
    orig=reduced(x.Z,10)
    need(orig==z.get('original','MISS') and orig in ('PASS','MISS'),'strict classification')
    if orig=='PASS':
        need(z['hex']==x.old and z['status']=='kept','retention');return 'retained'
    vals=[]
    for h in mid:
        b=a.rn(h,16*x.D)
        idx=a.BFIDX[abs(b)]
        if b==0:prev=-1;after=1
        elif b<0:prev=-a.BF[idx+1];after=-a.BF[idx-1]
        else:prev=a.BF[idx-1];after=a.BF[idx+1]
        # The true scaled value must be strictly between midpoints.
        for bound in (x.D-s.n*E,x.D+s.n*E):
            need(16*bound*(prev+b)<2*a.S*(h-rad) and
                 2*a.S*(h+rad)<16*bound*(after+b),'rounding overlap')
        vals.append(b)
    need(a.words(vals)==z['hex'] and z['status'] in ('proved','replaced') and
         reduced(vals,200)=='PASS','returned words')
    return 'optimal'
def audit(base,path):
    sys.path.insert(0,str(base/'capcheck'))
    import verify as V
    poly={(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(
          V.a.pin(base/'sources/v22/poly.json','poly.json'))['polynomials']}
    scope={}
    tests=[]
    for trial in ('trial01','trial02'):
        f=path/trial
        b=(f/'records.json').read_bytes()
        need(V.sha(b)==json.loads((f/'lock.json').read_bytes())['records'],'trial pin')
        trials=json.loads(b)['attempts']
        tests.append({tuple(row['key']):row for row in trials})
        need(len(tests[-1])==len(trials)==50,'trial records')
    need(tests[0].keys()==tests[1].keys(),'same questions')
    for kind in ('main','fresh'):
        stats=collections.Counter()
        if kind=='fresh':
            raw=gzip.decompress((path/'fresh/calls.jsonl.gz').read_bytes())
            need(V.sha(raw)=='9ff2b0f9b4750caee825571cf13f5089da92dc8952ef657d0eba18f6a7c84745','new panel')
            data=iter(map(json.loads,raw.splitlines()))
        for h,rs,qs in sources(V,kind):
            if kind=='main' and not any(key in tests[0] for key,u,d in qs):continue
            s,g,m=V.prepare(h,rs,poly)
            if kind=='fresh':
                doc=next(data);V.same(doc['stream'],h)
                V.same({k:v for k,v in m.items() if k!='key'},doc['meta'])
                queue=iter(zip(doc['proof'],doc['outputs'],strict=True))
            for k,u,d in qs:
                if kind=='main' and k not in tests[0]:continue
                x=s.query(k,u,d);uid=V.seal([m['seal'],k,u,d,x.qm,x.D,x.old])
                if kind=='main':
                    for j,history in enumerate(tests):
                        r=history.pop(k)
                        need(r['state']==m['seal'] and r['identity']==uid,'main seal')
                        if r['status']=='wide coefficient':
                            peak=max(map(lambda x:abs(x).bit_length(),r['packet'][1]))
                            need(peak>62 and r['bits']==peak and 'hex' not in r,'invalid wide claim')
                            stats['wide_rejected']+=1
                        else:stats['trial%d_'%(j+1)+one(V,g,x,r['packet'],r)]+=1
                else:
                    pk,r=next(queue)
                    need(r['id']==pk[0]==uid and r['old_hex']==x.old and tuple(r['key'])==k,'fresh seal')
                    need(r['terms']==len(pk[1][0]),'charges')
                    stats[one(V,g,x,pk[1],r)]+=1
            if kind=='fresh':need(next(queue,None) is None,'extra output')
            stats['presentations']+=1
        scope[kind]=dict(stats)
    need(not tests[0] and not tests[1] and next(data,None) is None,'leftover proof')
    return scope
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1]),HERE),sort_keys=True,indent=2))
