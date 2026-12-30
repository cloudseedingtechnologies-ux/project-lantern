"""Reconstruct first common passing prefixes from decisions independently."""
import csv,sys
from pathlib import Path
def require(ok):
    if not ok: raise ArithmeticError("ledger discrepancy")
def audit(root,study):
    def table(name):
        with (root/study/(name+'.csv')).open() as f:return list(csv.DictReader(f))
    rows,groups=table('decisions'),table('groups')
    branches={'box':'mid global adapt real ball_real','joint':'fixed global sphere joint ball_real joint_real','precision':'global joint ball_real fp16 fp16_back_bf16 fp32 fp32_back_bf16'}[study].split()
    def key(x):return (x['split'],x['group'],x['tau_pct'],x.get('extrema','0'))
    require(len(rows)==(3432 if study=='box' else 1716))
    require(len(groups)==len(set(map(key,groups)))==(132 if study=='box' else 66))
    for group in groups:
        selected=[r for r in rows if key(group)==key(r)]
        n=int(group['heads'])
        require(len(selected)==13*n)
        first={}
        last=None
        for b in range(13):
            h=[r for r in selected if int(r['blocks'])==b]
            require(len(h)==n and set(int(x['head']) for x in h)==set(range(n)))
            require(len(set(x['levels'] for x in h))==1)
            bits=list(map(int,h[0]['levels'].split('_')))
            require(sum(bits)==4*b and len(bits)==4 and (not last or sorted(a-y for a,y in zip(bits,last))==[0,0,0,4]))
            last=bits
            for col in branches:
                if all(x[col]=='1' for x in h):first.setdefault(col,b)
            if study!='precision':
                if all(x[branches[0]]=='1' or x['global']=='1' for x in h):first.setdefault('either',b)
        for col in branches:require(str(first[col])==group[col])
        if study!='precision':require(first['either']==first['global']==first['adapt' if study=='box' else 'joint'])
        else:require(first['fp16']==first['fp32']==first['ball_real'] and first['global']==first['fp16_back_bf16']==first['fp32_back_bf16'])
    for mode in (['0','1'] if study=='box' else ['0']):
        gs=[r for r in groups if r.get('extrema','0')==mode]
        print(study,mode,[(k,sum(int(r[k]) for r in gs)) for k in branches])
    return rows
if __name__=='__main__':
    root=Path(sys.argv[1])
    _,a,b=[audit(root,k) for k in ('box','joint','precision')]
    for row,other in zip(a,b):
        require(all(row[k]==other[k] for k in row.keys()&other.keys()))
    print('PASS common-prefix audit')
