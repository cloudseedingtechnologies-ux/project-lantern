"""Reconstruct one draw and check every physical row using its own frozen validator."""
import sys,os,runpy,json
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parent
sys.path.insert(0,str(H))
from trial import pin
from intake import need,dump
def main(n,result,out):
    need(n in ("1","2","3","4"),"panel")
    which=n if n!="1" else ""
    pin(R/("LOCK"+which))
    pin(R/("DRAW"+which))
    ch=R/("challenge"+which)
    pin(ch/"SHA256SUMS")
    seed=bytes.fromhex((R/("SEED"+which)).read_text())
    need(len(seed)==32,"seed")
    m=json.loads(result.read_bytes())
    x=runpy.run_path(str(ch/"blind.py"))["validate"](seed)
    n=x.get("count",x.get("cases"))
    digest=x.get("ordered_keys_sha256",x.get("identity_digest"))
    need(m["total"]==n==m["distinct"] and digest==m["identity_digest"],"identity order and count")
    if "distinct_normalized_banks" in x:
        need(x["distinct_normalized_banks"]==m["orientations"],"normalized banks")
    need(x["families"]=={fam:sum(scores["wide"].values()) for fam,scores in m["by_family"].items()},"family counts")
    dump(out,x)
    print(n,digest)
if __name__=="__main__":
    os.umask(0o077)
    main(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
