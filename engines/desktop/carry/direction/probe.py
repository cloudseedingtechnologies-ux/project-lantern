"""Development comparison of actual moving queries across older baselines."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sideways import generate
import encode as enc,decode as dec,check
from encode import old,l,r,atlas,need
import pair
def main():
    buf=r.make()
    for label,tag,rows,q in generate():
        base,info=l.build(rows,buf)
        pl,w=r.build(rows,buf)
        pri,meta=old.extend(rows,buf,base,info)
        votes=[f(z,buf,q)['outcome']for f,z in [(r.read,pl),(l.read,base),(old.read,pri)]]
        for pol in ['Short','Every']:
            new,u=enc.advance(rows,buf,pri,pol)
            ev=dec.read(new,buf,q)
            before=old.read(pri,buf,q)
            data=check.A['layout'](rows,pri,new)
            check.verify(rows,q,data,before,ev)
            votes.append(ev['outcome'])
        print(label,q,info['kind'],u['sites'],len(data),u['extra_estimate'],votes,ev['credits'],flush=True)
if __name__=='__main__':main()
