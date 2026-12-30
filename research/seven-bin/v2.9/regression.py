"""Preserved inputs are regression controls, separate from the fresh panel."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from raw_trial import *
from confirm import cases
def run(path):
    frozen();rom=engines()[2]
    with lzma.open(root/'frozen/evidence/prefix.csv.xz','rt') as s,path.open('x')as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow('study key feasible old_pass decision sign nearest same_proposal proof'.split())
        for i,((study,fam,tag,t,r),a) in enumerate(zip(cases(),csv.DictReader(s),strict=True)):
            k=sha(panel.canonical(t,r))
            guard(k==a['key'],'join')
            bank,d,n=data(r,t)
            w,v,g,nr,lo,hi,c=policy.decide(bank,t,rom)
            same=sha(bytes.fromhex(pack(w)))==a['words_hash']
            truth=bool(int(a['truth']))
            guard(same and (v!='YES' or truth) and (v!='NO' or not truth),'regression')
            wr.writerow([study,k,int(truth),a['pass'],v,g,int(nr),int(same),sha(encode([lo,hi,c]))])
    print(i+1,'prior')
if __name__=='__main__':run(Path(sys.argv[1]))
