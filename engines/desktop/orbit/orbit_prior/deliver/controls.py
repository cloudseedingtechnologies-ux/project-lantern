"""Positive, cancellation, rounding and mutation controls for the historical intake."""
from pathlib import Path
import sys,json,io,lzma,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cohort as c, packet as p, taylor as t
from cohort import require

def run():
    rejected=[]
    def deny(label,fn):
        try:
            fn()
        except (ValueError,ArithmeticError):
            rejected.append(label)
        else:
            raise ValueError("expected refusal "+label)
    # A constant mean exactly halfway between adjacent even/odd BF16 significands.
    base=((0,0,128,-128,128,-128),)*2+((0,0,1,-1,3,-3),)+((0,0,0,0,0,0),)*2045
    oracle=t.Original(base)
    hand=[(116<<7)+128,32768+(116<<7)+128,(116<<7)+130,32768+(116<<7)+130]
    tie=oracle.check(1,0,[])
    require(tie["ties"]==15 and tie["nearest"]==hand,"midpoint parity")
    require(oracle.check(1,0,hand)==tie,"positive reference")
    deny("wrong delivered values",lambda:oracle.check(1,0,[0]*4))
    deny("nonfinite delivery",lambda:oracle.check(1,0,[32640]*4))
    deny("zero query",lambda:oracle.check(0,0,[]))
    deny("boolean query",lambda:oracle.check(True,1,[]))
    deny("invalid query",lambda:oracle.check(17,0,[]))
    deny("truncated stream",lambda:t.Original(base[:-1]))
    deny("row out of range",lambda:t.Original(((0,129,0,0,0,0),)+base[1:]))
    # The two nonzero rows have equal scores at one query, distinct scores at another.
    zero_rows=((2,-2,1,0,0,0),(-2,2,-1,0,0,0))+((0,0,0,0,0,0),)*2046
    Z=t.Original(zero_rows)
    require(Z.check(1,1,[0]*4)["zeros"]==15 and Z.check(1,0,[])["zeros"]==14,"projection")
    deny("wrong zero",lambda:Z.check(1,0,[0]*4))
    # Arithmetic controls on a scaled lattice, without a physical realizability claim.
    point=[(10,10)]+[(0,0)]*3
    require(t.probed([9,0,0,0],point,0)==t.probed([11,0,0,0],point,0)==(0,0),"equality")
    require(t.probed([8,0,0,0],point,0)[0]>0,"outside")
    require([t.nearest(x,1)for x in (-3,-1,0,1,3)]==[32770,32768,0,0,2],"signed underflow")
    m=c.metadata("quest")
    panel,name,raw,wire=next(c.wires("quest"))
    meta=m[panel,name]
    require(c.sha(raw)==meta["raw"] and c.sha(wire)==meta["packet"],"positive wire")
    deny("padding",lambda:c.unpack(raw[:-1]+b"\x01"))
    deny("unused field bits",lambda:c.unpack(raw[:6]+b"\xff"+raw[7:]))
    deny("out of range tick",lambda:c.unpack(b"\xff\xff"+raw[2:]))
    deny("missing byte",lambda:c.unpack(raw[:-1]))
    deny("packet footer",lambda:p.layout(meta,wire[:506]+bytes([wire[506]^1])+wire[507:]))
    deny("packet padding",lambda:p.layout(meta,wire[:-1]+b"\x01"))
    deny("short packet",lambda:p.layout(meta,wire[:-1]))
    deny("wrong number of tails",lambda:p.layout(dict(meta,tails=0),wire))
    deny("unsupported group",lambda:c.metadata("absent"))
    deny("invalid budget",lambda:c.tariff({"Mult":-1}))
    _,_,_,rows,calls=next(c.cases("quest"))
    oracle=t.Original(rows)
    test=next(x for x in calls if x["target"]and x["decision"]=="YES")
    query=test["a"],test["b"]
    ref=oracle.check(*query,test["words"])
    other=t.Original(tuple((-x,-y,a,b,d,e)for x,y,a,b,d,e in rows))
    require(other.check(-query[0],-query[1],test["words"])==ref,"signed-key symmetry")
    field=p.layout(meta,wire)[query]
    p.audit(test,field,ref)
    deny("changed coordinate",lambda:p.audit(dict(test,words=[test["words"][0]^1]+test["words"][1:]),field,ref))
    deny("wrong route",lambda:p.audit(dict(test,route="header"),field,ref))
    deny("denial as delivery",lambda:p.audit(dict(test,words=[]),field,ref))
    deny("incorrect containment",lambda:p.audit(test,dict(field,centers=[v+8 for v in field["centers"]]),ref))
    source=io.StringIO(lzma.decompress(c._file("records/squest/ledger.csv.xz")).decode(),newline="")
    row=next(csv.DictReader(source))
    args=1,meta,set(meta["targets"])
    require(c._call(row,*args)==calls[0],"positive ledger")
    for field1,val in (("raw","0"*64),("seal","0"*64),("name","other"),("Split_cost","24577"),
                       ("index","2"),("target",str(1-int(row["target"])))):
        deny("ledger "+field1,lambda:c._call(dict(row,**{field1:val}),*args))
    return dict(status="PASS",negative_controls=len(rejected),refused=rejected,
                positive_controls=["nearest ties across both parities and signs","equality accepted on both sides",
                                "signed underflow","projection cancellation","physical reference delivery",
                                "signed key and query reversal","intact original and Split packet",
                                "verified original interval","matched event row"])

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
