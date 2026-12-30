from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extra import allcases
from replay import *
import final_arm
def audit(path):
    rom=(base/'evidence/final.bin').read_bytes()
    need(rom[128:]==Simplex().image[128:] and rom[:5]==bytes([28,12,58,25,32]),'ROM')
    with open(path,'x') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('study key signed route radius peak truth z_hash margin_hash'.split())
        for study in ['pair','curve','main','rotated','probe']:
            count=0
            for g,fa,l,t,r in allcases(study):
                bank,d,n=data(r,t)
                lower=final_arm.lower_from_image(t,rom)
                rad=final_arm.delta(t)
                v,ok,route,m,peak=final_arm.score(bank,t,rom)
                cols=[lower]+[tuple(y+rad*(k==j) for k,y in enumerate(lower))for j in range(1,7)]
                # Reject either a lower bound error or a bad aggregate bound.
                rem=0
                for j in range(7):
                    lo,hi=independent(abs(t)*j)
                    need(lower[j]<<125<=lo,'wrong base')
                    rem+=hi-(lower[j]<<125)
                need(rem<=rad<<125,'radius')
                if route=='simplex':
                    need(dense_alt(bank,t,cols,v)==m,'all margins')
                else:
                    # Margin polynomial equality by degree + 1 exact rational witnesses.
                    for j in range(1,14):
                        D=sum(x*j**i for i,x in enumerate(d))
                        N=[sum(x*j**i for i,x in enumerate(row))for row in n]
                        need(sum(y*y-100*(y-full._decode(x)*D)**2 for x,y in zip(v,N))==0,'identity')
                x,truth,_=full.solve(r,t)
                need(v==x and (not ok or truth),'nearest or accuracy')
                wr.writerow([study,ident(t,r),int(ok),route,rad,peak,int(truth),sha(bytes.fromhex(pack(v))),sha(dump(m))])
                count+=1
            print('checked',study,count,flush=True)
if __name__=='__main__':audit(sys.argv[1])
