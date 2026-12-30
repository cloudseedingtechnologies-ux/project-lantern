"""Unfavorable, deliberately wider perturbations. Move only mass and paired signed residuals."""
from collections import Counter
import tilt,sideways
def generate():
    for name,side,rows in sideways.pair.generate():
        if name[-1]!='1':continue
        for b,k in [(-11,(8,5,3,1,1,0,1)),(13,(9,6,2,1,1,0,1)),(-5,(8,4,3,1,1,0,1))]:
            flat=sideways.redirect(rows,b,9)
            live=[row for row in flat if row[1]or any(row[2:])]
            count=Counter(x for x,y,*v in flat if y==0 and not any(v))
            sign=1 if side=='upper'else -1
            for x,v in tilt.profile((1,)*(7 if b==-5 else 9)).items():count[x]+=v*sign
            if min(count.values())<0:raise ValueError('counts')
            h=Counter(tilt.profile(k))
            for x in sorted(count.elements()):
                t=min(128,max(-128,h[x]))
                h[x]-=t
                live.append((x,0,t,-t,0,0))
            if len(live)!=2048 or any(h.values()):raise ValueError((name,k,[(x,v)for x,v in h.items()if v]))
            yield side+'wide'+str(sum(k)),('limit' if b==-5 else 'wide'),tuple(live),(1,b)
            if b==-5 and side=='lower':
                # Post-pilot. The single-exchange case is impossible on both
                # sides. An additional exchange makes a feasible missed case.
                raw=[v for v in live if v[1]or any(v[2:])]
                c=Counter(v[0]for v in live if not v[1] and not any(v[2:]))
                for x,t in tilt.profile((1,)*7).items():c[x]-=t
                if min(c.values())<0:raise ValueError('second exchange')
                raw.extend((x,0,0,0,0,0)for x in sorted(c.elements()))
                yield 'lowerwide18plus','limit',tuple(raw),(1,b)
