"""Independent integer bounds for Q344 factors, mass approximation and workspace."""
from math import factorial,comb
from fractions import Fraction
from itertools import product
from hashlib import sha256

S=1<<344


def require(p,s):
    if not p:
        raise ArithmeticError(s)


def integer(data,i,n,signed=False):
    return int.from_bytes(data[i:i+n],"little",signed=signed)


def table(buf,H):
    # All split products are rechecked by an unrelated exponential enclosure.
    weight=H["oracle"]["_weight"]
    W={h:weight(h,384) for h in range(-2048,2049)}
    centers={}
    for h,(lo,hi) in W.items():
        p,q=divmod(h,64)
        x=integer(buf,(p+32)*44,44)
        y=integer(buf,(q+65)*44,44)
        z=(x*y)//S+29
        require((z-29)<<40<=lo<=hi<=(z+29)<<40,"split center")
        centers[h]=z
    for r in range(23):
        for i in range(r+1):
            at=5676+3*(r*(r+1)//2+i)
            require(integer(buf,at,3)==comb(r,i),"binomial")
    index=5676+3*276
    rays=H["bank"].RAYS
    for x,y in H["bank"].ALL:
        i=buf[index+(x+16)*33+y+16]
        a,b=rays[i]
        require(a*y==b*x,"primitive address")
    at=index+1089
    panels={}
    for h in range(1,17):
        for d in (10,14,22):
            words=tuple(integer(buf,at+44*i,44,True) for i in range(d+4))
            panels[h,d]=words
            at+=44*len(words)
    require(not any(buf[at:]),"trailing ROM")
    return W,centers,panels


def precision(W,panels):
    tests=0
    maxerr=0
    maxmass=0
    maxq=0
    minlower=2048*55*S
    maxupper=0
    partial=0
    for (h,d),(E,_,_,*coef) in panels.items():
        B=0
        for r,c in enumerate(coef):
            B+=abs(c)*h**r*((1<<max(0,7*r-64))//2)
        require(0<E<S//128 and 0<=B<=1<<286,"rounding")
        width=2048*E+(1<<286)
        require(2*width<S,"mass uncertainty")
        maxq=max(maxq,B)
        maxerr=max(maxerr,E)
        full=sum(abs(c)*(128*h)**r for r,c in enumerate(coef))
        require(full<=64*S,"absolute coefficient sum")
        maxmass=max(maxmass,full)
        partial=max(partial,2048*full+B)
        for k in range(-128*h,128*h+1):
            x=sum(c*(k**r) for r,c in enumerate(coef))
            lo,hi=W[k]
            require((x-E)<<40<=lo<=hi<=(x+E)<<40,"mass approximation")
            # No positivity assumption about the nominal interpolant.
            minlower=min(minlower,2048*x-B-width)
            maxupper=max(maxupper,2048*x+B+width)
            tests+=1
    require(32*S<minlower<=maxupper<56*2048*S,"mass endpoints")
    for r in range(23):
        shift=max(0,7*r-64)
        octets=(13+min(7*r,64)+7)//8
        require((2048*128**r)>>shift < 1<<(8*octets-1),"moment width")
    return dict(panels=len(panels),site_checks=tests,split_checks=len(W),
        maximum_site_error=maxerr,maximum_absolute_coefficient_weight=maxmass,
        maximum_rounding=maxq,rounding_allowance=1<<286,
        min_mass_endpoint=minlower,max_mass_endpoint=maxupper,
        partial_mass_bits=partial.bit_length(),scale=S)


def widths():
    # For z in [-4,4], both directed endpoints of a factor have magnitude
    # at most S exp(|z|), as exp(|z|) - |1-exp(z)| >= 1. A product rounding
    # costs less than one unit, hence the product lies within (S+k)exp(8).
    require(sum(Fraction(4**j,factorial(j))for j in range(161))
            +Fraction(2*4**161,factorial(161)) < 55,"exponential")
    factor=(S+48)*55**2
    term=262144*(55*S+58)
    one=-((-term*factor)//S)
    before=64*one
    den=56*2048*S
    num=128*den
    M=1<<126
    U=1<<133
    difference=100*den*U+99*M*num
    center=2*M*num
    norm=4*difference**2
    penalty=2*center*S
    require(max(term,factor,before,difference,10*center).bit_length()<=511,"multipliers")
    require(max(norm,penalty,term*factor,400*center**2).bit_length()<=1023,"results")
    return dict(factor_bits=factor.bit_length(),quotient_bits=term.bit_length(),
        product_before_shift_bits=(term*factor).bit_length(),
        all_groups_before_clamp_bits=before.bit_length(),max_gap_bits=difference.bit_length(),
        gate_accumulator_bits=norm.bit_length(),strict_penalty_bits=penalty.bit_length())


def scratch():
    # A primitive edge direction appears once in a strict hull. In the
    # [-128,128]^2 box the L1 perimeter is at most 1024.
    hull_bound=2*8*9+1024//9
    g=(2048+4*192)//5
    fields=dict(run_work=2048*14,parked=2048*13,
                factor_and_count_headers=2*2048+g,
                hull_stacks=2*(hull_bound+1)*2,
                candidates=4*(hull_bound//2),
                remaining_rows=2048//8,
                scalar_workspace=48*64)
    total=sum(fields.values())
    require(total<=65536,"logical sealing workspace")
    return dict(max_hull=hull_bound,max_groups_before_merging=g,stages_bytes=fields,
                peak_bytes=total,unused_bytes=65536-total)


def certify(buf,H):
    W,centers,panels=table(buf,H)
    report=dict(rom_sha256=sha256(buf).hexdigest(),precision=precision(W,panels),
                widths=widths(),workspace=scratch())
    return centers,panels,report
