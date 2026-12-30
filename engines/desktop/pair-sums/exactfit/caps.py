"""Fuse computation of the two spectral caps while retaining the frozen switch."""
from bank import *
from spectral import eighth_cap

def fused(rows,poly):
    caps=[]
    def both(G):
        tr=sum(row[i] for i,row in enumerate(G))
        if not tr:
            need(not any(any(row)for row in G),'trace zero')
            caps.append(0)
            return 0
        for _ in range(3):G=square(G)
        q=max(sum(map(abs,row)) for row in G)
        old=min(tr,ceilroot(ceilroot(ceilroot(q))))
        caps.append(min(tr,eighth_cap(G)))
        return old
    st=Bank(rows,poly,upper=both)
    geo=st.geo
    need(len(caps)==3,'paired cohort required')
    st.geo=Geometry(geo.G,geo.D,geo.T,*caps)
    return st
