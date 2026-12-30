"""Try the dual inequality before continuing the certificate ladder. Labels not used."""
import sys,gzip,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,certify as cf,verify_adaptive as va,contrast as ct
from sketch import S,E,need,root
def run(parent):
    s.load(parent);s.Bank=ct.bank_class()
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['receipt_line','batch','family','prefix','draw','T','gain','route','status','rung_index','terms','cost','dual_slack_doubled'])
    row=0
    with gzip.open(s.ROOT/'adapt.gz','rt') as aa,gzip.open(s.ROOT/'contrast.gz','rt') as cc:
        for bank,entries in s.blocks():
            ctx,mul,cases=cf.context(bank,entries)
            n,_,G=ctx
            cols=va.columns(bank)
            dm,tm,ld,lt=spl=ct.split(bank,ctx)
            switch=ld>0 and 100*lt<=ld
            for (key,Z,R,target),(_,(z,V,p,r)) in zip(cases,entries,strict=True):
                row+=1
                ka,name,idx,t=json.loads(next(aa));kc,ix,u=json.loads(next(cc))
                need(ka==kc==list(key) and name=='mixed','identity')
                if switch:idx,t=ix,u
                need(len(idx)==len(set(idx)) and all(type(j)==int and 0<=j<len(cols) for j in idx),'pivots')
                y,bar,base=target
                D=s.le.dot(mul,p)
                cost=0
                hi=root((160*n*(D+n*E))**2*s.le.n2(Z))+n*E*root(s.le.n2([v-1600*n*t for v,t in zip(bar,Z)]))
                for ix,(k,L,co) in enumerate(t):
                    cost+=L
                    piv=idx[:L];args=(ctx,mul,bank,cols,Z,R,target,piv,co)
                    passflag=ct.eval_split(*args,spl)[0] if switch else va.eval_one(*args)[0]
                    res=list(R);enc=0
                    for j,c in zip(piv,co):
                        enc+=bank.Z[j]*c
                        for i,x in cols[j]:res[i]-=(c*x)<<35
                    _,*h=s.moments(enc)
                    a0=s.le.dot(mul,res)
                    B=[b+u*a0+(99*S*n*v<<35) for b,u,v in zip(y,bar,h)]
                    b2=s.le.n2(B)
                    a2=n*sum(w*r*r for w,r in zip(mul,res))-a0*a0
                    penalty=2*(root(a2)+n*E)*root(cf.quad(B,G))
                    if switch:
                        d2=n*sum(w*(a-b)**2 for w,a,b in zip(mul[::2],res[::2],res[1::2]))
                        h0=root(2*(n*E)**2)
                        penalty=min(penalty,(root(d2)+h0)*root(cf.quad(B,dm))+(root(2*a2-d2)+h0)*root(cf.quad(B,tm)))
                    slack=2*(b2-root(b2)*hi)-99*S*penalty
                    need(not (passflag and slack>0),'contradiction')
                    if passflag or slack>0:break
                status='PASS' if passflag else 'MISS' if slack>0 else 'DEFER'
                w.writerow([row,*key,'contrast' if switch else 'mixed',status,ix,L,cost,slack if slack>0 else ''])
            for key,*_ in cases:need(json.loads(next(aa))[:2]==[list(key),'old'],'alignment')
        need(not aa.read(1) and not cc.read(1) and row==1728,'coverage')
if __name__=='__main__':run(Path(sys.argv[1]))
