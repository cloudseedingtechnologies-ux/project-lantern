"""Reproduce Cobalt's generated and shuffled outputs from re-fitted witnesses."""
import sys,os,json,gzip,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from witness import *
def run_rebuilt(base,witness,out):
    poly=coeffs(base)
    records=[]
    with gzip.open(witness,'rt') as fp:
        for key,rs,qs in blocks('sensitivity'):
            st=Bank(rs,poly,'canonical','top')
            need(st.sw,'sensitivity needs validated split')
            for query in st.queries(qs):
                k,indices,rungs=json.loads(next(fp))
                need(k==list(query.key) and len(indices)<=128,'identity or cap')
                records.append(item(st,query,(indices,rungs),cap=128))
            print(key,len(records),flush=True)
        need(not fp.read(1),'extra rows')
    out.mkdir(mode=0o700)
    save(out/'decisions.jsonl',jlines(records))
    for method in records[0]['results']:
        old={};new={}
        for rec in records:
            k=rec['key']
            (old if k[0]=='original' else new)[k[1:]]=rec['results'][method]
        need(old==new and len(old)==288,'ordered output mismatch')
        print(method,[sum(v['terms']<=n and v['status']=='PASS' for v in old.values()) for n in (0,16,32,48,64,96,128)])
if __name__=='__main__':
    os.umask(0o077)
    run_rebuilt(*map(Path,sys.argv[1:]))
