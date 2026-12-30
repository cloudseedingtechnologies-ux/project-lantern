"""Direct packet-position decoder for the historical Split data.

This is an independent offline format and ordinary-integer comparison.
It does not run the archived meter or produce new Split packets.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cohort import require, ADDRESSES
from taylor import nearest, probed, DIGITS

GRID=tuple(sorted(ADDRESSES))

def layout(meta, packet):
    total=meta["tails"]
    require(len(packet)==15872 and 0<=total<=544,"packet length or tail count")
    width=max(w for w in range(1,65)if (128//w)*19>=total)
    code=65 if 0<total<=38 else width
    bits=522 if code==65 else 8*width+12
    mode={"X":1,"Y":2,"Step":3,"Empty":0}[meta["route"]]
    require(meta["tail_bits"]==(bits if total else 0),"tail precision")
    slots=128//width
    skip=bytearray(packet)
    count=0
    result={}
    for i,q in enumerate(GRID):
        page,column=divmod(i,46)
        if column==0:
            before=count
            footer=page*512+506
            require(packet[footer:footer+6]==bytes((code,count%256,count//256,mode,0,0)),"header footer")
            skip[footer:footer+6]=bytes(6)
        ptr=page*512+11*column
        tag=packet[ptr+10]
        skip[ptr:ptr+11]=bytes(11)
        digits=int.from_bytes(packet[ptr:ptr+10],"little")
        low=[(digits>>(20*k))&1048575 for k in range(4)]
        if tag>=16:
            require(tag==16+count-before and count<total,"tail order")
            chunk,slot=divmod(count,slots)
            start=512*(12+chunk)+slot*4*width
            stop=start+4*width
            require(stop<=15872 and stop<=512*(13+chunk),"tail extent")
            highs=[int.from_bytes(packet[p:p+width],"little",signed=True)for p in range(start,stop,width)]
            skip[start:stop]=bytes(stop-start)
            centers=[(h<<20)+r for h,r in zip(highs,low,strict=True)]
            require(max(map(abs,centers))<(33<<bits),"tail range")
            rec=dict(centers=centers, fraction=bits, mask=0, radius=2,
                     action="split" if bits==522 else "carry", pages=[page+1,13+chunk])
            count+=1
        else:
            magnitude=[t%524288 for t in low]
            levels=[max(0,t//2048-1)for t in magnitude]
            centers=[((a-2048*b)<<b)*(-1 if t>=524288 else 1)
                     for t,a,b in zip(low,magnitude,levels,strict=True)]
            rec=dict(centers=centers, fraction=4, mask=tag, radius=2<<max(levels),
                     action="header",pages=[page+1])
        result[q]=rec
    require(count==total and len(result)==544 and not any(skip),"unused bytes or missing tails")
    return result

def audit(call,record,true):
    f=record["fraction"]
    pages=record["pages"]
    require((call["bits"],call["route"],call["visits"])==(f,record["action"],len(pages)),"packet format")
    step=DIGITS-f
    r=record["radius"]
    mask=record["mask"]
    box=[]
    proposals=[]
    for i,(c,(lo,hi)) in enumerate(zip(record["centers"],true["box"],strict=True)):
        if mask&(1<<i):
            require(lo==hi==0,"incorrect zero")
            box.append((0,0))
            proposals.append(0)
        else:
            a,b=c-r,c+r
            require(a<<step<=lo<=hi<=b<<step,"physical box")
            box.append((a,b))
            code=nearest(c,f)
            # This historical packet format returned positive zeros on strict
            # negative underflow. The physical reference keeps those signs.
            proposals.append(code if code!=32768 else 0)
    minimum,maximum=probed(proposals,box,f)
    # For a symmetric interval, the distance to any BF16 output is bounded
    # below by the gap from its center to a nearest word minus the radius.
    tiny=all(2*max(abs(a),abs(b))<=1<<f for a,b in box)
    if maximum<=0:
        verdict="YES"
    elif minimum>0 or (tiny and true["zeros"]!=15):
        verdict="IMPOSSIBLE"
    else:
        verdict="HOLD"
    require(call["decision"]==verdict and call["words"]==(proposals if verdict=="YES"else []),"gate")
    return proposals
