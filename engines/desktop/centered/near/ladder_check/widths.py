"""Logical magnitude diagnostics, no native-width execution or timing."""
from collections import Counter
import filters
from source import need
class W(int):
    stats=Counter()
    def record(self,op,other,value):
        a,b=abs(int(self)).bit_length(),abs(int(other)).bit_length()
        n=abs(value).bit_length()
        need(max(a,b,n)<=2559,'lane width')
        R=W.stats
        R[op]+=1
        R['peak_result']=max(n,R['peak_result'])
        if op=='mul':
            R['peak_product']=max(n,R['peak_product'])
            R['peak_shorter']=max(min(a,b),R['peak_shorter'])
            R['peak_longer']=max(max(a,b),R['peak_longer'])
            R['word_products']+=((a+63)//64)*((b+63)//64)
        elif op=='divmod':
            R['peak_dividend']=max(a,R['peak_dividend'])
            R['peak_divisor']=max(b,R['peak_divisor'])
        return W(value)
    def __add__(self,v):return self.record('add',v,int(self)+int(v))
    __radd__=__add__
    def __sub__(self,v):return self.record('sub',v,int(self)-int(v))
    def __rsub__(self,v):return self.record('sub',v,int(v)-int(self))
    def __mul__(self,v):return self.record('mul',v,int(self)*int(v))
    __rmul__=__mul__
    def __abs__(self):return W(abs(int(self)))
    def __neg__(self):return W(-int(self))
    def __lshift__(self,v):return self.record('shift',v,int(self)<<v)
    def __rshift__(self,v):return self.record('shift',v,int(self)>>v)
    def __divmod__(self,v):
        q,r=divmod(int(self),int(v))
        return self.record('divmod',v,q),W(r)
def profile(compute,data):
    out={}
    old=filters.EDGE
    filters.EDGE=W(old) # Meter clipping constants too, isolated in this review process only.
    try:
        for method in ('Ladder','Guard','Shared','Single','Double'):
            W.stats=Counter()
            for d in data:
                if d['rule']!='series':continue
                wide=dict(d,a=W(d['a']),f=tuple(map(W,d['f'])))
                before=W.stats['mul'];divs=W.stats['divmod']
                got=compute(method,wide)
                records,path,products,div,j=got
                filters.EDGE=old
                need(got==compute(method,d),'wrapper')
                filters.EDGE=W(old)
                # The range guard recomputes 6a on top of the ordinary six-stride setup.
                duplicate=int(method in ('Guard','Ladder') or path.startswith('fallback'))
                total=W.stats['mul']-before+len(records)-duplicate
                need(total==products and W.stats['divmod']-divs==div,('work',method,total,products))
                W.stats['threshold_slots']+=len(records)
                W.stats['guard_repeats']+=duplicate
            out[method]=W.stats
    finally:filters.EDGE=old
    return out
