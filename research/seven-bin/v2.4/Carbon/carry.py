"""Source-level prediction for the scaled-product carry in 439. No native code runs."""
from fractions import Fraction as F
from pathlib import Path
import sys,struct,json,hashlib,math
src=next(Path(sys.argv[1]).glob('439*'))
def check(ok):
    if not ok:raise ArithmeticError()
check(hashlib.sha256(src.read_bytes()).hexdigest()=='93b947bd5efdd281578813864468480d46089df730bd18fedb465c640deb2ba6')
def pw(i):return F(2)**i
def hex64(x):
    check(F(float(x))==x)
    return struct.pack('>d',float(x)).hex()
def exp(x):
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<pw(e):e-=1
    return e
def pack(x,direction,correct=False):
    # Exact rational operation at the scale of this witness only.
    if x==0:return F(0)
    neg=x<0;x=abs(x)
    lsb=max(-1074,exp(x)-52)
    u=x/pw(lsb)
    if direction=='nearest':sig=round(u)
    elif (direction=='down')==neg:sig=math.ceil(u)
    else:sig=math.floor(u)
    if (lsb>-1074 or correct) and sig==1<<53:
        sig>>=1;lsb+=1
    if lsb==-1074 and sig<1<<52:y=sig*pw(lsb)
    else:y=((1<<52)+(sig% (1<<52)))*pw(lsb)
    return -y if neg else y
u=pw(-1074)
a=pw(-27);mu=1-a
v=(1+a)*pw(-1021)
target=mu*v
check(target==(pw(53)-F(1,2))*u)
# Exact zero displacement and zero within-bucket radius. Extra bucket normalizes D.
D=mu+a
lo=pack(target,'down');hi=pack(target,'up')
check(lo>hi and D==1)
n=pack(pack(lo+hi,'nearest')/2,'nearest')
r1=pack(hi-n,'up');r2=pack(n-lo,'up')
r=r1 if r1>r2 else max(r2,0)
check(r1<r2<0 and r==0 and n==3*pw(-1023))
z=pack(n/D,'nearest')
fd=87-exp(D);fv=min(95-exp(z),183-fd-exp(n))
def integer(x):
    check(x.denominator==1)
    return x.numerator
Dhat=integer(D*pw(fd));Nhat=integer(n*pw(fd+fv));Zhat=integer(z*pw(fv))
X=(99*Nhat-100*Dhat*Zhat)**2
W=100*Dhat**2*Zhat**2
check(W>=X and W.bit_length()<=512 and (W-X)**2<2**1024)
err=abs(z-target)/target
check(err>F(1,10) and err==(pw(52)-1)/(pw(54)-1))
check(pack(target,'up',True)==pw(-1021)==pack(target,'nearest',True))
check(pack(-target,'down',True)==-pw(-1021))
# Independently compare 198 positive, negative and exact carry-rounding decisions.
nchecks=0;ndiff=0
for i in range(-16,17):
    for sign in (-1,1):
        x=sign*(pw(53)+F(i,4))*u
        for mode in ('up','down','nearest'):
            y=float(x)
            if y<x and mode=='up':y=math.nextafter(y,math.inf)
            if y>x and mode=='down':y=math.nextafter(y,-math.inf)
            check(pack(x,mode,True)==F(y))
            ndiff+=int(pack(x,mode)!=F(y));nchecks+=1
out=dict(type='static source model only',native=False,cli_input='Q 1 1 0 '+' '.join(hex64(t) for t in (0,0))+' 2 0 '+' '.join(hex64(t) for t in (mu,0,0,v))+' 0 '+' '.join(hex64(t) for t in (a,0,0,0)),
    true_D=1,true_N_over_min_subnormal=str(target/u),product_lo=hex64(lo),product_hi=hex64(hi),
    correct_hi=hex64(pw(-1021)),Nbar=hex64(n),r0=0,proposed_FP64=hex64(z),F_D=fd,F_v=fv,
    W_over_X=str(F(W,X)),estimated_M4=True,estimated_M5=True,relative_error=str(err),
    exact_tolerance='1/10',valid=False,local_packer_checks=nchecks,old_differences=ndiff,
    corrected_packer_differences=0)
print(json.dumps(out,indent=2,sort_keys=True))
