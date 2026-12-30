"""Offline direct reviewer of linear + quadratic BF16 heads. Python standard library."""
from pathlib import Path
from math import isqrt
from collections import defaultdict
import hashlib,json,random,struct,sys
if len(sys.argv)!=5:
    raise SystemExit('usage: python3 -IBS wide_v24.py INDEPENDENT WIDE.json LINEAR.json NEW_DIRECTORY')
reader,widepath,linearpath,dest=map(Path,sys.argv[1:])
sys.path.insert(0,str(reader.resolve()))
import check_v24 as c
from check_v24 import need,cf,sha,code
stops=(1024,4096,16384,32768,65536)
root=1<<133

def queries():
    rng=random.Random(2421033)
    out=[(0,)+(i,)*63 for i in (0,16,-16)]
    for sign,radius,count in [(0,16,5),(-1,1,2),(1,1,2)]:
        out.extend((sign,)+tuple(rng.randrange(-radius,radius+1) for _ in range(63)) for _ in range(count))
    need(len(set(out))==12 and all(60*abs(q[0])+4*max(map(abs,q[1:]))<=64 for q in out),'query domain')
    return out

def rows():
    r=random.Random(2412036)
    for i in range(65536):
        power=r.randrange(-60,61)
        places=r.sample(range(1,64),4)
        k=[power]+[0]*63
        for j in places:k[j]=2*r.randrange(2)-1
        v=[(-1 if j%2==0 else 1)*r.randrange(17) for j in range(64)]
        if i%257==1:v=[-y for y in last]
        last=v
        yield k,v,places

def rank_mod257(keys):
    # Independent sufficient full-rank criterion using a different field.
    p=257
    X=[line.copy() for line in keys]
    rank=0
    for j in range(64):
        pos=next((i for i in range(rank,len(X)) if X[i][j]%p),None)
        if pos is None:continue
        X[rank],X[pos]=X[pos],X[rank]
        pivot=X[rank]
        scale=pow(pivot[j],p-2,p)
        for i in range(rank+1,len(X)):
            x=X[i]
            if x[j]:
                a=scale*x[j]%p
                X[i]=[(e-a*f)%p for e,f in zip(x,pivot)]
        rank+=1
    return rank

def scatter(m,V,T):
    G=[[m*T[max(i,j)][min(i,j)]-V[i]*V[j] for j in range(64)] for i in range(64)]
    trace=sum(G[i][i] for i in range(64))
    caps=[trace]
    for d in range(3):
        h=max(sum(abs(v) for v in row) for row in G)
        # The reported caps are rounded upward at each square root.
        for _ in range(d):h=(isqrt(h-1)+1 if h else 0)
        caps.append(h)
        if d<2:G=[[sum(map(int.__mul__,u,v)) for v in G] for u in G]
    return caps

def proxy(delta,method):
    if method=='linear':return 50000*64+38309*delta
    return 4411046283*64**2+4784073805*64*delta+2015848280*delta**2

def cast_grouped(bins,method):
    D=0
    N=[0]*64
    for tick,(mass,numer) in bins.items():
        f=proxy(tick,method)
        need(f>0,'positive row fit')
        D+=f*mass
        for i,a in enumerate(numer):N[i]+=a*f
    return struct.pack('>64H',*(c.bf16_rational(x,16*D) for x in N))

def true_grouped(bins,powers):
    # Scale by 2^60. Entries of W have denominator 2^512. The tick shift
    # cancels between D and N. Keep the original 1/16 value scale separate.
    delta=min(bins)
    Dlo=Dhi=0
    lo=[0]*64
    hi=[0]*64
    for tick,(mass,numer) in bins.items():
        a,b=powers[4*(tick-delta)]
        Dlo+=mass*a
        Dhi+=mass*b
        for j,v in enumerate(numer):
            lo[j]+=min(a*v,b*v)
            hi[j]+=max(a*v,b*v)
    need(0<Dlo<=Dhi,'positive true denominator')
    return Dlo,Dhi,lo,hi

