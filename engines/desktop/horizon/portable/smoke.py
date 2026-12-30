"""Deterministic positive and negative controls. Work from the kit's own directory."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from probe import examine,need,sha
samples=D/'samples'
cases=json.loads((samples/'cases.json').read_bytes())
out=[]
for case in cases:
    name,method,bank,H,a,b,expected,ref,proof,words,charge,pin=case
    raw=(samples/(name+'.bin')).read_bytes()
    binding=json.loads((samples/pin).read_bytes())
    item=examine(raw,a,b,H,method,bank,24576,binding,stress=True)
    need([item[k]for k in ('decision','offline_nearest','signed_proof','delivered','query_cost')]==[
        expected,ref,proof,words,charge],name)
    item.update(case=name)
    out.append(item)
print(json.dumps(out,indent=2,sort_keys=True))
