"""This module is parsed and charged by old/meter.py. No calculations in decoding."""
def delta_pair(v,dl,dh):
    l,h=v
    if dl>=0:
        a=l*dl if l>=0 else l*dh
        b=h*dh if h>=0 else h*dl
    else:
        a=h*dl if h>=0 else h*dh
        b=l*dh if l>=0 else l*dl
    return (a>>128,-((-b)>>128))
def poly(rom,cols,q):
    # Shared denominator W = 4^18 18!, and scaled Taylor tail
    w=1
    p=abs(q)
    for j in range(1,19):
        w=w*4*j
        p=p*abs(q)
    scaled=(5*p)<<38
    divisor=304*w
    lo,hi=wt(rom,q)
    dl=Q-hi
    dh=Q-lo
    box=[]
    for e,a,c,anchor,b in cols:
        if e==255:
            box.append((0,0))
        else:
            err=(28+ceil(scaled,divisor<<(19*(7-b))))*w
            y=c[18]
            d=1
            for j in range(18,0,-1):
                d=d*4*j
                y=y*q+d*c[j-1]
            s=154+a
            v=rounded(((y-err)<<s,(y+err)<<s),w)
            for _ in range(e):
                v=delta_pair(v,dl,dh)
            if anchor!=0:
                l,h=wt(rom,q*anchor)
                v=delta_pair(v,l,h)
            box.append(v)
    return box
