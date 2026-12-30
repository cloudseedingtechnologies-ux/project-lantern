"""Directional witness adjustments using only moments of already selected columns."""
import math
import numpy as np
from trigger import Trigger

class TiltTrigger(Trigger):
    drop_invalid_proxy=True
    def predicted(self,pad):
        self.step=None
        if super().predicted(pad):return True
        sr=self.sr
        if not self.r or not self.eta:return False
        g=self.g
        if sr.plan.pair and sr.plan.factor:return False
        k=len(sr.ids)
        y=self.Y[:k]
        axis=y@self.B
        length=np.linalg.norm(axis)
        if not length:return False
        axis/=length
        shift=y.T@axis
        self.account['tilt_projection_products']+=2*64*k
        v=np.linalg.norm(sr.t)
        b2=self.B@self.B
        direction=1 if b2>1. else -1
        weights=(.375,.75)
        for w in weights:
            self.account['tilt_candidates']+=1
            scale=w*v*direction
            b=self.B+scale*shift
            c=self.u*v*math.sqrt(1+w*w)
            if sr.plan.pair:c*=math.sqrt(.5)
            b2=b@b
            gb=self.G@b
            m1=max(0.,gb@b)
            h=c*math.sqrt(m1)
            if b2+2*h+c*c*g.L<=1.-pad or b2-h>(1.+pad)*math.sqrt(b2):
                self.step=scale*axis
                return True
            if sr.plan.pair or not m1 or not c:continue
            m2=gb@gb
            d=math.sqrt(m1)
            for _ in range(3):
                den=g.L*c+d
                val=b2+c*den+c*(m1*d+c*m2)/(den*d)
                if val<=1.-pad:
                    self.step=scale*axis
                    return True
                d=math.sqrt(max(0.,m2+(g.L*m1-m2)*(d/den)**2)/g.L)
                if d==0:break
        return False
