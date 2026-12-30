"""Direct integer audit of the presented proofs. Offline, no bank implementation."""
from functools import cache
from math import factorial,isqrt
from pathlib import Path
import sys,json,hashlib,struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v24 as c
from check_v24 import cf,need,code

Q=1<<40
S=1<<133
K=99*S
def norm2(v):return sum(i*i for i in v)
def up(x):return 1+isqrt(x-1) if x else 0
def dot(u,v):return sum(x*y for x,y in zip(u,v))

@cache
def tilt(t):
    need(-64<=t<=64,'tilted exponent')
    d=factorial(30)*32**30
    b=sum(t**j*(d//(32**j*factorial(j))) for j in range(31))
    a=Q*b//d
    need(a>0,'positive tilt')
    return a

def grid(p):
    def enclose(x):
        lo,hi=p[abs(x)]
        return (cf.S**2//hi,-(-cf.S**2//lo)) if x<0 else (lo,hi)
    @cache
    def error(g,t,z,q):
        lo,hi=enclose(8*t+g*z)
        den=cf.S*tilt(t)
        return -(-max(q*den-Q*Q*lo,Q*Q*hi-q*den)//den)
    return error

def core(key,job):
    rows,u,r=job
    data=[]
    for k,(a,b,v) in enumerate(rows[:key[2]]):
        t=dot(a,u)
        z=dot(b,r)
        need(abs(z)<=16,'residual tick')
        wt=tilt(t)*(256 if key[0]=='two_cell' and k<2 else 1)
        data.append((t,z,wt,v))
    return data

def statistics(data):
    # Rows remain explicit, no compressed key structure. Compute each distinct
    # covariance entry by a direct scalar product of two length-n vectors.
    m=sum(w for _,_,w,_ in data)
    columns=list(zip(*(v for _,_,_,v in data)))
    weights=[w for _,_,w,_ in data]
    U=[dot(col,weights) for col in columns]
    rowsum=[0]*64
    trace=0
    for j,col in enumerate(columns):
        scaled=[w*x for w,x in zip(weights,col)]
        for k in range(j+1):
            g=m*sum(map(int.__mul__,scaled,columns[k]))-U[j]*U[k]
            rowsum[j]+=abs(g)
            if k!=j:rowsum[k]+=abs(g)
            else:
                need(g>=0,'scatter diagonal')
                trace+=g
    return m,U,min(trace,max(rowsum))

def recompute(data,terms,c0,c2,g,error):
    rho=D=0
    N=[0]*64
    for t,z,wt,v in data:
        q=sum(h*z**j for j,h in enumerate(terms))
        E=c0+c2*z*z
        need(error(g,t,z,q)<=E,'row enclosure')
        rho+=wt*E*E
        b=wt*q
        D+=b
        for i,x in enumerate(v):N[i]+=x*b
    need(D>0,'positive proxy mass')
    return D,N,rho

def slack(m,U,cap,D,N,rho,words):
    z=cf.from_bf16(words)
    z2=norm2(z)
    first=isqrt((160*m*D)**2*z2)
    second=up(sum((m*(K*i-1600*D*j))**2 for i,j in zip(N,z)))
    dU=up(sum((K*i-1600*m*j)**2 for i,j in zip(U,z)))
    dZ=up((160*m)**2*z2)
    third=up(m*rho*((dU+dZ)**2+K*K*cap))
    return first-second-third

def audit(v22,answerfile,cofile,dest):
    need(not dest.exists(),'fresh output required')
    jobs=c.prior(v22)[0]
    jobs.update(c.fresh()[0])
    need(c.table(answerfile).keys()==jobs.keys(),'key set')
    records={tuple(r['key']):r for r in map(json.loads,answerfile.read_bytes().splitlines())}
    coeff=json.loads(cofile.read_bytes(),object_pairs_hook=c.unique_object)
    error=grid(cf.exp_grid())
    margins={}
    def checkrow(k,r):
        need(type(r['coeff_id']) is list and len(r['coeff_id'])==3 and all(type(i) is int for i in r['coeff_id']),'coefficient ID')
        need(all(type(r[x]) is int for x in ('degree','c0','c2','cap','D','rho','m','slack','old_slack')),'record types')
        need(type(r['direction']) is list and all(type(i) is int for i in r['direction']) and tuple(r['direction'])==jobs[k][1],'direction')
        degree,g,b=r['coeff_id']
        need(r['degree']==degree and degree in range(1,5) and k[-1]==g and b in (0,2,8,32,128,512),'coefficient index')
        ix=','.join(map(str,r['coeff_id']))
        terms=coeff[ix]
        need(len(terms)==degree+1 and all(type(t) is int for t in terms),'integer polynomial')
        c0,c2=r['c0'],r['c2']
        need(c0>=0 and c2>=0,'nonnegative envelope')
        if ix in margins:
            need(margins[ix]['c0']==c0 and margins[ix]['c2']==c2,'common envelope')
        else:
            worst=[]
            for z in range(-16,17):
                q=sum(v*z**j for j,v in enumerate(terms))
                need(0<q<4*Q,'weight range')
                E=c0+c2*z*z
                err,t=max((error(g,t,z,q),t) for t in range(-64,65))
                need(E>=err,'full domain tilt error')
                worst.append((E-err,z,t,err))
            gap,z,t,err=min(worst)
            margins[ix]=dict(c0=c0,c2=c2,minimum_integer_headroom=gap,core_tick=t,residual_tick=z,absolute_error_ceiling=err)
        return terms
    out=[]
    counts={}
    prev=None
    groups=0
    for k,job in jobs.items():
        r=records[k]
        terms=checkrow(k,r)
        if prev!=k[:-1]:
            data=core(k,job)
            m,U,cap=statistics(data)
            prev=k[:-1]
            same=job
            groups+=1
        need(same==job,'group input equality')
        need((m,cap)==(r['m'],r['cap']),'direct scatter and tilt mass')
        D,N,rho=recompute(data,terms,r['c0'],r['c2'],k[-1],error)
        need((D,rho)==(r['D'],r['rho']),'direct denominator and squared radius')
        candidate=struct.pack('>64H',*(c.bf16_rational(v,16*D) for v in N))
        old=c.vector(r['old'])
        need(candidate==c.vector(r['new']),'direct nearest BF16')
        valid=D*D>m*rho
        before=slack(m,U,cap,D,N,rho,old)
        after=slack(m,U,cap,D,N,rho,candidate)
        need((before,after)==(r['old_slack'],r['slack']),'direct slack')
        need((valid and before>=0)==r['old_pass'] and (valid and after>=0)==r['accept'],'direct verdict')
        for subset in ('all',k[0]):
            a=counts.setdefault(subset,c.collections.Counter())
            a['rows']+=1
            a['positive_denominator_proof']+=int(valid)
            a['pass_old']+=int(r['old_pass'])
            a['pass_new']+=int(r['accept'])
            a['accepted_at_degree_'+str(r['degree'])]+=int(r['accept'])
        out.append([k,m,cap,D,rho,before,after,c.sha(candidate)])
    summary=dict(counts=counts,groups=groups,direct_rows_sha256=c.sha((''.join(code(row)+'\n' for row in out)).encode()),
                 answers_sha256=c.sha(answerfile.read_bytes()),coeff_sha256=c.sha(cofile.read_bytes()),
                 selected_polynomials=len(margins),grid_checks=129*33*len(margins),coefficient_enclosures=margins,
                 row_contributions=sum(k[2] for k in jobs),all_targeted_checks=True)
    dest.mkdir(mode=0o700,parents=True)
    (dest/'proof_v24.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    print(json.dumps(summary['counts']['all']))

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: python3 -IBS proofs_v24.py V22 ANSWERS.jsonl COEFF.json NEW_FOLDER')
    audit(*map(Path,sys.argv[1:]))
