"""Exact checks for the plain centered proof. No policy import or run."""
import ast
from hashlib import sha256
from math import factorial, comb
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'post/centered.py': '085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707',
    'scripts/series.py': '25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f',
    'scripts/series.bin': 'b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6',
    'scripts/wide.py': '71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99',
    'scripts/desktop.py':'c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250',
    'scripts/geometry.py':'25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a',
    'scripts/limbs.py':'78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73',
}
FIRST = [84,92,99,105,110,114,117,120,122,124,126,128,129,131,132,133,134,136,
         137,138,139,139,140,141,142,143,143,144,145,145,146,147,147,148,148,149,149]
EDGE = 1<<2250


def need(ok):
    if not ok:
        raise ArithmeticError('centered review assertion')


def orders():
    for name,hashcode in PINS.items():
        need(sha256((ROOT/name).read_bytes()).hexdigest() == hashcode)
    tree = ast.parse((ROOT/'post/centered.py').read_bytes())
    raw = next(ast.literal_eval(n.value.args[0]) for n in tree.body
               if isinstance(n,ast.Assign) and n.targets[0].id=='ORDERS')
    need(raw==[0]*3+[min(168,2*(820//e)) for e in range(3,42)])
    for ell,m in enumerate(raw[3:],3):
        s = m.bit_length()-1
        need(40<=m<=168 and m%2==0 and m*ell<=1640)
        need(601+m*ell<=2241 and 601+(m+1)*ell-s<=2277)
        need((m+1)*((m+2)*(1<<64)-6) > ((m+2)<<s)*(1<<64))
        if ell<=20:
            need(factorial(m) << (61*(m+1)+s) > 1<<5261)
    need((EDGE<<64)-(1<<2241)>EDGE and EDGE<<64>1<<2277)
    need((EDGE*168<<149)+(1<<2241)<1<<2407)
    return raw


def ratio(d,a,k,m,adapt=False):
    # Exact fraction E_i + lambda U_i, returned as two integers.
    p,b,g = (4,296,2) if d==6 else (12,601,7)
    power = min(k,p*g) if adapt else p*g
    need(k>=power)
    den = factorial(p-1)<<power
    area_den = 1<<(2*(p-1)+k*p)
    area_num = (d*factorial(d)**p*a**((d+1)*p)) << (b+1)
    u_num = factorial((d+1)*p-1) << (1+k*d*p)
    ell = (6*a).bit_length()
    lam_den = (1<<4450 if d==6 else
               factorial(m)<<((m+1)*(k-ell)+(m.bit_length()-1)-603))
    return area_num*lam_den+u_num*area_den, den*area_den*lam_den


def ticks(order):
    for d,g in [(6,2),(12,7)]:
        products = [factorial(j)*factorial(d-j) for j in range(d+1)]
        need(min((v&-v).bit_length()-1 for v in products)==g)
        need(all(factorial(r+1)*factorial(d-r)<=factorial(d) for r in range(d)))
    need(5*(1<<(133+160)) < 1<<296 and 401*(1<<(2*136+320)) < 1<<601)
    need(2*(1<<(42+11+136+160)) == 1<<(4800-4450))
    # At a=75,k=149 the margin error estimate E alone already exceeds 1.
    need((12*factorial(12)**12*75**156 << 602) >
         (factorial(11) << (84+22+149*12)))
    starts = []
    signed = {0}
    ratio_ppm = {6:0,12:0}
    extra = []
    for a in range(1,75,2):
        accepted = []
        ell = (6*a).bit_length()
        m = order[ell]
        need(m==168)
        for k in range(64+(a-1).bit_length(),150):
            both = {d:ratio(d,a,k,m,adapt=k<84) for d in (6,12)}
            if not all(n<b for n,b in both.values()):
                continue
            if k<84:
                extra.append([a,k])
                continue
            for d,(n,b) in both.items():
                ratio_ppm[d] = max(ratio_ppm[d],(10**6*n+b-1)//b)
            accepted.append(k)
            t = a<<(149-k)
            need(0<t<=1<<85 and t not in signed)
            signed.update((t,-t))
        need(accepted==list(range(accepted[0],150)))
        starts.append(accepted[0])
    need(starts==FIRST)
    need(len(signed)==1369 and extra==[[1,81],[1,82],[1,83]])
    return dict(odd_a_1_to_73_first_k=starts,positive=684,signed_plus_zero=len(signed),
                highest_ratio_ppm_ceiling=ratio_ppm,
                optional_min_divisor_extra_pairs=extra)


def identities(order):
    # Compare an unbounded direct expansion to the paired, clipped identities.
    # Inputs here are synthetic signed powers of X-1 and the zero polynomial.
    count = 0
    for ell,m in enumerate(order[3:],3):
        a = max(1,((1<<(ell-1))+5)//6)
        a += int(a%2==0)
        if (6*a).bit_length()!=ell:
            need(ell==4)
            continue
        k = 64+(a-1).bit_length()
        fac = [factorial(m)//factorial(i) for i in range(m+1)]
        cols = [sum(((j*a)**i*fac[i])<<(k*(m-i)) for i in range(m+1))
                for j in range(-6,7)]
        for power,sign in [(0,1),(1,-1),(6,1),(11,1),(12,-1),(0,0)]:
            f = [sign*(-1)**(power-j)*(comb(power,j)<<(600-power)) if j<=power else 0
                 for j in range(13)]
            exact = sum(c*z for c,z in zip(f,cols))
            x = sum(f)
            for r in range(1,m+1):
                y = sum((f[6+j]+(-1)**r*f[6-j])*(j*a)**r for j in range(1,7))
                need(abs(y)<1<<2241)
                x = min(EDGE,max(-EDGE,(x*r<<k)+y))
            need(x==min(EDGE,max(-EDGE,exact)))
            cut = sum(map(abs,f))<<((m+1)*ell-(m.bit_length()-1))
            need(int((x<<k)>cut)-int((x<<k)<-cut)==sign)
            count+=1
    return count


def work(order):
    basep = 4018-(506+688)+(286+176)
    basea = 4226-(632+645)+(357+165)
    p = max(basep+18+6*(m-1)+m for m in order[3:])
    a = max(basea+12+12+6+6*m for m in order[3:])
    phase = 1024+28*80+13*80+6*320+12*320+6*8+6*12+10*320
    need((p,a)==(4474,4509) and phase==13384 and phase<22896)
    need(20784+640<22896)
    return dict(products=p,adds=a,divmods=64,clamp_comparisons=2*max(order),
                add_budget_remaining=4522-a,product_budget_remaining=5158-p,
                series_phase_bytes=phase,rom_with_order_table=1298+len(order),
                logical_bytes=16727+1298+len(order)+22896)


if __name__=='__main__':
    order = orders()
    print(json.dumps(dict(status='PASS',scope='source pins, exact inequalities and identities only',
                          python=sys.version.split()[0],pins=PINS,orders_checked=len(order),
                          bounds=ticks(order),identities=identities(order),logical=work(order)),
                     sort_keys=True,indent=2))
