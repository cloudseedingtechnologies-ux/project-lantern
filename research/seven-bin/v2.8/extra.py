from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import *
from gram import evaluate
import curve
def allcases(s):
    if s=='curve':
        for f,name,t,r in curve.cases():yield s,f,name,t,r
    else:yield from generate(s)
def audit(out):
    poly=Simplex();atlas=Atlas()
    with open(out,'x')as w:
        wr=csv.writer(w,lineterminator='\n')
        wr.writerow('study key tick label gram route bits mask words'.split())
        for s in ['pair','curve','main','rotated','probe']:
            n=0
            for group,f,l,t,r in allcases(s):
                a,d,b=data(r,t)
                cols=poly.columns(t)
                z,ok,route,m,peak=evaluate(a,t,cols[0])
                if route=='identity':
                    # Verify an identically zero degree <=12 margin at 13 distinct integers.
                    for j in range(1,14):
                        D=sum(x*j**i for i,x in enumerate(d))
                        N=[sum(x*j**i for i,x in enumerate(row)) for row in b]
                        need(sum(y*y-100*(y-full._decode(x)*D)**2 for x,y in zip(z,N))==0,'identity')
                if s=='curve':
                    x,cert,mar,*_=atlas.evaluate(a,t)
                    (y,px,h,_),columns=poly.evaluate(a,t)
                    nearest,truth,_=full.solve(r,t)
                    need(x==y==z==nearest,'curve proposed words')
                    need(truth==(int(l.split('_')[0])<=0),'curve sign')
                    need((not cert and not px) if route=='identity' else (cert==px==ok==truth),'curve verdict')
                    need(not m or h==m,'curve margins')
                    l+='_atlas'+str(int(cert))+'_simplex'+str(int(px))+'_feasible'+str(int(truth))
                wr.writerow([s,ident(t,r),t,l,int(ok),route,peak,sha(dump(m)),pack(z)])
                n+=1
            print(s,n,flush=True)
if __name__=='__main__':audit(sys.argv[1])
