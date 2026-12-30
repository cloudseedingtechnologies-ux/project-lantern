"""Offline structural pilot and exact identities for the construction. No oracle."""
from hashlib import sha256
from pathlib import Path
from math import factorial
from fractions import Fraction as Rat
from runpy import run_path
import json
import sys

here=Path(__file__).resolve().parent
methods=run_path(str(here/'blind.py'))
origin=run_path(str(here/'design.py'))

def check(ok,msg):
    if not ok:
        raise ArithmeticError(msg)

def expansion(v,r):
    out=[]
    for k in range(33):
        z=Rat()
        for q,row in enumerate(v):
            if k<q:
                continue
            for j in range(-3,4):
                x=row[abs(j)]*(-1 if j<0 and (q+r)%2 else 1)
                z+=Rat(x*j**(k-q),factorial(k-q))
        out.append(z)
    return out

def conv(x,y):
    return [sum(x[j]*y[k-j] for j in range(k+1)) for k in range(33)]

def construction():
    e={}
    for name,r,which in [('A',10,0),('B',10,1),('U',12,0),('V',13,0),('Q',19,0),('P',20,0)]:
        v=methods[name]
        var,sols=origin['contact'](3,r,len(v)-1,r%2)
        check([v[i][j] for i,j in var]==sols[which][1],'template derivation')
        z=expansion(v,r)
        check(not any(z[:r]) and z[r]!=0 and (name=='A' or z[r]>0),'contact moments')
        e[name]=z
    s=origin['metric'](8)
    for ix,order in [(0,32),(1,30)]:
        w=methods['W'+str(ix)]
        d=methods['D'+str(ix)]
        rel=origin['rref']([r[:3] for r in s[4:6-ix]])[0][1]
        check(tuple(rel)==w,'mix derivation')
        check([15525*sum(a*b for a,b in zip(row[:3],w)) for row in s[:4]]==list(d),'mass derivation')
        a,b,p=e['A'],e['B'],e['P']
        m=expansion([d],0)
        E=[x-15525*(w[0]*y+2*w[1]*z+w[2]*v) for x,y,z,v in
           zip(conv(m,p),conv(a,a),conv(a,b),conv(b,b))]
        check(not any(E[:order]) and E[order]>0,'weighted contact')
    return True

def pilot():
    seed=bytes([0x96])*32
    z=methods['validate'](seed)
    h=sha256()
    total=0
    for family,i,t,rows in methods['cases'](seed):
        payload=json.dumps([t,sorted(rows)],separators=(',',':')).encode()
        total+=len(payload)
        h.update(sha256(payload).digest())
        D=[0]*7
        N=[[0]*64 for _ in D]
        for e,s,w,c in rows:
            b=s if t>=0 else 6-s
            mass=c*(2**(144+e))
            D[b]+=mass
            for j,v in enumerate(w):
                if v==0:
                    continue
                u=v%32768
                value=u if u<256 else (128+u%128)*2**(u//128-1)
                N[b][j]+=(-mass if v>=32768 else mass)*value
        check((D,N)==methods['bank'](t,rows),'independent decoder')
    check(z['ordered_keys_sha256']==h.hexdigest(),'key replay')
    z.update(pilot='structural only',seed_hex=seed.hex(),python=sys.version.split()[0],
             contacts_verified=True,wire_key_bytes=total,
             blind_sha256=sha256((here/'blind.py').read_bytes()).hexdigest())
    return z

if __name__=='__main__':
    construction()
    print(json.dumps(pilot(),sort_keys=True,indent=2))
