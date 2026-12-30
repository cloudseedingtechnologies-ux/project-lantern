"""Independent Firefly receiver. Execute with python3 -IBS replay.py."""
import json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from fields import WIDTHS,check,digest
from verify import N,P,G,LEAF,TOP,opt,records,checkpacket
from controls import controls
from mixed import experiment
def getinputs():
    d=R.parent/'data'
    raw=(d/'rows.bin').read_bytes()
    seed=bytes.fromhex(json.loads((R.parent/'draw.json').read_bytes())['seed'])
    check(len(seed)==32,'seed')
    root_info=json.loads((d/'roots.json').read_bytes())
    pins={k:bytes.fromhex(root_info['b'+str(k)]) for k in (0,)+WIDTHS}
    wires={k:(d/f'b{k}.bin').read_bytes() for k in pins}
    return raw,seed,pins,wires
def check_all():
    raw,seed,pins,wires=getinputs()
    sid=digest(raw)
    groups,prices=records(raw)
    receipts={}
    for k in pins:
        v=checkpacket(wires[k],pins[k],sid,seed,k,groups,prices)
        check(v['wire']==TOP+G*LEAF+sum(s[k or opt(s)][0] for s in prices),'total size')
        receipts['b'+str(k)]=v
    adaptive=receipts['b0']['wire']
    best=min(WIDTHS,key=lambda b:(receipts['b'+str(b)]['wire'],-b))
    minimum=receipts['b'+str(best)]['wire']
    check(adaptive<=minimum,'optimal')
    negatives=controls(wires,pins,sid,seed,groups,prices)
    ties=sum(sum(s[k][0]==s[opt(s)][0]for k in WIDTHS)>1 for s in prices)
    summary=dict(source=sid.hex(),layouts=receipts,rows_once=N,checked_rows=N*len(pins),
        checked_fields=N*8*len(pins),width_comparisons=P*len(WIDTHS),tied_minima=ties,
        best_fixed=best,storage_advantage_bytes=minimum-adaptive,
        rejections=len(negatives),controls=negatives)
    summary["exploratory"]=experiment(raw,seed,groups,prices,sys.argv[1:]==["--record"])
    return summary
def main():
    data=check_all()
    result=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    path=R/'result.json'
    if sys.argv[1:]==['--record']:
        with path.open('xb')as f:f.write(result)
    check(path.read_bytes()==result,'replay')
    print('Firefly independent receiver PASS',data['checked_fields'],'fields,',data['rejections'],'negative controls')
if __name__=='__main__':main()
