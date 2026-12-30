"""Compare all four compact modes over independent synthetic streams."""
from pathlib import Path
from collections import Counter
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import peak_ref as r, render as f
import proofs498 as d
from proof_cases import check_box
from forward import hold,sha


def run(paths):
    records={}
    counts={}
    for name,data in d.streams(paths):
        truth={q:d.physical(data,q)for q in f.QUERIES}
        ordinary={}
        known={}
        row=dict(raw=sha(data))
        for quick,cold,p in f.four(data):
            method=('Quick99' if quick else 'Peak354')+('R'if cold else '')
            x=r.layout(data,p,f.rom(),quick,cold)
            hold(list(x)==list(f.QUERIES),'addresses')
            freq=Counter()
            flags=int.from_bytes(p[3:7],'little')
            if p[0]&128:freq['sparse']+=1
            if p[0]&64:freq['variable']+=1
            if p[2]&16:freq['Q499']+=1
            retries=[]
            for j,q in enumerate(f.QUERIES):
                boxes=x[q]
                mark=bool(flags>>j&1)
                hold(len(boxes)==1+int(cold and mark),'cold')
                freq.update(calls=1,boxes=len(boxes),coordinates=len(boxes)*4,marks=int(mark))
                if not mark:
                    hold(ordinary.setdefault(q,boxes[0])==boxes[0],'ordinary')
                votes=[check_box(b,list(truth[q])) for b in boxes]
                w,v=votes[0]
                if cold:
                    hold(known[quick,q]==(w,v),'first outcome')
                    if mark:
                        hold(boxes[1][0]==f.forward.target(data,q),'Q656')
                    if v=='HOLD' and mark:
                        w,v=votes[1]
                        retries.append([q,list(w),v])
                        freq['retries']+=1
                else:
                    known[quick,q]=w,v
                freq[v]+=1
            counts.setdefault(method,Counter()).update(freq)
            row[method]=dict(packet=sha(p),header=p[:7].hex(),counts=freq,retries=retries)
        records[name]=row
    return dict(status='PASS',streams=len(records),counts=counts,records=records)


if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True,separators=(',',':')))
