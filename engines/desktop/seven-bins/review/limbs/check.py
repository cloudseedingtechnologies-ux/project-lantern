"""Audit exact constants in the mathematical review. No candidate execution or test data."""
from fractions import Fraction as Q
from hashlib import sha256
from math import factorial
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]
PIN={
    "limbs.py":"78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73",
    "desktop.py":"c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250"
}
COUNT={}

def need(cond,group):
    if not cond:
        raise ArithmeticError(group)
    COUNT[group]=COUNT.get(group,0)+1

def audit():
    for path,pin in PIN.items():
        need(sha256((ROOT/'scripts'/path).read_bytes()).hexdigest()==pin,'source')
    m=90
    A=1<<149
    U=1<<133
    V=1<<136
    M=1<<160
    S=1<<3360
    H=1<<1120
    R=1<<32
    B=1<<1680
    G=1<<600
    err=1<<42
    # Offline image checked independently, using forward coefficient divisions.
    mu=Q(11,4)
    need(sum(Q(1,factorial(j)) for j in range(4))+Q(5,4*24)<mu,'exp')
    need(mu**6<433 and mu**12<2**18,'exp')
    need(S==H**3==B**2 and A<H and B>H,'radix')
    need(factorial(m+1)*R**(m+1)>2*S,'exp')
    need(3*(2*m+2)*R<err,'exp')
    header=b'LS02'+(1120).to_bytes(2,'big')+bytes([90,32,42,12,149,64,7,10,99,100])
    c=S//R
    words=[]
    for i in range(1,m+1):
        need(c==S//(factorial(i)*R**i),'coefficient')
        c,w=divmod(c,(i+1)*R)
        need(w<2**40,'coefficient')
        words.append(w.to_bytes(5,'little'))
    image=header+b''.join(reversed(words))
    need(len(image)==466 and c==0,'coefficient')
    for j in range(1,13):
        need(j*mu**(j-1)*(err+1)<(1<<62),'power 12')
        if j<=6:
            need(j*mu**(j-1)*(err+1)<(1<<53),'power 6')
            need(j*err+j-1<7*err,'relative')
    delta=Q(err,S)
    tau=V*delta
    xi=Q(V*V*(1<<64),S)
    need(8*xi==Q(1,1<<3021) and tau==Q(1,1<<3182),'gaps')
    E=Q(351,100)*tau
    need(7*tau/(2*(1-7*delta))<E,'perturbation')
    need(Q(U+1,H*H)+E<Q(1,1<<2105),'high ratio')
    need((2+Q(1,128))*U+2*U<8*U,'midpoint')
    need((1<<349)<H and (1<<349)<S//2,'midpoint')
    need(Q(11,10)*2*E<xi/8 and 2*Q(49,100)+2*E<1,'coverage')
    need(Q(1,10)+xi/8<Q(101,1000),'coverage')
    need(200*Q(351,100)*Q(201,899)/(1-7*delta)**2<160,'penalty')
    need(8192*tau*V/Q(49,100)**2<xi,'penalty')
    a=Q(1101,1000)
    need((99+Q(200,V)+Q(100,V*V))*a*a<121,'near')
    near=Q(5,4)*121
    need(near==Q(605,4),'near')
    need(Q(63,8)*(20-100*Q(63,8)*xi)>near,'coverage')
    need(8*20>near+1,'coverage')
    need((Q(5,4)*401/Q(49,100)**2+1)*xi<Q(201,10000),'far')
    # Carry and magnitude bounds for arbitrary valid mass, all powers of two classes.
    need((H*91+91)*R<2**1160,'series width')
    need(5*H**2*A+2*A<2**2392,'series width')
    need(4*(H<<18)**2<2**2279,'weight width')
    need(64*(U*M)**2==2**592<G//2,'gram width')
    need((2**592+G//2)*(1+G+G**2+G**3)<G**4,'gram width')
    need(401*V**2*M**2<1<<601,'coefficient width')
    need((1<<601)*(1<<12)==1<<613,'shift width')
    need(((1<<601)<<64)==1<<665,'interval width')
    need((1<<601)*B*((1<<18)+1)<1<<2300,'interval width')
    need((1<<601)*B+(1<<665)<1<<2282,'interval width')
    need(42+146+136+2*169==662<668,'penalty width')
    for r in range(161):
        t=1<<r
        need(433*t*H**2<1<<2409,'mass width')
        need(433*t*H**2*U+1<1<<2542,'numerator width')
        need(5*433*t*H**2*U+5*U+4<1<<2545,'midpoint width')
        need(U*t*H<=1<<1413 and 5*U*H<1<<1256,'low width')
        need((5*U*t)<<53<(1<<(189+r)),'guard')
    return dict(source_sha256=PIN,offline_image_sha256=sha256(image).hexdigest(),
        image_bytes=len(image),integer_checks=COUNT,success=True,
        statement='Rational constants and inequalities only. No candidate calls or input records.',
        sufficient_gap_pow2=-3021,source_operand_limit_bits_signed=2560)

if __name__=='__main__':
    print(json.dumps(audit(),indent=2,sort_keys=True))
