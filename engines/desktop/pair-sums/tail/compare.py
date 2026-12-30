"""Unverified NumPy exact-input, ordinary binary64 dense comparator."""
from certified import packet,rounded,np


class Dense:
    def __init__(self,k,v):
        self.n=len(k)
        self.k,_,_,self.kh=packet(k,(self.n,64))
        self.v,_,_,self.vh=packet(v,(self.n,64))
        self.K=self.lift(self.k)
        self.V=self.lift(self.v)

    @staticmethod
    def lift(x):return (x.astype(np.uint32)<<16).view(np.float32).astype(np.float64)

    def evaluate(self,q):
        q,_,_,h=packet(q,(64,))
        x=self.K@self.lift(q)
        with np.errstate(under='ignore'):
            w=np.exp(x-x.max())
            y=(w@self.V)/np.sum(w)
        def quant(f):
            m,d=float(f).as_integer_ratio()
            return rounded(m<<133,d)
        return dict(result='UNCHECKED',trial=''.join(f'{quant(f):04x}' for f in y),identity=[h,self.kh,self.vh])
