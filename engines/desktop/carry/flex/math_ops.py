"""Wide reconstruction with an explicit charged test for raw Q344 centers."""
def contact_box(D,W,p,shift):
    if shift==0:
        d=D
        b=59392
        radius=7602176
    else:
        d=D<<shift
        b=(1<<shift)+59392
        radius=(1<<p)+7602176
    low=d-b
    high=d+b
    cap=high<<7
    out=[(low,high)]
    for z in W:
        v=z<<p
        out.append((max(-cap,v-radius),min(cap,v+radius)))
    return out
