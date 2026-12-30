"""Second interpolation check. Rebuild the ordinary 6,489 Desktop bank slots,
not the pair encodings. Use only the scalar keys and selected slots to recover
each distinct key's mass and 64 weighted value totals. No query or label input.
"""
import hashlib,math,os,struct,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import blocks,triples,portfolio,keys_for,need,ROOT,twins,panel
from bank import Bank
from latent import coeffs

E6=triples(6)
E4=triples(4)

def solve_exact(rows,packed):
    # Work in Z on whole packed integers. Divide only after an exact divisibility
    # check. There is no fixed-size truncation or lane arithmetic during the solve.
    for c in range(len(rows)):
        p=next((p for p in range(c,len(rows)) if rows[p][c]),None)
        need(p is not None,'missing pivot')
        if p!=c:
            rows[p],rows[c]=rows[c],rows[p]
            packed[p],packed[c]=packed[c],packed[p]
        y=rows[c][c]
        for r in range(c+1,len(rows)):
            x=rows[r][c]
            if not x: continue
            g=math.gcd(x,y)
            i,j=y//g,x//g
            rows[r]=[i*a-j*b for a,b in zip(rows[r],rows[c],strict=True)]
            packed[r]=i*packed[r]-j*packed[c]
            g=math.gcd(*rows[r])
            if g>1:
                need(packed[r]%g==0,'inconsistent integer system')
                rows[r]=[x//g for x in rows[r]];packed[r]//=g
    values=[0]*len(rows)
    for c in reversed(range(len(rows))):
        num=packed[c]-sum(a*b for a,b in zip(rows[c],values,strict=True))
        q,r=divmod(num,rows[c][c])
        need(r==0,'nonintegral result')
        values[c]=q
    return values

def unpack65(v):
    ns=1<<128
    values=[]
    for _ in range(65):
        x=v%ns
        if x>=ns//2:x-=ns
        v=(v-x)//ns
        values.append(x)
    need(v==0 and 0<values[0]<=1024 and all(abs(q)<=16*values[0] for q in values[1:]),'decoded range')
    return values

def derive(keys):
    groups={None:[(i,1) for i,key in enumerate(keys)]}
    for i,(major,minor) in enumerate(keys):
        for j,x in enumerate(minor):
            if x:
                h=j+(61 if x>0 else 122)
                groups.setdefault(h,[]).append((i,8 if abs(x)==4 else abs(x)))
    seq=blocks(keys,include_work=True)
    if any(len(ids)!=len(slots) for _,ids,slots in seq):return None
    basis=[];found=set();use=set()
    for h,ids,slots in seq:
        nz=groups[h];need({i for i,_ in nz if i not in found}==set(ids),'non-triangular')
        use.update(ids)
        current={i:col for col,i in enumerate(ids)}
        rows=[]
        for slot in slots:
            which=slot if h is None else 84+slot*183+h
            p,q,r=(E6 if h is None else E4)[slot]
            active=[0]*len(ids);early=[]
            for i,coeff in nz:
                x,y,z=keys[i][0]
                f=coeff*x**p*y**q*z**r
                if not f:continue
                if i in found: early.append((i,f))
                else:active[current[i]]=f
            rows.append((which,active,early))
        found.update(ids);basis.append((ids,rows))
    need(len(use)==len(keys) and len({j for _,b in basis for j,_,_ in b})==len(keys),'incomplete basis')
    return basis

def decode(basis,moments):
    v={}
    for ids,rows in basis:
        matrix=[];packed=[]
        for j,t,earlier in rows:
            matrix.append(t)
            packed.append(moments[j]-sum(v[i]*x for i,x in earlier))
        for i,r in zip(ids,solve_exact(matrix,packed),strict=True):v[i]=r
    return [unpack65(v[i]) for i in range(len(v))]

def reference(keys,rows):
    tab={k:[0]*65 for k in keys}
    for a,b,v,m in rows:
        row=tab[(a,b)]
        row[0]+=m
        for j,x in enumerate(v,1):row[j]+=m*x
    return [tab[k] for k in keys]

def main():
    poly=coeffs(ROOT/'sources')
    cases=[];seen=set();sets=set()
    for tag,series,_ in portfolio():
        for sid,rs,qs in series:
            keys=keys_for(rs);basis=derive(keys);need(basis is not None,'rank')
            bank=Bank(rs,poly,rule='none',dictionary='base')
            need(len(bank.blobs)==6489,'source slots')
            selected={j:bank.blobs[j] for _,a in basis for j,_,_ in a}
            values=decode(basis,selected)
            expected=reference(keys,rs)
            need(values==expected,'incorrect mass or coordinate')
            digest=hashlib.sha256(b''.join(struct.pack('>65h',*t) for t in values)).hexdigest()
            cases.append(dict(key=sid,tag=tag,moments=len(selected),totals_sha256=digest))
            sets.add(keys);seen.add(tuple(sorted(rs)))
    blocked=0
    for rs in [twins(k,1,layout='unit') for k in (7,8)]+[rows for _,_,rows,_ in panel()]:
        need(derive(keys_for(rs)) is None,'missing refusal');blocked+=1
    total=sum(c['moments'] for c in cases)
    need(len(cases)==168 and blocked==14,'incomplete coverage')
    summary=dict(presentations=len(cases),distinct_weighted_streams=len(seen),distinct_key_sets=len(sets),
           key_totals=total,coordinates=total*64,refused_deficient_controls=blocked)
    print(json.dumps(dict(summary=summary,cases=cases),indent=2,sort_keys=True))

if __name__=='__main__':main()
