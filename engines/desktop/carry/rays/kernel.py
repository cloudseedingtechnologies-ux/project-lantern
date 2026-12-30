"""Directed high precision aggregate unpack. Fields are decoded outside the kernel."""
def bankbox(D,W,p):
    d=D<<261
    b=(1<<261)+59392
    low=d-b
    high=d+b
    cap=high<<7
    tail=(1<<p)+7602176
    out=[(low,high)]
    for z in W:
        v=z<<p
        out.append((max(-cap,v-tail),min(cap,v+tail)))
    return out
