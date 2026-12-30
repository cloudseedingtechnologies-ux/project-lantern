import numpy as np
def membership(levels):
 # Directory 0, four K payloads 1..12, four V base blocks 13..16.
 # For each page pair, 4 blocks each containing two planes per page.
 pages=np.arange(4)
 bits=(levels[...,None]>0)*(1<<(13+pages))
 for t in range(4):
  bits|=(levels[...,None]>4+t*2)*(1<<(17+4*(pages//2)+t))
 return bits
def perpair(a):
 u=membership(a[:,0])[:,0] | membership(a[:,1])[:,1]
 return np.array([int(i).bit_count() for i in u])
def blocks(levels):
 return 13+int(np.bitwise_or.reduce(np.diag(membership(np.asarray(levels))))).bit_count()