def relative_error(truth,wire):
    # Denominator-free comparison. The numerator in real units is N/16.
    # Relative error equals ||2^133 N - 16 D Z|| / ||2^133 N||.
    D0,D1,N0,N1=truth
    E0=E1=T0=T1=0
    for low,high,z in zip(N0,N1,cf.from_bf16(wire),strict=True):
        x,y=root*low,root*high
        a,b=cf.sq_band(x,y);T0+=a;T1+=b
        a,b=cf.sq_band(x-min(0,z)*16*D0-max(0,z)*16*D1,y-min(0,z)*16*D1-max(0,z)*16*D0)
        E0+=a;E1+=b
    need(T0>0 and (100*E1<=T0 or T1<100*E0),'undecided control')
    return 100*E1<=T0,isqrt(E0*10**30//T1),1+isqrt((E1*10**30-1)//T0) if E1 else 0

def sample():
    qs=queries()
    powers=cf.exp_grid()
    bins=[defaultdict(lambda:[0,[0]*64]) for _ in qs]
    T=[[0]*(i+1) for i in range(64)]
    V=[0]*64
    m=0
    keys=[]
    stream=hashlib.sha256()
    records={}
    prefixes=[]
    jmin,jmax=60,-60
    for n,(k,v,place) in enumerate(rows(),1):
        if n<=256:keys.append(k)
        if n==1:first=v
        if n==2:anti=sum(i*j for i,j in zip(v,first))
        jmin=min(jmin,k[0])
        jmax=max(jmax,k[0])
        stream.update(bytes(i+64 for i in k+v))
        w=1<<(60+k[0])
        wv=[x*w for x in v]
        m+=w
        for i,x in enumerate(wv):
            V[i]+=x
            row=T[i]
            for j in range(i+1):row[j]+=x*v[j]
        for q,summary in zip(qs,bins):
            tick=q[0]*k[0]+sum(q[a]*k[a] for a in place)
            need(abs(tick)<=64,'query score')
            bucket=summary[tick]
            bucket[0]+=w
            vec=bucket[1]
            for i,x in enumerate(wv):vec[i]+=x
        if n in stops:
            caps=scatter(m,V,T)
            center=sum(v*v for v in V)
            prefixes.append(dict(n=n,m=m,center_sq_units=center,caps=caps,ratio_floor_1e6=isqrt(center*10**12//min(caps))))
            for j,group in enumerate(bins):
                truth=true_grouped(group,powers)
                for method in ('linear','quadratic'):
                    wire=cast_grouped(group,method)
                    yes,a,b=relative_error(truth,wire)
                    records[method,n,j]=(wire,yes,a,b,len(group))
    rank=rank_mod257(keys)
    need(rank==64 and jmax-jmin==120 and anti<0,'stream controls')
    need(stream.hexdigest()=='b2d7db4f8837698f5a35aed221cec5cbe03ef80d18ee296dd0654a77352f2e16','pinned stream')
    return qs,prefixes,records,dict(stream_sha256=stream.hexdigest(),rank_mod257=rank,first_pair_dot_units_256=anti,jmin=jmin,jmax=jmax)

def review():
    need(not dest.exists(),'fresh output required')
    qs,prefixes,records,summary=sample()
    proof=[]
    for method,path,p,scale in [('linear',linearpath,65,484),('quadratic',widepath,2145,144)]:
        loaded=json.loads(path.read_bytes(),object_pairs_hook=c.unique_object)
        need(loaded['stream_sha256']==summary['stream_sha256'] and loaded['queries']==list(map(list,qs)) and
             all(type(i)is int for row in loaded['queries'] for i in row),'query identity')
        need(loaded['count_moments']==p and loaded['summary_bytes']==65*p*24 and loaded['scatter_scratch_bytes']==64*64*24,'size')
        need(len(loaded['prefixes'])==len(stops),'prefixes')
        answers=[]
        screens=[]
        for expected,actual in zip(prefixes,loaded['prefixes']):
            n=expected['n']
            for key,value in expected.items():need(code(value)==code(actual[key]),'scatter field '+key)
            margin=25*expected['center_sq_units']-scale*min(expected['caps'])
            ok=(margin>=0 and (expected['center_sq_units']<<200)>=(16*expected['m'])**2 and expected['m']>0)
            need(ok and margin==actual['margin'] and actual['uniform'] is True,'raw uniform screen')
            need(len(actual['words'])==len(qs),'response count')
            for j,text in enumerate(actual['words']):
                wire,accurate,low,high,count=records[method,n,j]
                need(c.vector(text)==wire,'direct BF16 mismatch')
                rec=dict(method=method,prefix=n,query_index=j,word_sha256=sha(wire),accurate=accurate,
                         delta_classes=count,lower_ppq=low,upper_ppq=high)
                answers.append(rec);proof.append(rec)
            screens.append(dict(prefix=n,margin=margin,uniform_screen=ok))
        worst=max(answers,key=lambda row:row['upper_ppq'])
        summary[method]=dict(original_sha256=sha(path.read_bytes()),direct_vector_matches=len(answers),
                             accurate=sum(item['accurate'] for item in answers),prefixes=screens,
                             maximum_observed=worst,
                             upper_ppq_by_prefix=[max(i['upper_ppq'] for i in answers if i['prefix']==n) for n in stops])
    blob=''.join(code(r)+'\n' for r in proof).encode()
    summary.update(records_sha256=sha(blob),error_units='1e-15',query_indices='zero-based')
    dest.mkdir(mode=0o700,parents=True)
    (dest/'wide_verdicts.jsonl').write_bytes(blob)
    (dest/'wide_summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    for m in ('linear','quadratic'):
        print(m,summary[m]['accurate'],summary[m]['maximum_observed'])
    need(all(x['accurate'] for x in proof),'wrong delivered answer')

if __name__=='__main__':review()
