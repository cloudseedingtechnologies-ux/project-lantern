"""Recreate the opposite-feasibility collision and independently check its repair."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
import sys,json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trim_ref
from fixtures import build, ROM
sys.path.insert(0,str(HERE.parent/"marked_probe"))
from row import pair


def require(p,t):
    if not p:
        raise ArithmeticError(t)


def h(b):
    return sha256(b).hexdigest()


def corners(box):
    """Tight range of the signed gate margin for fixed nearest vector (1,0,0,0)."""
    c,f,r,m = box
    scale = 1<<f
    require(not m and 2*(c[0]-r)>scale and c[0]+r<scale, "nearest first")
    require(all(2*(abs(x)+r)<scale for x in c[1:]), "nearest other")
    # X^2 - 100(X-1)^2 has derivative 200-198X > 0 on [0,1].
    lo = c[0]-r
    hi = c[0]+r
    low = (lo**2 - 100*(lo-scale)**2 - 99*sum((abs(x)+r)**2 for x in c[1:]))
    high = (hi**2 - 100*(hi-scale)**2 - 99*sum(max(0,abs(x)-r)**2 for x in c[1:]))
    require(low<=high, "order")
    return [low,high,2*f]


def one(data,want):
    old,packet=build(data)
    boxes=trim_ref.layout(data,packet,ROM)
    require(trim_ref.original(packet)==old, "legacy bytes")
    prior=trim_ref._port.layout(data,old,ROM)
    require(list(prior)==list(boxes) and len(boxes)==32, "coverage")
    require(all(prior[q]==v[0] for q,v in boxes.items()), "Port box mismatch")
    votes=[trim_ref.vote(*b) for b in boxes[1]]
    require(len(votes)==2 and votes[0]==((1,0,0,0),"HOLD")
            and votes[1]==((1,0,0,0),want), "verdict")
    lo,hi,exponent=corners(boxes[1][1])
    require((lo>0 if want=="YES" else hi<0), "strict margin")
    S=1<<exponent
    sizes=list(packet[277:285])
    return dict(raw_sha256=h(data), port_sha256=h(old), trim_sha256=h(packet),
                queries=len(boxes), marked=[q for q,v in boxes.items() if len(v)==2],
                n=packet[0], w=packet[1], d=packet[2]>>4, sizes=sizes,
                used=285+sum(sizes)+8*(packet[2]>>4),
                decisive_q=1, words_or_nearest=list(votes[1][0]), status=want,
                old_F=prior[1][1], new_F=boxes[1][1][1],
                margin_256=[(lo<<256)//S, -((-hi<<256)//S)],
                prior_signed_margin_box=corners(prior[1]), signed_margin_box=[lo,hi,exponent])


def main():
    rows=pair()
    report=[one(data,want) for data,want in zip(rows,("YES","IMPOSSIBLE"),strict=True)]
    x,y=report
    require(x["port_sha256"]==y["port_sha256"]=="cb5c79d75ab058bbde0a89f29e708e364a4f77f7dc7c84b6d85df776d3a4d37b","collision")
    require(x["trim_sha256"]!=y["trim_sha256"] and x["raw_sha256"]!=y["raw_sha256"],"identity")
    return report


if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
