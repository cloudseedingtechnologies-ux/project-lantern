"""Pre-draw self-checks on selected, constructed inputs."""
import sys,runpy
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import encode as enc,decode as dec,check
from encode import old,l,r,atlas,need
import pair
def controls():
    for name,fam,rows in pair.generate():
        if name[-1]=='5':yield name,rows
    for slope in [1,2]:
        import math
        rows=[]
        for j in range(14):
            v=math.comb(13,j)*(-1)**j
            while v:
                z=min(10,max(-10,v))
                rows.append((j,j*slope,z,-2*z,0,8*z));v-=z
        rows.append((0,1,0,0,0,0))
        yield 'line'+str(slope),tuple(rows+[(0,0,0,0,0,0)]*(2048-len(rows)))
def main():
    buf=r.make()
    for name,rows in controls():
        base,info=l.build(rows,buf);pri,meta=old.extend(rows,buf,base,info)
        for pol in ['Every','Short']:
            new,u=enc.advance(rows,buf,base,pol)
            raw,o=enc.advance(rows,buf,base,pol,False)
            need(new==raw,'cache')
            data=check.A['layout'](rows,base,new)
            print(name,info['kind'],pol,len(data),u['extra_estimate'],o['extra_estimate'],flush=True)
            for q in atlas['ALL']:
                before=old.read(base,buf,q)
                ev=dec.read(new,buf,q)
                check.verify(rows,q,data,before,ev)
                if len(ev['trace'])==3:
                    need(dec.read(new,buf,q,ev['credits']-1)['denied'],'cap')
                    print(name,q,ev['outcome'],ev['credits'],flush=True)
if __name__=='__main__':main()
