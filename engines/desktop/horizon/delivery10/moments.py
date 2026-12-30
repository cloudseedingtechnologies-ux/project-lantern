"""Independent moment enumeration and raw adversarial probes, post-design."""
from pathlib import Path
from math import comb
import sys,json,runpy
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'horizon10'))
import tensor,moment,compact,polar,repair,inputs,hybrid
from spectrum import Meter,need,old,sha
from assay import truth
def check_form(ss):
    m=Meter(100000000)
    co=tensor.form(m,ss)
    z=[]
    for d in range(33):
        z=[comb(d,j)*sum(x**(d-j)*y**j*r for x,y,r in ss) for j in range(d+1)]
        if any(z):break
    if not any(z):z=[]
    need(co==z,'form disagreement')
    a=tensor.roots(m,z)
    want=[(u,v) for u,v in moment.RAYS if z and sum(t*u**(len(z)-j-1)*v**j for j,t in enumerate(z))==0]
    need(a==want,'direction disagreement')
    return len(z)-1,len(a),m.credits,m.width,m.mul_width
def cliff(d,start=-498):
    g=runpy.run_path(str(D/'budget480/deliver/contact.py'))
    raw=[((x*15+y)//4,(x*15+y)%4,*v)for x,y,*v in g['rows'](start,True)]
    x,y=divmod(start,4)
    for k in range(6):
        raw.remove((x,y,64,0,0,0))
        t=(-1)**k*comb(d,k)
        raw.append((x+k,y-4*k,64,t,-t,0))
    return raw
def checks():
    tests=[]
    for d in range(1,34):
        s=[(i-16,i%3,(-1)**i*comb(d,i))for i in range(d+1)]
        tests.append(check_form(s))
        tests.append(check_form([(i-16,0,(-1)**i*comb(d,i))for i in range(d+1)]))
        tests.append(check_form([(0,i-16,(-1)**i*comb(d,i))for i in range(d+1)]))
    # Univariate binomial arrays at high d can exceed physical row bounds.
    # A mixed-product identity exercises nontrivial projective roots.
    for a,b in ((1,1),(3,4),(5,9),(10,10),(16,16)):
        terms=[(i,j,(-1)**(i+j)*comb(a,i)*comb(b,j))for i in range(a+1)for j in range(b+1)]
        tests.append(check_form(terms))
    for a,b in ((3,1),(5,7),(11,2)):
        u=[(i,i,(-1)**i*comb(a,i)) for i in range(a+1)]
        v=[(i,-i,(-1)**i*comb(b,i)) for i in range(b+1)]
        s=[(x+u0,y+v0,j*k)for x,y,j in u for u0,v0,k in v]
        tests.append(check_form(s))
    return tests
def main():
    rows=[]
    for i in range(1,6):
        r=cliff(i)
        s=compact.make(old.pack(r))
        x=moment.add(s);y=polar.add(s);z=tensor.add(s)
        ref,k,p,zero,ties=truth(r,(4,1))
        need(p=='POSSIBLE'and k==(0x3f00,0x8000,0,0),'nearest')
        out=[]
        for v in (x,y,z):
            result=repair.ask(v.seal,4,1)
            need(ref.check(result['words'])[0]=='PASS'and(result['words']==k or result['uncertain']),'ambiguity')
            out.append([v.proofs,v.fee,v.width,result['words'],result['uncertain'],result['credits']])
        need(out[-1][3]==k and not out[-1][4],'new search')
        rows.append([i,s.raw,out])
    print(json.dumps(dict(form_check=checks(),physical=rows),sort_keys=True,indent=2))
if __name__=='__main__':main()
