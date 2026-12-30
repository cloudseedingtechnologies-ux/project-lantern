"""Independent instruction sequencing for a shortened credit budget.

Only used when a denial is claimed, or for cross-checks in checks.py.
Arithmetic order follows the published numerical kernels. No AST or reader
module is used. The full-budget verifier computes categories in closed form.
"""
from math import comb
import operator

OPS = dict(Add=operator.add,Sub=operator.sub,Mult=operator.mul,
           FloorDiv=operator.floordiv,BitAnd=operator.and_,LShift=operator.lshift,
           RShift=operator.rshift,USub=operator.neg,max=max,min=min,abs=abs,
           bit_length=int.bit_length,lt=operator.lt,gt=operator.gt,
           eq=operator.eq,ne=operator.ne,le=operator.le,ge=operator.ge)


class Stop(Exception):
    pass


class Machine:
    def __init__(self,A,t,tree,buf,q,cap,record=False):
        self.A,self.t,self.tree,self.buf,self.q = A,t,tree,buf,q
        self.G,self.cap,self.a,self.b = A.G,cap,*q
        self.Q = A.Q
        self.count = {k:0 for k in A.G.TARIFF}
        self.paid = self.peak = self.mult = self.traffic = self.attempts = self.slots = 0
        self.trace = []
        self.log = [] if record else None
        self.denied = None

    def tick(self,name):
        fee = self.G.TARIFF[name]
        if self.paid+fee>self.cap:
            self.denied = name
            raise Stop
        if self.log is not None:
            self.log.append((self.paid,name,self.traffic,self.attempts,self.slots))
        self.paid += fee
        self.count[name] += 1

    def op(self,name,*args):
        self.tick(name if name in self.count else 'Compare')
        bits = [x.bit_length() for x in args]
        if (sum(bits) if name=='Mult' else max(bits))>511:
            self.tick('wide')
        value = OPS[name](*args)
        if name=='Mult':
            self.mult = max(self.mult,*bits)
        self.peak = max(self.peak,value.bit_length())
        return value

    def fetch(self,n):
        self.slots = max(self.slots,(n+511)//512)

    def rom(self,pos,width,signed=False):
        self.tick('rom')
        self.traffic += width
        return int.from_bytes(self.buf[pos:pos+width],'little',signed=signed)

    def weight(self,x,y):
        op = self.op
        score = op('Add',op('Mult',self.a,x),op('Mult',self.b,y))
        coarse = self.rom(44*(32+op('RShift',score,6)),44)
        fine = self.rom(44*(65+op('BitAnd',score,63)),44)
        return op('Add',op('RShift',op('Mult',coarse,fine),344),29)

    def listed(self,H,vol):
        op = self.op
        sums = [0]*len(vol)
        for x,y,V in H:
            w = self.weight(x,y)
            for j,v in enumerate(V):
                sums[j] = op('Add',sums[j],op('Mult',w,v))
        return [(op('Sub',s,op('Mult',v,29)),op('Add',s,op('Mult',v,29)))
                for s,v in zip(sums,vol,strict=True)]

    def product(self,pair,other):
        op = self.op
        abcd = [op('Mult',x,y) for x in pair for y in other]
        def tree(name):
            return op(name,op(name,*abcd[:2]),op(name,*abcd[2:]))
        lo,hi = tree('min'),tree('max')
        return op('RShift',lo,344),op('USub',op('RShift',op('USub',hi),344))

    def factors(self,K):
        op = self.op
        f = self.Q,self.Q
        for p in K:
            z = op('Sub',self.Q,self.weight(*p))
            f = self.product(f,(op('Sub',z,29),op('Add',z,29)))
        return f

    def components(self,parts):
        z = [(0,0)]*4
        for K,H,vol in parts:
            pair = self.listed(H,vol)
            if K:
                f = self.factors(K)
                pair = [self.product(x,f) for x in pair]
            z = [tuple(self.op('Add',a,b) for a,b in zip(x,y,strict=True))
                 for x,y in zip(z,pair,strict=True)]
        return z

    def powers(self):
        op = self.op
        self.X,self.Y = [1],[1]
        for _ in range(22):
            self.X.append(op('Mult',self.X[-1],self.a))
            self.Y.append(op('Mult',self.Y[-1],self.b))
        self.h = op('Add',op('abs',self.a),op('abs',self.b))

    def packed_list(self,r):
        # Fallback packet may include one extra column with exact multiplicities.
        full = r.mode==1
        w = 14 if full else 13
        self.fetch(80+w*r.n)
        for i in range(80,80+w*r.n,w):
            bits = self.A.uint(self.tree,i,w)
            v = [(bits>>18)&4095] if full else []
            data = bits>>(30 if full else 18)
            for _ in range(4):
                data,c = divmod(data,1<<20)
                v.append(c if c<524288 else c-(1<<20))
            yield (bits&511)-128,((bits>>9)&511)-128,v

    def packed_fields(self,r,degree):
        payload = self.A.uint(self.tree,80+(13*r.n if r.mode==2 else 0),7680)
        cols = 1 if r.mode==2 else 5
        for i in range(degree+1):
            for j in range(i+1):
                fields = []
                for k in range(cols):
                    width,p = self.A.O.format_for(i,k==0)
                    payload,raw = divmod(payload,1<<width)
                    fields.append((raw if raw < 1<<(width-1) else raw-(1<<width),p))
                yield fields

    def project(self,d,fields,budget=None):
        op = self.op
        start = self.A.O.COEF+44*((self.h-1)*58+{10:0,14:14,22:32}[d])
        E,dm,dn,*poly = [self.rom(start+44*j,44,True) for j in range(d+4)]
        out = [0]*(len(budget) if budget is not None else 1)
        for r,f in enumerate(poly):
            for j in range(op('Add',r,1)):
                b = self.rom(5676+3*(comb(r+1,2)+j),3)
                k = op('Mult',b,self.X[j])
                k = op('Mult',k,self.Y[op('Sub',r,j)])
                k = op('Mult',k,f)
                for c,(z,p) in enumerate(next(fields)):
                    out[c] = op('Add',out[c],op('Mult',op('LShift',z,p),k))
        boxes = []
        for i,s in enumerate(out):
            if budget is None:
                radius = op('Add',op('Mult',2048,E),op('LShift',1,286))
            elif op('ne',budget[i],0):
                radius = op('Add',op('Mult',budget[i],E),dm if op('eq',i,0) else dn)
            else:
                radius = 0
            boxes.append((op('Sub',s,radius),op('Add',s,radius)))
        return boxes

    def finish(self,D,N,f,old):
        op = self.op
        limit = op('LShift',D[1],7)
        new = [D]
        for pair in N:
            l,h = pair if f is None else self.product(pair,f)
            new.append((op('max',l,op('USub',limit)),op('min',h,limit)))
        if old is None:
            return new
        return [(op('max',l,a),op('min',h,b)) for (l,h),(a,b) in zip(old,new,strict=True)]

    def boxes(self):
        A = self.A
        self.fetch(32)
        self.tick('Compare')
        i = self.rom(A.O.RAY+33*(self.a+16)+self.b+16,1)
        A.need(i==self.G.DINDEX[self.q],'ray index')
        if self.op('BitAnd',A.uint(self.tree,4,20),self.op('LShift',1,i)):
            yield 'zero',1,[(32,131072)]+[(0,0)]*4
            return
        old = None
        if self.tree[0]==4:
            off,parts,quote = A._packet(self.tree)
            self.fetch(off)
            N = self.components(parts)
            self.powers()
            for d in A.endpoints(self.t):
                self.fetch(off+A.mass_size(d))
                fields = ([(z,p)] for _,__,z,p in A._moments(self.tree,off,d))
                D, = self.project(d,fields)
                old = self.finish(D,N,None,old)
                yield 'factor'+str(d),self.Q,old
            return
        r = A.O.Replay('Ladder',self.tree,self.buf,self.q)
        self.tick('Compare')
        if r.mode==1:
            yield 'direct',self.Q,self.listed(self.packed_list(r),(2048,*r.mag))
            return
        self.tick('Compare')
        if r.mode==2:
            budget = (2048,)
            N = self.listed(self.packed_list(r),r.mag)
        else:
            budget,N = (2048,*r.mag),None
        f = self.factors(r.dirs) if r.dirs else None
        self.powers()
        for d in (10,14,22):
            self.fetch(A.O.packet_size(r.mode,r.n,d))
            D,*V = self.project(d,self.packed_fields(r,d),budget)
            old = self.finish(D,N or V,f,old)
            yield ('split' if N else 'dense')+str(d),self.Q,old

    def nearest(self,l,h,D):
        op = self.op
        num = op('Mult',op('Add',l,h),self.A.C)
        x = op('min',op('abs',num),op('Mult',D,self.A.U))
        if op('eq',x,0):
            return 0
        s = op('max',0,op('Sub',op('bit_length',x),op('bit_length',D)))
        s = op('Sub',s,op('lt',x,op('LShift',D,s)))
        shift = op('max',0,op('Sub',s,7))
        step = op('LShift',D,shift)
        j = op('FloorDiv',x,step)
        r = op('Mult',2,op('Sub',x,op('Mult',step,j)))
        carry = op('gt',r,step) or (op('eq',r,step) and op('BitAnd',j,1))
        j = op('Add',j,carry)
        w = op('Add',op('Mult',128,shift),j)
        if op('lt',num,0) and op('ne',w,0):
            w = op('Add',w,32768)
        return w

    def lift(self,w):
        op = self.op
        x = op('BitAnd',w,32767)
        self.A.need(not op('gt',x,16256),'BF16 unit range')
        if not op('lt',x,128):
            m = op('Add',128,op('BitAnd',x,127))
            x = op('LShift',m,op('Sub',op('RShift',x,7),1))
        return op('USub',x) if op('ge',w,32768) else x

    def gate(self,box):
        op = self.op
        low,high = box[0]
        self.A.need(not op('le',low,0),'positive denominator')
        den = op('Add',low,high)
        words,active = [],[]
        for l,h in box[1:]:
            w = self.nearest(l,h,den)
            words.append(w)
            if op('ne',l,0) or op('ne',h,0):
                edge = [op('Mult',v,op('Mult',99,self.A.C)) for v in (l,h)]
                active.append((*edge,op('Mult',10,self.lift(w))))
        ok = True
        if not op('eq',len(active),0):
            for d in box[0]:
                left = right = 0
                for l,h,u in active:
                    v = op('Mult',u,d)
                    a = op('Mult',10,v)
                    g = op('max',op('Sub',a,l),op('Sub',h,a))
                    left = op('Add',left,op('Mult',g,g))
                    right = op('Add',right,op('Mult',v,v))
                if op('gt',left,right):
                    ok = False
                    break
        self.A.need((tuple(words),ok)==self.G.gate(box)[:2],'independent gate')
        return tuple(words),ok

    def tiny(self,box):
        op = self.op
        for pair in box[1:]:
            v = op('max',*(op('abs',z) for z in pair))
            if op('gt',op('LShift',v,127),box[0][0]):
                return False
        return True

    def strict(self,box,words):
        op = self.op
        l,h = box[0]
        den,span = op('Add',l,h),op('Sub',h,l)
        lhs = rhs = 0
        for (a,b),w in zip(box[1:],words,strict=True):
            p = op('LShift',op('Add',a,b),126)
            gap = op('abs',op('Sub',p,op('Mult',den,self.lift(w))))
            n = op('Mult',op('Add',gap,op('abs',p)),span)
            loss = op('USub',op('FloorDiv',op('USub',n),den))
            r = op('Sub',op('Sub',gap,op('LShift',op('Sub',b,a),126)),loss)
            x = op('Mult',10,op('max',0,r))
            y = op('LShift',op('max',op('abs',a),op('abs',b)),127)
            lhs = op('Add',lhs,op('Mult',x,x))
            rhs = op('Add',rhs,op('Mult',y,y))
        return op('gt',lhs,rhs)

    def run(self):
        try:
            for action,scale,box in self.boxes():
                self.attempts += 1
                w,ok = self.gate(box)
                self.trace.append(dict(action=action,scale=scale,box=box,words=w,ok=ok,cost=self.paid))
                if ok:
                    return
            if self.tree[0]!=4 or not self.tiny(box):
                self.strict(box,w)
        except Stop:
            pass
