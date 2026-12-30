"""Independent arithmetic audit. No reader imports, no challenge files."""
from fractions import Fraction as F
from hashlib import sha256
from math import comb, factorial
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'series.py':'25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f',
    'series.bin':'b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6',
    'wide.py':'71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99',
    'wide.bin':'325e2362acf35fb863e34a118034660a2c423a140abe5c2fdd64fcd55ee766a0',
    'desktop.py':'c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250',
    'geometry.py':'25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a',
    'limbs.py':'78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73',
}
S, V, LIMIT = 1<<4800, 1<<136, 1<<2250
alpha, xi = F(V,S), F(V*V<<64,S)


def need(ok):
    if not ok:
        raise ArithmeticError('series review mismatch')


def image():
    data = {k:(ROOT/'scripts'/k).read_bytes() for k in PINS}
    need(all(sha256(data[k]).hexdigest()==v for k,v in PINS.items()))
    # Forward Euclidean quotients from C1=S, independent of descending provisioner.
    c = S
    rs = []
    for i in range(2,73):
        c,r = divmod(c,i)
        need(c == S//factorial(i))
        rs.append(r)
    need(c.bit_length()==4456 and S//factorial(73)>0)
    direct = bytes.fromhex('4c583034485040100000000000000000')+c.to_bytes(560,'little')+bytes(reversed(rs))
    need(len(direct)==647 and data['wide.bin']+direct==data['series.bin'])
    hi,lo = int.from_bytes(direct[316:576],'little'),int.from_bytes(direct[16:316],'little')
    need((hi<<2400)+lo==c and hi.bit_length()==2056)
    return len(data['series.bin'])


def constants():
    t = F(1,1<<64)
    tail = 2*S*t**73/factorial(73)
    need(tail < F(1,1<<221))
    need(tail + (1+t)/(1-t) < F(1001,1000))
    for j in range(1,7):
        need(F(1001,1000)*j+j-1 < 12)
    ec = F(6*S,S-12)
    need(ec<F(601,100))
    need(1/(81*(1-12*t/82)) < F(1,64))
    gap = 149
    cases = 0
    for a in range(1,65536,2):
        kmin = 64+(a-1).bit_length()
        ell = (12*a).bit_length()
        need(kmin<=149 and 4<=ell<=20 and kmin-ell>=60)
        gap = min(gap,kmin-ell)
        cases += 1
    need(gap==60 and factorial(80)>1<<394)
    need(81*60+6+394==5260)
    need(601+80*20==2201 and 601+81*20-6==2215)
    need((LIMIT<<64)-(1<<2201)>LIMIT and LIMIT<<64>1<<2215)
    need((80*LIMIT<<149)+(1<<2201)<1<<2406)
    need((LIMIT<<149)==1<<2399)
    need(4*(1<<2400)*(1<<149)+(1<<150)<1<<2552)

    rho = F(101,1000)
    near = (1+rho)**2*(99+F(200,V)+F(100,V*V))
    need(near<121 and 2*121*V*V < 1<<280)
    need(2*401*V*V/F(49,100)**2 < 1<<284)
    need(alpha==F(1,1<<4664) and xi==F(1,1<<4464))
    need(2*ec*alpha/F(10,11)<F(1,1000))
    loss = 2*ec*F(201,1000)**2/8
    need(loss<F(61,1000) and 10-25*alpha-100*loss>3)
    need(3*alpha>F(1,1<<4980))
    h = F(1,1<<4984)
    need(h*(20-100*h)>F(1,1<<4980))
    split = F(49,10)
    need(2*(F(1,2)-rho*split-ec*alpha)>F(1,100))
    need(100*(1<<349)<S)
    width = (1+F(13,1<<22))*(99/split**2+200*(1+rho)/(V*split)+100*(1+rho)**2/V**2)
    need(width<F(413,100))
    need(8192*F(V<<42,S)*V/F(49,100)**2 < xi/100)
    need(width+F(1,100)<5 and 20*xi/4==5*xi)
    need(2000*xi<100*rho**2-1)
    return dict(odd_numerators=cases,min_k_minus_ell=gap,
                small_yes_gap_power=-4665,small_no_gap_power=-4466,
                small_nearest_flag_gap_power=-4984)


def algebra():
    # Compare bounded recurrences with a direct, fully expanded Taylor polynomial.
    # These synthetic functions are identities or signed powers of X-1.
    count = zeros = positive = negative = 0
    fac = [factorial(80)//factorial(j) for j in range(81)]
    for a,k in [(1,64),(1,149),(65535,80),(65535,149),(37,71)]:
        cols = [sum(((j*a)**i*fac[i])<<(k*(80-i)) for i in range(81))
                for j in range(13)]
        for degree in range(13):
            for sg in (-1,0,1):
                f = [sg*((-1)**(degree-j)*comb(degree,j)<<(600-degree)) if j<=degree else 0
                     for j in range(13)]
                exact = sum(x*y for x,y in zip(f,cols))
                x = sum(f)
                for m in range(1,81):
                    u = sum(f[j]*(a*j)**m for j in range(1,13))
                    need(abs(u)<1<<2201)
                    x = max(-LIMIT,min(LIMIT,(x*m<<k)+u))
                need(x==max(-LIMIT,min(LIMIT,exact)))
                cutoff = sum(map(abs,f))<<(81*(12*a).bit_length()-6)
                vote = int((x<<k)>cutoff)-int((x<<k)<-cutoff)
                need(vote==sg)
                positive += vote==1
                negative += vote==-1
                zeros += vote==0
                count += 1
    return dict(cases=count,positive=positive,negative=negative,open=zeros)


def resources():
    p = 4018-(4*126+2)-16*43+(4*71+2)+16*11+12+80*13
    a = 4226-(5*126+2)-15*43+(5*71+2)+15*11+12+12+80*12
    need((p,a)==(4338,4455) and p<=5158 and a<=4522)
    live = 1024+28*80+13*80+6*320+12*320+12*4+10*320
    need(live<22896 and 20784+640<22896)
    return dict(products=p,adds=a,rounding_divmods=64,clamp_comparisons=160,
                series_phase_bytes=live,scratch_bytes=22896,
                total_logical_bytes=16727+1298+22896)


if __name__=='__main__':
    print(json.dumps(dict(status='PASS',scope='source pins, ROM and synthetic identities only',
                          python=sys.version.split()[0],sha256=PINS,image_bytes=image(),
                          bounds=constants(),algebra=algebra(),logical=resources()),
                     indent=2,sort_keys=True))
