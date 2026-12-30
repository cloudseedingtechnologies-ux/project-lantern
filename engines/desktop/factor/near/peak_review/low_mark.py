"""A marked low-precision Peak354 example. The two extreme occupancies matter."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from low_search import f,poly,multiply,embed
from proofs498 import physical
import peak_ref
from proof_cases import check_box
from forward import sha,hold,split


def example(balanced=True):
    u=53
    p=poly(26)
    # Coefficients of P26(X) times [11(X^53-1)^2 - 6X^53].
    z=embed([x-5*y for x,y in zip(multiply(p,11,u),[0]*u+p+[0]*u,strict=True)])+[0]
    hold(len(z)==257 and max(map(abs,z))==726,'coefficient')
    n=[8]*256+[0]
    if balanced:n[0]=n[-1]=4
    return split([[c,v,-v,v,-v]for c,v in zip(n,z,strict=True)])


def inspect(data):
    out=dict(raw=sha(data),modes=[])
    for q,b,p in f.four(data):
        checks=[]
        seq=peak_ref.layout(data,p,f.rom(),quick=q,cold=b)
        for k,boxes in seq.items():
            truth=physical(data,k)
            v=[check_box(box,list(truth))for box in boxes]
            if boxes[0][1]!=3:checks.append([k,boxes[0][1],v])
        out['modes'].append(dict(quick=q,cold=b,header=p[:7].hex(),sha=sha(p),marks=checks))
    return out


def main():
    a,b=inspect(example(False)),inspect(example())
    hold(a['modes'][0]['marks'][0][1]>99,'unbalanced')
    for v in b['modes']:
        hold(v['header']=='860d00000e7000','balanced')
        hold([q for q,f,x in v['marks']if f==99]==[-7,-6,-5,5,6,7],'all marks')
    return dict(unbalanced=a,balanced=b,status='PASS')


if __name__=='__main__':print(json.dumps(main(),sort_keys=True,separators=(',',':')))
