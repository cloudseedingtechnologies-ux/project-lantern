"""Reproducible metadata, arithmetic and native-event checks on constructed rows."""
import sys,json
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from public import QUERY,solve,rows_for,fixture,masked_rows,raw
A=run_path(str(HERE/'audit.py'))
verify=A['verify_extra']
need=A['need']

def locations(code):
    size=20 if code<=32 else 10
    index=code-1 if code<=32 else code-33
    memory=list(range(15472,15872))+[512*j+k for j in range(30)for k in range(504,512)]
    return memory[size*index:size*(index+1)]

def layout():
    checks=Counter()
    expected=list(range(15472,15872))+[512*j+k for j in range(30)for k in range(504,512)]
    for codes in (range(1,33),range(33,97)):
        need([k for code in codes for k in locations(code)]==expected,'coverage')
        for code in codes:
            where=locations(code)
            for first in range(1,32):
                width,offsets,visits=A['_layout'](first,code)
                order=list(dict.fromkeys([first]+[1+j//512 for j in where]))
                need([j+k for j in offsets for k in range(width)]==where,'limb addresses')
                need(visits==order and len(order)<=4,'physical order')
                checks[len(order)]+=1
    return checks

def wrong(fn,*args):
    try:fn(*args)
    except ValueError:return 1
    raise ValueError('missed alteration')

def flip(data,j):
    val=bytearray(data)
    val[j]^=1
    return bytes(val)

def mutate(rows,q,code,result):
    base,tree,e=result
    i=QUERY.index(q)
    at=512*(i//18)+28*(i%18)
    rejected=0
    for pos in locations(code):
        rejected+=wrong(verify,rows,q,base,flip(tree,pos),e)
    for j in (0,5,10,15,20,25,26,27):
        rejected+=wrong(verify,rows,q,flip(base,at+j),tree,e)
        rejected+=wrong(verify,rows,q,base,flip(tree,at+j),e)
    for j in (0,26,27,15471):
        rejected+=wrong(verify,rows,q,base,flip(tree,j),e)
    for tag in (0,97,127):
        patch=bytearray(tree)
        patch[at+26]=(tag<<1)|(base[at+26]&1)
        rejected+=wrong(verify,rows,q,base,bytes(patch),e)
    for key in ('visits','attempts','opens','status','outcome','words','negative','denied'):
        bad=deepcopy(e)
        bad[key]='wrong'
        rejected+=wrong(verify,rows,q,base,tree,bad)
    for key in ('words','scale','box','ok','negative'):
        bad=deepcopy(e)
        bad['trace'][1][key]='wrong'
        rejected+=wrong(verify,rows,q,base,tree,bad)
    for order in (e['visits']+[e['visits'][0]],list(reversed(e['visits']))):
        if order!=e['visits']:
            rejected+=wrong(verify,rows,q,base,tree,dict(e,visits=order))
    # A negative signed coarse field must be extended by an unsigned limb.
    fields,_=raw(rows,q)
    p=int.from_bytes(base[at+25:at+27],'little')
    loc=locations(code)
    width=len(loc)//5
    drop=p-8*width
    j=next(j for j in range(1,5)if fields[j]<0 and fields[j]%(1<<drop))
    toward_zero=-((-fields[j])>>drop)
    trunc=bytearray(tree)
    wrong_value=toward_zero%(1<<(8*width))
    for k,b in enumerate(wrong_value.to_bytes(width,'little')):
        trunc[loc[j*width+k]]=b
    rejected+=wrong(verify,rows,q,base,bytes(trunc),e)
    return rejected

def run():
    address=layout()
    totals=Counter()
    outcome=Counter()
    examples={}
    for target,truth,small,large in [
            ('-5e-11','POSSIBLE','YES','YES'),('-1e-16','POSSIBLE','HOLD','YES'),
            ('-1e-19','POSSIBLE','HOLD','HOLD'),('0','POSSIBLE','HOLD','HOLD'),
            ('1e-19','IMPOSSIBLE','HOLD','HOLD'),('1e-16','IMPOSSIBLE','HOLD','IMPOSSIBLE'),
            ('5e-11','IMPOSSIBLE','IMPOSSIBLE','IMPOSSIBLE')]:
        sig,gap=solve(target)
        need(gap<1e-19,'target synthesis')
        q=(1,0)
        rows=rows_for(sig,q)
        oracle=A['T']['reference'](rows,q)
        need(oracle.feasibility==truth,'boundary ground truth')
        examples[target]=dict(truth=truth,bits16=small,bits32=large)
        codes=range(1,97) if target in ('-5e-11','0','5e-11') else (27,86)
        for code in codes:
            result=fixture(rows,q,code)
            e=result[2]
            need(verify(rows,q,*result),'refined query')
            need(e['outcome']==(large if code<=32 else small),'refinement decision')
            outcome[e['outcome']]+=1
            totals['completed']+=1
            if code in (27,86) and target in ('-5e-11','0','5e-11'):
                totals['rejected']+=mutate(rows,q,code,result)
    cases={}
    for q,code in [((15,1),1),((15,1),72),((-15,-1),21),((-15,-1),73),
                   ((1,0),27),((1,0),86),((1,1),32),((1,1),96)]:
        rows=masked_rows(sig) if q==(1,1) else rows_for(sig,q)
        result=fixture(rows,q,code)
        need(verify(rows,q,*result),'extra case')
        base,tree,e=result
        case=dict(q=q,code=code,visits=e['visits'])
        if q==(1,1):
            fields,mask=raw(rows,q)
            low=locations(code)
            width=len(low)//5
            need(mask==4 and fields[3]<0 and e['trace'][1]['box'][3]==(0,0),'zero mask')
            need(all(tree[k]==255 for k in low[3*width:4*width]),'unsigned all-ones limb')
            case.update(mask=mask,negative_rounded_zero=True)
        cases[code]=case
        totals['completed']+=1
        outcome[e['outcome']]+=1
    return dict(totals=totals,decisions=outcome,examples=examples,visits=cases,
                layouts_check_count=sum(address.values()),layouts_by_unique_reads=address,
                inputs={p:sha256((ROOT/p).read_bytes()).hexdigest()for p in
                ('quartz_review/audit.py','plane_truth/oracle.py','referee/truth.py','plane_math/audit.py')})

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
