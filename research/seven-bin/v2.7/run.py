"""Generate complete decisions, score only after proposals, compare all raw words."""
import os,sys,hashlib,csv,io,lzma,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from signed import *
from finish import finish
from checks import projective
from ref import full
from prior.checks import reread
from population import generate,panel
from challenge import cases
sys.path.insert(1,str(Path(__file__).resolve().parent/'prior'))
from extension import Composed
def pack(w):return ''.join('%04x'%x for x in w)
def enc(v):return hashlib.sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
def actual(rows,T,w):
    d,n=full._collect(rows,T)
    lookup={};s=abs(T)
    for vec,a in zip(n,w):
        need(lookup.setdefault(vec,a)==a,'coordinate')
    v=full._margin(d,Counter(n),[full.M+(-(x&32767) if x&32768 else x) for x in lookup.values()])
    if not any(v):return True
    p=192 if T else 0
    while True:
        m,r=full._evaluate(v,full._powers(s,p))
        if abs(m)>r:return m>0
        need(p,'zero')
        p*=2
def iterate(choice):
    if choice=='grid':
        for f,l,t,r in cases():
            yield choice,f,l,t,r,hashlib.sha256(panel.canonical(t,r)).hexdigest()
        return
    for rec in generate():
        if rec[0] in ('development','transfer','legacy'):
            if choice=='parent':yield rec
        elif choice=='new':yield rec
def run(choice,file):
    front=Front()
    old=Composed(10);old.radius=14
    ref={}
    if choice=='parent':
        where=Path(__file__).resolve().parent/'prior/evidence/ledger/tight.csv.xz'
        with lzma.open(where,'rt') as f:ref={r['key']:r for r in csv.DictReader(f)}
    names='group family label key tick total rows feasible nearest old_ok old_words projective_ok projective_words steps corrected corrected_words symmetric unshifted multiplicity delta l184 c184 h184 margin_sign interval_lo interval_hi polynomial_sha nearest_proof final_ok final_words bits rounds comparisons stripped gcd_steps gcd_peak plain_bits plain_rounds referee_bits'.split()
    with Path(file).open('x') as out:
        writer=csv.writer(out,lineterminator='\n');writer.writerow(names)
        for i,(group,fam,detail,T,rows,key) in enumerate(iterate(choice)):
            # Boundary cases, historical and stress panels always use the same code.
            bank,d,n=data(rows,T)
            need(bank==data(rows[::-1],T)[0],'permutation')
            trip=front.trip(T)
            x0=old.bracket(T)[0]
            v0,m0=reread.reread(rows,T,x0)
            v1,p1,steps=projective.audit(bank,T,trip)
            q=surface(d,n,T,trip)
            w,f,s,m,interval=q
            sym=sign_test(f,T,trip,184,'symmetric')[0]
            no_shift=(rn(trip[1],1<<24)<<24)
            # Delete the direction and use a full, symmetric radius of 1 original tick.
            plain_trip=(max(Q,no_shift-(1<<24)),no_shift,min(3*Q,no_shift+(1<<24)))
            plain=sign_test(f,T,plain_trip,184)[0]
            z,ok,meta=finish(d,n,T,trip,q)
            alt,b,ab=finish(d,n,T,trip,q,False)
            need((z,ok)==(alt,b),'adaptive methods')
            # Independent direct Taylor lower/upper sum at high precision.
            x=abs(T);scale=1<<384
            a=h=u=v=scale
            for j in range(1,133):
                u=u*x//(j*A);v=up(v*x,j*A);a+=u;h+=v
            h+=int(T!=0)
            need(trip[0]<<200<=a<=h<=trip[2]<<200,'184 enclosure')
            nearest,feasible,bits=full.solve(rows,T)
            need((z,ok)==(nearest,feasible),'nearest or verdict')
            test=s is not None and s>=0
            valid=feasible if w==z else actual(rows,T,w)
            if s is not None:need(test==valid,'fixed')
            for a,v in [(min(m0)>=0,v0),(p1,v1),(test,w),(sym!=None and sym>=0,w),(plain!=None and plain>=0,w)]:
                need(not a or feasible and (v==nearest or actual(rows,T,v)),'false certificate')
            need(sym is None or (sym>=0)==valid,'symmetric')
            need(plain is None or (plain>=0)==valid,'coarse')
            if ref:
                oldrow=ref.pop(key)
                need((oldrow['radix_words'],oldrow['radix_pass'],oldrow['nearest'],oldrow['feasible'])==
                 (pack(v0),str(int(min(m0)>=0)),pack(nearest),str(int(feasible))),'parent pin')
            rec=[group,fam,detail,key,T,sum(r[3] for r in rows),len(rows),int(feasible),pack(nearest),int(min(m0)>=0),pack(v0),int(p1),pack(v1),steps,int(test),pack(w),int(sym!=None and sym>=0),int(plain!=None and plain>=0),m,trip[1]-no_shift,*trip,'?' if s is None else s,*interval,enc(f),int(w==nearest),int(ok),pack(z),*meta,*ab[:2],bits]
            need(len(rec)==len(names),'fields');writer.writerow(rec)
            if i%500==0:print(group,i,flush=True)
    need(not ref and i+1=={'parent':6479,'new':1362,'grid':195}[choice],'population')
    print('PASS',choice,i+1,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
