"""Approximate proof trigger using only selected moments, scalar data, and fixed Grams.

No decision from this heuristic is accepted. The exact integer guard always runs.
"""
import math
import numpy as np
from bank import unpack,sq,K,C

class Trigger:
    def __init__(self,st,sr,q,mt,account):
        self.st=st
        self.sr=sr
        self.cache=mt
        self.account=account
        self.delta=0
        self.next=0
        self.eta=0
        self.r=160*st.n*q.D*math.sqrt(sq(q.Z))
        if not self.r:return
        a=q.D-q.qmass
        self.B=np.array([(K*(st.n*x+a*u)-1600*st.n*q.D*z)/self.r
                        for x,z,u in zip(q.Vq,q.Z,st.U)])
        self.Y=np.empty((sr.lim,64))
        self.nbytes=self.B.nbytes+self.Y.nbytes
        self.scale=K*C/self.r
        self.u=self.scale*math.sqrt(st.n)
        self.g=st.geo
        self.G=np.asarray(self.g.G,dtype='float64')
        self.nbytes+=self.G.nbytes
        if sr.plan.pair:
            self.D=np.asarray(self.g.D,dtype='float64')
            self.nbytes+=self.D.nbytes
        self.account['peak_trigger_bytes']=max(self.account['peak_trigger_bytes'],self.nbytes)

    def predicted(self,pad):
        sr=self.sr
        if not self.r:return False
        # A delayed trigger does not fetch any unused feature. At first use it
        # processes the whole accepted prefix and then only the increments.
        rho=sr.uncertainty()
        if rho>1.15 and not self.eta:return False
        self.eta=1
        plan=sr.plan
        while self.next<len(sr.ids):
            k=self.next
            j=sr.piv[k]
            if j not in self.cache:
                m,*v=unpack(self.st.blobs[j],65)
                self.cache[j]=np.array([self.st.n*x-m*y for x,y in zip(v,self.st.U)],dtype='float64')
                self.account['moment_cache_misses']+=1
            self.account['moment_accesses']+=1
            y=self.cache[j]*(self.scale*plan.scale[sr.ids[k]])
            y-=sr.rr[:k,k]@self.Y[:k]
            y/=sr.rr[k,k]
            self.Y[k]=y
            self.B+=y*sr.y[k]
            self.next+=1
            self.account['moment_projection_products']+=64*k
        self.account['floating_triggers']+=1
        b=self.B
        b2=b@b
        GB=self.G@b
        m1=max(0.,b@GB)
        g=self.g
        if plan.pair:
            mm=max(0.,b@(self.D@b))
            mp=max(0.,2*m1-mm)
            if not plan.factor:
                p=0.
                q=sr.t@sr.t
            else:
                mid=len(sr.t)//2
                x=sr.t[mid:]
                p=x@x/plan.factor**2
                q=sr.t[:mid]@sr.t[:mid]
            h=.5*self.u*(math.sqrt(q*mm)+math.sqrt(p*mp))
            T=min(g.LD+g.LT,2*g.L)
            x=max(T-g.LD,min(g.LT,T*p/max(1.e-200,p+q)))
            ell=.5*self.u*(math.sqrt(q*(T-x))+math.sqrt(p*x))
            c=self.u*math.sqrt((p+q)*.5)
        else:
            c=self.u*math.sqrt(sr.t@sr.t)
            h=c*math.sqrt(m1)
            ell=rho
        if b2+2*h+ell*ell<=1.-pad or b2-h>(1.+pad)*math.sqrt(b2):
            return True
        if plan.pair and not plan.factor and getattr(self,"drop_invalid_proxy",False):return False
        if not m1 or not c:return False
        # Same two-moment upper guard in approximate units for scheduling only.
        m2=GB@GB
        d=math.sqrt(m1)
        for _ in range(3):
            den=g.L*c+d
            val=b2+c*den+c*(m1*d+c*m2)/(den*d)
            if val<=1.-pad:return True
            d=math.sqrt(max(0.,m2+(g.L*m1-m2)*(d/den)**2)/g.L)
            if d==0:break
        return False
