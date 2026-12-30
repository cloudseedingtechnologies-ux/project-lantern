"""Replay a fixed-height alternative preserving every paired transition.
Run after audit.py. Uses the baseline's validated arithmetic, indicator path and image.
"""
import sys,json,os
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'scripts'),str(BASE/'post')]
import audit,single,centered
from audit import need,js,digest

def test():
    expected=json.loads((HERE/'audit.json').read_bytes())
    need(expected['status']=='PASS','previous verification')
    image=(BASE/'scripts/series.bin').read_bytes()
    need(image==centered.provision(),'validated base image')
    tables=audit.tables()
    panels={}
    for tag in ('fourth','fifth','edges','reflections'):
        pairs=Counter();rules=Counter();why=Counter();maxwidth=0
        bygroup=defaultdict(Counter);rows=[]
        for (key,group,T,inputs,code,answer),reference in zip(audit.paired(BASE,tag),expected['panels'][tag]['records'],strict=True):
            d,n,idx=audit.unpack(T,inputs,code)
            b=tuple((m,*col) for m,col in zip(d,zip(*n),strict=True))
            if T<0:b=b[::-1]
            old=centered.decide(b,T,image)
            r=single.decide(b,T,image,tables)
            need(reference[:5]==[key,digest(code.encode()),digest(js(r[6])),answer,True],'input identity, polynomial and truth')
            need(old[0]==r[0] and old[2:8]==r[2:8] and old[9]==r[9],'non-vote fields')
            need(''.join('%04x'%w for w in r[0])==code,'words')
            need(r[1] in (answer,'HOLD') and old[1] in (answer,'HOLD'),'truth')
            stage='bypass'
            if r[-1] is not None:
                h,reason,width,seq,z=r[-1]
                need([h,z,reason,width,digest(js(seq))]==reference[-1],'single certificate')
                stage=str(h)+'_'+reason
                maxwidth=max(width,maxwidth)
            tran=old[1]+'_'+r[1]
            pairs[tran]+=1;bygroup[group][tran]+=1;rules[r[8]]+=1;why[stage]+=1
            rows.append([key,old[1],old[8],r[1],r[8],stage,digest(js(r))])
        panels[tag]=dict(calls=len(rows),unchanged_words=len(rows)*64,transitions=pairs,groups=bygroup,
            outcomes=rules,test=why,largest_admitted_bits=maxwidth,records=rows)
    print(json.dumps(dict(check='All resolved results agree with the offline proof. HOLD counted separately.',
          source=digest((HERE/'single.py').read_bytes()),panels=panels),sort_keys=True,separators=(',',':')))
if __name__=='__main__':test()
