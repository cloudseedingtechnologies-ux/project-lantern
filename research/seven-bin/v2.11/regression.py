"""All earlier v2.10 drawing records. References taken from the verified predecessor."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
def run(path):
    counts=Counter();img=roms()['wide']
    with lzma.open(base/'v210/evidence/confirmation_details.csv.xz','rt')as src,path.open('x')as dst:
        old=(row for row in csv.DictReader(src)if row['arm']=='zoom')
        w=csv.writer(dst,lineterminator='\n')
        w.writerow('draw id truth zoom limbs nearest word_hex divs num_bits den_bits flips adds products bits'.split())
        for (i,key,token,fam,label,t,r),m in zip(past(),old,strict=True):
            bank,d,n=data(r,t)
            require(sha(canonical(t,r))==key==m['id'] and sha(code([abs(t),d,n]))==token,'previous')
            a=audit(bank,t,img)
            v,b,z=a[:3];y=int(m['feasible'])
            require((not b or z==m['nearest_hex'])and(v=='HOLD'or b and y==(v=='YES')),'proof')
            counts[i,m['strict'],v]+=1
            w.writerow([i,key,y,m['strict'],*a])
    print(counts)
if __name__=='__main__':run(Path(sys.argv[1]))
