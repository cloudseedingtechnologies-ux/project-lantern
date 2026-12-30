"""Input-only adjudication. Offline unbounded reference, run before joining method results."""
from pathlib import Path
import json,sys,hashlib,os
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"independent"),str(ROOT/"scripts")]
import referee as ref
from intake import need,save,dump,sha
def js(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def pin(path):
    for l in path.read_text().splitlines():
        s,f=l.split('  ',1)
        need(sha((path.parent/f).read_bytes())==s,f)
def get(line):
    key,family,i,t,rows,o=json.loads(line)
    need(sha(js([t,sorted(rows)]))==key,"identity")
    bank=ref.make_bank(rows)
    d,*n=zip(*(bank if t>=0 else bank[::-1]))
    need(sha(js([abs(t),d,n]))==o,"orientation")
    return key,family,i,t,bank,o
def main(src,dest):
    pin(ROOT/"LOCK")
    pin(src/"RAW")
    cnt=0
    with (src/"inputs.jsonl").open("rb") as s,dest.open("xb") as out:
        for line in s:
            key,family,i,t,bank,o=get(line)
            q=ref.solve(bank,t)
            out.write(js([key,o,q])+b"\n")
            cnt+=1
        out.flush()
        os.fsync(out.fileno())
    save(dest.with_suffix(".sha256"),(sha(dest.read_bytes())+"  "+dest.name+"\n").encode())
    pin(dest.with_suffix(".sha256"))
    print(cnt,sha(dest.read_bytes()))
if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
