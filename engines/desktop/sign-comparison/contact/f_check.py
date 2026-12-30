"""Additional offline attempt on the untouched F inputs plus proposed words.
This stage never changes either reference verdict or the locked readers.
"""
import sys
from pathlib import Path
from collections import Counter
import json,lzma
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import digest,need,tables,record,js
dest=HERE.parent/'panel'/'results'
def lines(name,pin):
    d=(dest/(name+'.jsonl.xz')).read_bytes()
    need(digest(d)==pin,'raw bytes '+name)
    for b in lzma.decompress(d).splitlines():yield json.loads(b)

def main():
    table=tables()
    rows=lines('inputs','2c825f35d65dbb18dc06f3361d5a20042be573ee65939a57a2aa770c6dc3a871')
    proposed=lines('raw','1bb7f3a3e20015c1eddc6327098a55b34b09640c141c348d3f6aeadb225e05d7')
    refs=lines('truth','45e16a8377c97eb2247321e743d865c282b276141775b78fa223e3b842cacebe')
    pairs=[]
    for (k,_,i,t,h,_),(k2,i2,candidates,_) in zip(rows,proposed,strict=True):
        need(k==k2 and i==i2==len(pairs),'paired')
        code=candidates['centered'][0]
        need(candidates['integral'][0]==code,'words')
        pairs.append(record(k,t,h,code,table))
    pins=digest(js(pairs))
    total=Counter();checks=Counter();methods=Counter();held=[]
    for i, (r,(k,id,grade,x)) in enumerate(zip(pairs,refs,strict=True)):
        need(i==id and k==r[0],'reference keys')
        outcome='YES' if grade['feasible'] else 'NO'
        need(r[3] in (outcome,'OPEN'),'incorrect outcome')
        need(not r[4] or r[5]==len(grade['proof']['ties']),'midpoint ties')
        total[r[3]]+=1
        if r[3]=='OPEN' or not r[4]:held.append([i,k,outcome,r[4],r[6]])
        total['all_nearest']+=int(r[4])
        total['ties']+=r[5]
        checks.update(r[7]);methods[r[6]]+=1
    need(len(pairs)==256 and sum(checks.values())==32768,'coverage')
    print(json.dumps(dict(outcomes=total,open_or_missing_nearest=held,method=methods,adjacent=checks,
                          pre_grading_digest=pins,records=pairs),sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
