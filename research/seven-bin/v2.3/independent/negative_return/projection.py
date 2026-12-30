"""Offline, raw-row proof of the strict rejection tests. Arguments KIT V22 REJECT_CSV."""
from pathlib import Path
from collections import Counter
import sys,json,gzip,csv,hashlib
KIT,V22,REPORT=map(Path,sys.argv[1:])
CHECK=KIT/'independent'
sys.path.insert(0,str(CHECK.resolve()))
sys.path.insert(0,str((CHECK/'audit_return').resolve()))
# terminal.py expects the independent checker directory to be on sys.path.
from terminal import cf,inner,features,powers,ceilroot,S,E,BASE,need
from functools import cache

def proof(B,r,V,m,D,Z):
    """Compute all quadratics by projecting raw centered rows first."""
    n=sum(m)
    b2=inner(B,B)
    drift=[99*S*inner(col,m)-1600*n*z for z,col in zip(Z,V)]
    rhs=ceilroot(b2)*(ceilroot((160*n*(D+n*E))**2*inner(Z,Z))+n*E*ceilroot(inner(drift,drift)))
    proj=[inner(row,B) for row in zip(*V)]
    def energies(values):
        t=inner(m,values)
        u=[n*a-t for a in values]
        sums=[]
        for sign in (1,-1):
            h,rem=divmod(sum(a*(x+sign*y)**2 for a,x,y in zip(m[::2],u[::2],u[1::2])),n)
            need(rem==0,'sum and difference units')
            sums.append(h)
        orig,rem=divmod(sum(w*x*x for w,x in zip(m,u)),n)
        need(rem==0 and sum(sums)==2*orig,'split conservation')
        return [orig]+sums
    score=energies(r)
    quad=energies(proj)
    standard=b2-99*S*(ceilroot(score[0])+n*E)*ceilroot(quad[0])-rhs
    cross=sum((ceilroot(a)+ceilroot(2*(n*E)**2))*ceilroot(b) for a,b in zip(score[1:],quad[1:]))
    pair=2*(b2-rhs)-99*S*cross
    return standard,pair

coeff={(row['radius'],row['degree']):row['coefficients_Q32'] for row in json.loads((V22/'poly.json').read_bytes())['polynomials']}
@cache
def poly(k,T,l):
    return sum(32**(6-j)*c*k**j for j,c in enumerate(coeff[T,l]))
P,atoms=powers()

def charge(key,job,Z,weights,pivots,mat):
    route,_,size,_,T,g=key
    rows,u,r=job
    items=rows[:size]
    m=[256 if route=='two_cell' and i<2 else 1 for i in range(size)]
    need(m[::2]==m[1::2] and len({(a,b) for a,b,v in items})==size,'pair assumption')
    n=sum(m)
    correction=[0]*size
    for w,p in zip(weights,pivots):
        for i,v in mat[p]:correction[i]+=w*v
    rlist=[];ps=[]
    for (a,b,v),adj in zip(items,correction):
        x=inner(a,u);d=inner(b,r)*g
        p=P[8*x+d]
        nonlinear=sum((8 if abs(t)==4 else abs(t))*atoms[(g if t>0 else -g)*y] for t,y in zip(b,r) if t)
        q=(poly(x,T,6)<<23)+((d<<15)+nonlinear)*poly(x,T,4)
        rlist.append(p-q-(adj<<35))
        ps.append(p)
    D=inner(m,ps)
    need(D>n*E,'denominator')
    V=list(zip(*[v for a,b,v in items]))
    total=inner(m,rlist)
    wt=[w*(n*(a-b)+total) for a,b,w in zip(ps,rlist,m)]
    B=[99*S*inner(wt,col)-1600*n*D*z for col,z in zip(V,Z)]
    return proof(B,rlist,V,m,D,Z)

def read_rows(path):
    with gzip.open(path,'rt') as f:
        for line in f:yield json.loads(line)

def run():
    d64=V22/'observations/directional.jsonl'
    need(hashlib.sha256(d64.read_bytes()).hexdigest()==cf.PINS['observations/directional.jsonl'],'D64 parent pin')
    records=iter(map(json.loads,d64.read_text().splitlines()))
    labels=iter(map(json.loads,(CHECK/'verdicts.jsonl').read_text().splitlines()))
    routes=iter(map(json.loads,(KIT/'results/route.jsonl').read_text().splitlines()))
    jobs,_,_=cf.generate()
    mixed={tuple(key):(piv,path) for key,arm,piv,path in read_rows(KIT/'adapt.gz') if arm=='mixed'}
    contrast={tuple(key):(piv,path) for key,piv,path in read_rows(KIT/'contrast.gz')}
    need(list(mixed)==list(contrast)==list(jobs),'proposal order')
    count=Counter()
    terms=Counter()
    h=hashlib.sha256()
    max_used=0
    prev=None
    with REPORT.open() as f:
        for i,(line,key,raw,truth,branch) in enumerate(zip(csv.DictReader(f),jobs,records,labels,routes,strict=True),1):
            realkey=(line['batch'],line['family'],*(int(line[k]) for k in ('prefix','draw','T','gain')))
            need(key==realkey==tuple(raw[:6])==tuple(truth['key'])==tuple(branch[0]),'identity')
            need(i==int(line['receipt_line'])==truth['receipt_line'],'line number')
            buf=bytes.fromhex(raw[-1]['d64'][-1])
            need(hashlib.sha256(buf).hexdigest()==truth['d64_sha256'] and buf==bytes.fromhex(branch[1]),'D64 vector')
            split=branch[-1]['split_preferred']
            need(line['route']==('contrast' if split else 'mixed'),'branch')
            piv,book=(contrast if split else mixed)[key]
            k=int(line['rung_index'])
            need(0<=k<len(book),'rung')
            _,used,theta=book[k]
            need(len(theta)==int(line['terms'])==used<=len(piv) and len(set(piv))==len(piv),'term count')
            need(sum(x[1] for x in book[:k+1])==int(line['cost']),'path charge')
            status=line['status']
            count[status]+=1
            if status=='PASS':
                need(truth['accurate']==1 and not line['dual_slack_doubled'],'pass classification')
                continue
            need(status=='MISS' and truth['accurate']==truth['gate']==0 and truth['lower_ppq']>10**14,'strict truth')
            if key[:3]!=prev:
                prev=key[:3]
                mat=features(jobs[key][0][:key[2]])
            B=cf.from_bf16(buf)
            old,pair=charge(key,jobs[key],B,theta,piv[:used],mat)
            doubled=max(2*old,pair) if split else 2*old
            need(doubled==int(line['dual_slack_doubled']) and doubled>0,'strict projected slack')
            count['ordinary_sufficient']+=int(old>0)
            count['split_sufficient']+=int(pair>0)
            count['split_required_at_saved_rung']+=int(old<=0 and pair>0)
            count['ordinary_required_at_saved_rung']+=int(pair<=0 and old>0)
            count['contrast_route_misses']+=int(split)
            count['negative_terms']+=used
            terms[used]+=1
            max_used=max(used,max_used)
            h.update(f'{i},{k},{used},{old},{pair},{doubled}\n'.encode('ascii'))
    need(count['MISS']==50 and count['PASS']==1678,'coverage')
    print(json.dumps(dict(counts=count,peak_negative_terms=max_used,negative_term_histogram=terms,
          source_csv_sha256=hashlib.sha256(REPORT.read_bytes()).hexdigest(),
          signed_slacks_sha256=h.hexdigest(),mismatched_negative_slacks=0),sort_keys=True,indent=2))
if __name__=='__main__':run()
