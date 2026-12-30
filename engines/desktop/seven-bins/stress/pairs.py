"""Separate matched-geometry addendum. Standard-library verifier via --verify."""
import sys,json,gzip
from math import gcd
from pathlib import Path
from hashlib import sha256
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from verify import ensure,unpack,bound,squares,gap,compact,powers

def det(rows):
    if not rows:
        return 1
    return sum((-1)**k*x*det([r[:k]+r[k+1:] for r in rows[1:]]) for k,x in enumerate(rows[0]))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def polar_value(D,N,v):
    d=dot(D,v)
    u=[dot(x,v) for x in N]
    return 100*sum((x-(d if j==0 else 0))**2 for j,x in enumerate(u))-sum(x*x for x in u)

def direction(jets):
    chosen={1:[0,3],2:[0,1,2],3:[0,1,2,3]}[len(jets)]
    v=[0]*7
    for j,h in enumerate(chosen):
        v[h]=(-1)**j*det([[row[i] for i in chosen if i!=h] for row in jets])
    g=gcd(*v)
    ensure(g>0,'nonzero cofactor')
    v=[x//g*(1 if max(v)>0 else -1) for x in v]
    ensure(min(v)>=0 and max(v)>0 and all(dot(v,x)==0 for x in jets),'nonnegative annihilator')
    return v

def check_row(rec):
    t,rows,rank,turn,policy=[rec[k] for k in ('T','rows','rank','turn','policy')]
    ensure(t==1<<17 and rank in (1,2,3),'pair identifier')
    key=sha256(compact([t,sorted(rows)])).hexdigest()
    ensure(key==rec['key'],'pair hash')
    D,N,count=unpack(t,rows)
    z=[1]+[0]*63
    ensure(policy['z']==z and policy['near'] and policy['sig']=='OPEN','proposed words or signal')
    ensure((policy['status'],policy['rule'])==(('HOLD','open') if turn else ('NO','polar-'+str(rank))),
           'recorded route')
    den,a,b=powers(132)
    dl,dh=bound(D,a,b)
    sl=sh=el=eh=0
    f=[0]*13
    for v,x in zip(N,z):
        q=[h-d*x for h,d in zip(v,D)]
        l,h=bound(q,a,b)
        ensure(max(abs(l),abs(h))*2<dl,'strict nearest')
        y,w=squares(*bound(v,a,b))
        sl+=y
        sh+=w
        y,w=squares(l,h)
        el+=y
        eh+=w
        for i in range(7):
            for j in range(7):
                f[i+j]+=v[i]*v[j]-100*q[i]*q[j]
    l,h=bound(f,a,b)
    ensure(sh-100*el<0 and h<0 and l*den<=sh-100*el and h*den>=sl-100*eh,'NO witness')
    jets=N[2:rank+2]
    ensure(all(not any(v) for v in N[rank+2:]),'zero pad')
    expected=[0]*13
    for p in jets:
        for i in range(7):
            for j in range(7):
                expected[i+j]-=99*p[i]*p[j]
    ensure(f==expected,'sum-of-squares identity')
    v=direction(jets)
    polar=polar_value(D,N,v)
    ensure((polar<0 if turn else polar==0),'polar direction')
    return {'rank':rank,'rotation':turn,'key':key,'T':t,'tokens':count,'rows':len(rows),
            'status':policy['status'],'rule':policy['rule'],'exact':'NO',
            'relative_gap_pow2_open':gap(-1,sl,sh,el,eh),
            'margin_coeff_sha256':sha256(compact(f)).hexdigest(),
            'nonnegative_direction':v,'polar_value':polar},(t,D,count,f,jets,policy['z'],
            policy['lo'],policy['hi'],policy['near'],policy['sig'],policy['pen'])

def check(records):
    ensure(len(records)==6 and len({r['key'] for r in records})==6,'pair count')
    out=[]
    for i in (0,2,4):
        v,w=records[i:i+2]
        x,a=check_row(v)
        y,b=check_row(w)
        ensure(a==b and not x['rotation'] and y['rotation'] and x['rank']==y['rank']==i//2+1,
               'identical metric inputs')
        out.extend([x,y])
    return out

def reconstruct():
    pin=BASE.parent/'challenge3'/'design.py'
    ensure(sha256(pin.read_bytes()).hexdigest()=='6c99df3946d090bd4b93212adc1c363e9e4432f4085afee61d5e4590313b56a1',
           'derivation digest')
    import replay
    import twist
    for rank in (1,2,3):
        for turn in (False,True):
            row=twist.twins(132,rank,turn)
            policy={p:row[p] for p in ('status','sig','near','lo','hi','rule','pen','z','image_sha256')}
            ensure(policy['image_sha256']=='325e2362acf35fb863e34a118034660a2c423a140abe5c2fdd64fcd55ee766a0',
                   'image digest')
            yield json.loads(compact(dict(T=row['t'],rank=rank,turn=turn,key=row['key'],rows=row['rows'],policy=policy)))

if __name__=='__main__':
    path=BASE/'pairs.jsonl.gz'
    cert=BASE/'pair_certificates.json'
    if sys.argv[1:]!=['--verify']:
        records=list(reconstruct())
        data=b''.join(compact(x)+b'\n' for x in records)
        r=check(records)
        if sys.argv[1:]==['--make']:
            with path.open('xb') as out:
                out.write(gzip.compress(data,mtime=0))
            with cert.open('x') as out:
                out.write(json.dumps(r,sort_keys=True,indent=2)+'\n')
        ensure(data==gzip.decompress(path.read_bytes()),'pair policy replay')
    ledger=check([json.loads(x) for x in gzip.decompress(path.read_bytes()).splitlines()])
    ensure(json.loads(cert.read_bytes())==ledger,'pair certificates')
    for c in ledger:
        print('rank',c['rank'],'rotated',c['rotation'],c['rule'],c['status'],c['exact'],c['relative_gap_pow2_open'])
    print('Matched-pair checks passed',len(ledger))
