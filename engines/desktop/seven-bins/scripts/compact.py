"""Store one immutable computational trace per panel. Reconstruct earlier arms by projection."""
import os,sys,lzma,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from intake import need,save,sha,dump
from truth import pin
def put(a,b):
    data=a.read_bytes()
    p=lzma.compress(data,preset=5)
    need(lzma.decompress(p)==data,"xz")
    save(b,p)
    return dict(sha256=sha(data),bytes=len(data),xz=len(p))
def main(src,dest):
    dest.mkdir(mode=0o700)
    for name in ("third","second","fresh","post","archive"):
        a=src/(name+"-5")
        b=src/(name+"-grade-5")
        c=dest/name
        c.mkdir(mode=0o700)
        for f in ("RAW","truth.sha256"):
            pin(a/f)
            save(c/f,(a/f).read_bytes())
        need(not json.loads((b/"metrics.json").read_bytes())["failures"],"unresolved")
        obj={}
        for f in ("inputs.jsonl","raw.jsonl","truth.jsonl","judge.jsonl"):
            p=(b if f=="judge.jsonl" else a)/f
            if name=="archive" and f=="inputs.jsonl":
                # Exact inputs are preserved unmodified in the pinned v2.9 archive.
                obj[f]=dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()),regenerate="trial.panel/archive")
            else:
                obj[f]=put(p,c/(f+".xz"))
        for f in ("metrics.json","results.csv"):
            save(c/f,(b/f).read_bytes())
        dump(c/"ledger.json",obj)
        print(name,json.dumps({k:z.get("xz",0) for k,z in obj.items()}),flush=True)
if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
