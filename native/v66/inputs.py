import numpy as np
def samples():
 with np.load('inputs.npz',allow_pickle=False) as a:
  def bf(x):return (x.astype('u4')<<16).view('f4')
  for i in range(18):yield str(a['l'+str(i)]),bf(a['k'+str(i)]),bf(a['v'+str(i)]),a['q'+str(i)]
