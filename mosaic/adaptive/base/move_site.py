"""Stress amendment only. Original shift() required multiplicity 1, which does not occur.
Move the full support site. Same seed and unchanged readers and scoring.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s
def relocate(w,qs):
    rows=s.R.unpack(w)
    axis=min(range(2),key=lambda j:len({r[j] for r in rows}))
    vals={t[axis] for t in rows}
    for ix,(a,b) in enumerate(qs):
        for x,y,*_ in rows:
            for k in (1,-1):
                u,v=x+k*b,y-k*a
                if max(abs(u),abs(v))>128 or (u,v)[axis] in vals:continue
                raw=bytearray(w)
                moved=[]
                for j,r in enumerate(rows):
                    if (x,y)==r[:2]:
                        moved.append(j)
                        old=int.from_bytes(w[7*j:7*j+7],'little')
                        new=(old&~((1<<18)-1))|(u+128)|((v+128)<<9)
                        raw[7*j:7*j+7]=new.to_bytes(7,'little')
                raw=bytes(raw)
                s.ok(a*x+b*y==a*u+b*v and len(moved)==2 and s.R.grouped(rows,a,b)==s.R.grouped(s.R.unpack(raw),a,b))
                return raw,dict(index=ix+1,rows=moved,old=[x,y],new=[u,v],original=s.sha(w))
    raise ValueError('no site')
if __name__=='__main__':
    s.shift=relocate
    s.run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),'shear',('Compass','Harbor','Ripple','Shore'))

