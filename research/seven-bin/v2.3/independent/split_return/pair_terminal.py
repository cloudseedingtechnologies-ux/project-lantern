"""Independent terminal check, paired witness arm. Arguments CHECKER_DIR AUDIT_DIR V22 CONTRAST_GZ RESULTS_JSONL."""
import sys,hashlib,json,gzip
from pathlib import Path
from math import isqrt
from collections import Counter
sys.path.insert(0,str(Path(sys.argv[2]).resolve()))
from terminal import cf,powers,inner,gram,features,BASE,E,S,ceilroot,need

def decompose(vectors,n,m):
    out=[]
    for sign in (1,-1):
        # Input vectors are scaled by n and centered.
        U=[[a+sign*b for a,b in zip(v[::2],v[1::2])] for v in vectors]
        M=[]
        for a in U:
            row=[]
            w=[u*z for u,z in zip(a,m[::2])]
            for b in U:
                x,t=divmod(inner(w,b),n)
                need(t==0,'paired factor')
                row.append(x)
            M.append(row)
        out.append(M)
    return out

def normcap(M):
    T=M
    for _ in range(3):
        T=[[inner(a,b) for b in T] for a in T]
    c=max(sum(map(abs,row)) for row in T)
    return min(sum(row[i] for i,row in enumerate(M)),ceilroot(ceilroot(ceilroot(c))))

def main(v22,witness,results):
    coeff={(row['radius'],row['degree']):row['coefficients_Q32']
           for row in json.loads((v22/'poly.json').read_bytes())['polynomials']}
    def scalar(s,T,j):
        return sum(k*s**i*32**(6-i) for i,k in enumerate(coeff[T,j]))
    P,A=powers()
    jobs,_,_=cf.generate()
    outcomes=iter(map(json.loads,results.read_text().splitlines()))
    labels={tuple(obj['key']):obj for obj in map(json.loads,(Path(sys.argv[1])/'verdicts.jsonl').read_text().splitlines())}
    record=Counter()
    with gzip.open(witness,'rt') as fp:
        prev=None
        for key,job in jobs.items():
            if prev!=key[:3]:
                prev=key[:3]
                rows=job[0][:key[2]]
                m=[256 if key[0]=='two_cell' and i<2 else 1 for i in range(len(rows))]
                n=sum(m)
                need(m[::2]==m[1::2] and len(set((a,b) for a,b,v in rows))==len(rows),'pair structure')
                sums,cols,G,cap,trace=gram(rows,m)
                matrices=decompose([[n*t-v for t in row] for row,v in zip(cols,sums)],n,m)
                need(all(matrices[0][i][j]+matrices[1][i][j]==2*G[i][j] for i in range(64) for j in range(64)),'PSD split')
                caps=list(map(normcap,matrices))
                mat=features(rows)
            lab=labels[key]
            k,hexout,size,path,slack=next(outcomes)
            kk,piv,trial=json.loads(next(fp))
            buf=bytes.fromhex(hexout)
            need(tuple(k)==tuple(kk)==key and hashlib.sha256(buf).hexdigest()==lab['d64_sha256'],'binding')
            Z=cf.from_bf16(buf)
            _,u,r=job
            T,g=key[-2:]
            approx=[];q=[]
            for a,b,_ in rows:
                z=inner(a,u)
                delta=g*inner(b,r)
                approx.append(P[8*z+delta])
                lift=(delta<<15)+sum((8 if abs(x)==4 else abs(x))*A[(1 if x>0 else -1)*g*t]
                                      for x,t in zip(b,r) if x)
                q.append((scalar(z,T,6)<<23)+scalar(z,T,4)*lift)
            D=inner(m,approx)
            need(D>n*E,'positive mass')
            drift2=sum((99*S*x-1600*n*w)**2 for x,w in zip(sums,Z))
            rhs=isqrt(sum((160*n*(D-n*E)*w)**2 for w in Z))-n*E*ceilroot(drift2)
            k,L,theta=trial[-1]
            fit=[0]*len(rows)
            need(len(piv)==L==len(theta),'terminal length')
            for p,c in zip(piv,theta):
                for i,w in mat[p]:fit[i]+=w*c
            residual=[a-b-(f<<35) for a,b,f in zip(approx,q,fit)]
            total=inner(m,residual)
            centered=[n*d-total for d in residual]
            rs,zero=divmod(inner(m,[x*x for x in centered]),n)
            need(zero==0,'centering')
            wts=[w*(n*p-c) for w,p,c in zip(m,approx,centered)]
            B=[99*S*inner(wts,col)-1600*n*D*t for col,t in zip(cols,Z)]
            mag=inner(B,B)
            quad=inner(B,[inner(row,B) for row in G])
            K=99*S*(ceilroot(rs)+n*E)
            spec=ceilroot(mag)+K*ceilroot(cap)
            upper=min(spec,ceilroot(mag+2*K*ceilroot(quad)+K*K*cap))
            base=rhs-upper
            weights=[z[0][0] for z in decompose([centered],n,m)]
            need(sum(weights)==2*rs,'residual split')
            charges=[99*S*(ceilroot(val)+ceilroot(2*(n*E)**2)) for val in weights]
            wide=sum(t*ceilroot(v) for t,v in zip(charges,caps))
            cross=sum(t*ceilroot(inner(B,[inner(row,B) for row in M])) for t,M in zip(charges,matrices))
            paired=2*rhs-ceilroot(4*mag+4*cross+wide**2)
            best=max(2*base,paired)
            ok=int(best>=0)
            need(best==int(slack),'terminal mismatch')
            need(path[-1]==[L,sum(p>=BASE for p in piv),ok,int(paired>=0),int(base>=0)],'flags')
            need(ok<=lab['accurate'],'terminal truth')
            record['checks']+=1
            record['accepted']+=ok
            if not lab['gate']:
                record['recoveries']+=ok
                record['paired_only_on_last_trial']+=int(paired>=0 and base<0)
        need(not fp.read(1) and next(outcomes,None) is None,'extra proposal')
    report=dict(counts=record,proposals_sha256=hashlib.sha256(witness.read_bytes()).hexdigest(),
        results_sha256=hashlib.sha256(results.read_bytes()).hexdigest(),
        terminal_slack_mismatches=0,terminal_flag_mismatches=0,incorrect_terminal_passes=0)
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[3:]))
