"""Post-lock diagnostic. Preserve the 1920 guard bits while removing translation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from raw_trial import *
from score import interval
def main():
    rows=[]
    _,pol,rom=engines()
    with lzma.open(root/'evidence/inputs.jsonl.xz','rt')as f,(root/'Lantern_v2_9_Decisions.csv').open()as d:
        for line,score in zip(f,csv.DictReader(d),strict=True):
            k,a,g,t,r,*_=json.loads(line)
            guard(k==score['key'],'identity')
            bank,_,_=data(r,t)
            low=final_arm.lower_from_image(t,pol)
            high=policy.weights(t,rom)
            row=[k,a]
            for m,mode,L,bits,e in [(alt,'low',low,963,1<<32),(policy,'wide',high,1936,1<<34)]:
                w,v,n=m.proposal(bank,t,L)
                guard(pack(w)==score['nearest'],'proposal')
                scaled=tuple(b<<1920 for b in v)
                l,h=m.local(scaled,L[1],t,0,bits,e)
                guard((l,h)==interval(scaled,L[1],bits,e if t else 0,0),'replay')
                sign='ZERO' if l==h==0 else 'POS' if l>0 else 'NEG' if h<0 else 'OPEN'
                decision='YES' if l>=0 else 'NO' if h<0 and n else 'HOLD'
                guard(sign=='OPEN' or sign==score[mode+'_true_sign'],'correct')
                row.extend([sign,decision])
            rows.append(row)
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['key','family','low_scaled_sign','low_scaled_decision','wide_scaled_sign','wide_scaled_decision'])
    out.writerows(rows)
if __name__=='__main__':main()
