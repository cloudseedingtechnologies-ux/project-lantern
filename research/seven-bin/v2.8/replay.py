"""All labels, score oracles and archived evidence live outside engine.py."""
import sys,csv,lzma,json,io,hashlib
from pathlib import Path
from functools import lru_cache
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from engine import *
from checks import probes
from parent.signed import data
from parent import population,rotation,limit,challenge
from parent.ref import full
from parent.prior import panel
def sha(v):return hashlib.sha256(v).hexdigest()
def ident(T,r):return sha(panel.canonical(T,r))
def dump(x):return json.dumps(x,separators=(',',':')).encode('ascii')
def pack(w):return ''.join('%04x'%x for x in w)
def generate(study):
    if study=='pair':
        for i,v in enumerate(json.loads((base/'parent/evidence/limit.json').read_text())['witnesses']):
            yield study,'samecell',str(i),A,limit.rows(v['K'])
    elif study=='main':
        for g,f,l,t,r,_ in population.generate():yield g,f,l,t,r
        for f,l,t,r in challenge.cases():yield 'grid',f,l,t,r
    elif study=='rotated':
        for i,(*rest,r,t) in enumerate(rotation.generate()):yield study,'rotation',str(i),t,r
    elif study=='probe':
        for f,l,t,r in probes.cases():yield study,f,l,t,r
    else:raise ValueError(study)
def prior(s):
    src=base/'parent/evidence'
    if s=='main':
        for name in ['parent','new','grid']:
            with lzma.open(src/(name+'.csv.xz'),'rt') as f:
                for t in csv.DictReader(f):
                    yield t['key'],(t['nearest'],int(t['feasible']),int(t['projective_ok']),t['projective_words'])
    if s=='rotated':
        with lzma.open(src/'rotation.csv.xz','rt') as f:
            for t in csv.DictReader(f):yield t['key'],(t['words'],int(t['feasible']),int(t['projective']),None)
    if s=='pair':
        for t in json.loads((src/'limit.json').read_text())['witnesses']:
            yield t['key'],('0000'*63+'0001',int(t['complete']),0,None)
@lru_cache(None)
def independent(x):
    # All terms are summed directly at 1088 fractional bits, by two directions.
    u=v=l=h=1<<1088
    if x:
        for j in range(1,321):
            u=u*x//(j*A)
            v=-((-v*x)//(j*A))
            l+=u;h+=v
        need(v<=2,'guard')
        h+=1
    return l,h
def check_cover(T,tri,cols):
    l,h=independent(abs(T))
    (p,q),_,(r,s)=tri
    need(p<<1088<=q*l and s*h<=r<<1088,'rational containment')
    # Pooled nonnegative deficit certifies a simplex, verified independently.
    t=cols[0]
    need(t[0]==E and cols[1]==t,'base')
    err=0
    for j in range(1,7):
        need(cols[1+j]==tuple(x+(PAD if i==j and T else 0) for i,x in enumerate(t)),'axis')
        l,h=independent(abs(T)*j)
        need(t[j]<<125<=l<=h,'axis lower')
        err+=h-(t[j]<<125)
    need(err<=((PAD if T else 0)<<125),'simplex sum')
def dense_alt(bank,T,columns,words):
    # Alternative identity to the direct gate, applying the returned words.
    mass,*nn=zip(*(bank[::-1] if T<0 else bank))
    from collections import Counter
    vals=Counter((x,full._decode(z))for x,z in zip(nn,words))
    out=[]
    for weights in columns:
        D=sum(a*b for a,b in zip(mass,weights))
        m=0
        for (x,z),cnt in vals.items():
            n=sum(u*v for u,v in zip(x,weights) if u)
            m+=cnt*(100*(D*z)**2-(99*n-100*z*D)**2)
        need(m%99==0,'ball')
        out.append(m//99)
    return tuple(out)
def run(study,path):
    arm=Atlas((base/'evidence/atlas.bin').read_bytes())
    poly=Simplex((base/'evidence/simplex.bin').read_bytes())
    orig=Front();a=dict(prior(study));seen=set()
    header='study group family label key T rows tokens feasible nearest ref_bits old old_words old_iterations symbolic symbolic_words route slots iterations atlas_margin_hash atlas_minbits atlas_maxbits atlas_mask poly poly_words poly_margin_hash poly_minbits poly_maxbits poly_mask atlas_coeffbits poly_coeffbits atlas_sidebits poly_sidebits'.split()
    with open(path,'x') as out:
        wr=csv.writer(out,lineterminator='\n');wr.writerow(header)
        for i,(g,f,l,t,r) in enumerate(generate(study)):
            k=ident(t,r); need(k not in seen,'duplicate');seen.add(k)
            bank,d,n=data(r,t)
            w,p,m,u,tri,slots,its,route=arm.evaluate(bank,t)
            (z,q,b,v),cols=poly.evaluate(bank,t)
            w0,p0,it0=projective.audit(bank,t,orig.trip(t))
            need(route.startswith('pin') or ((w,p)==(w0,p0) and (its==it0 or (t==0 and its==0 and it0==3))),'common path')
            need(m==dense_alt(bank,t,projective._columns(*tri)[1:],w),'margin A')
            need(b==dense_alt(bank,t,cols[1:],z),'margin B')
            check_cover(t,tri,cols)
            nearest,ok,bits=full.solve(r,t)
            if study!='probe':
                wn,y,h,wo=a.pop(k)
                need((wn,y,h)==(pack(nearest),ok,p0) and (not wo or wo==pack(w0)),'parent')
            for test,words in [(p,w),(q,z),(p0,w0)]:
                need(not test or ok,'wrong delivery')
                if test and words!=nearest:
                    # Always preserve the returned words, even on differing nearest ties.
                    from collections import Counter
                    vec=Counter(n);mapp={}
                    for key,x in zip(n,words):need(mapp.setdefault(key,x)==x,'same vector')
                    poly_z=full._margin(d,vec,[full.M+(-(x&32767) if x>>15 else x)for x in mapp.values()])
                    dp=192
                    if any(poly_z):
                        while True:
                            val,rad=full._evaluate(poly_z,full._powers(abs(t),dp))
                            if abs(val)>rad:break
                            dp*=2;need(dp<=12288,'unresolved')
                        need(val>=0,'wrong alternate')
            def sig(y):
                return [sha(dump(y)),min(map(abs,y)).bit_length(),max(map(abs,y)).bit_length(),sum((a>=0)<<j for j,a in enumerate(y))]
            line=[study,g,f,l,k,t,len(r),sum(s[3] for s in r),int(ok),pack(nearest),bits,int(p0),pack(w0),it0,int(p),pack(w),route,slots,its,*sig(m),int(q),pack(z),*sig(b),u['max_coefficient_bits'],v['max_coefficient_bits'],u['max_side_bits'],v['max_side_bits']]
            need(len(line)==len(header),'len')
            wr.writerow(line)
            if i%1000==0:print(study,i,flush=True)
    need(not a and len(seen)==dict(main=8036,rotated=768,pair=2,probe=1152)[study],'coverage')
    print('PASS',study,len(seen))
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
