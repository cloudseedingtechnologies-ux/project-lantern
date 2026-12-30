"""Optional external archive comparison. No ZIP members are executed or extracted."""
from pathlib import Path
from contextlib import closing
import sys, zipfile, io, csv, lzma, json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cohort as c
import packet
from cohort import sha, require

def archive(z):
    expected=c._inventory()
    names=z.namelist()
    keys={c.STEM+"/"+k for k in expected}|{c.STEM+"/SHA256SUMS"}
    require(len(names)==len(keys)==1049 and set(names)==keys,"complete file inventory")
    bound=set(c.members())
    for name in names:
        payload=z.read(name)
        k=name.split("/",1)[1]
        if k=="SHA256SUMS":
            require(payload==c._file("Carry.SHA256SUMS"),"manifest match")
        else:
            require(sha(payload)==expected[k],"archive hash "+k)
            if k in bound:
                require(payload==c._file(k),"re-read "+k)
    return len(names),len(bound)

def record(info,key,call,meta,field):
    require(info["indices"]=={"Split":0} and len(info["body"])==1 and
            info["trees"]==meta["method_packets"],"method binding")
    require(all(info[k]==meta[k] for k in ("panel","name","family","raw","seal")),"source link")
    require(info["prior"]==call["prior_event"] and tuple(int(info[t])for t in ("a","b"))==key
            and int(info["target"])==call["target"] and int(info["index"])==call["index"]
            and c.words(info["nearest"])==call["nearest"] and info["feasible"]==call["feasible"],"reference link")
    v=info["body"][0]
    require(v["credits"]==call["credits"]==c.tariff(v["units"]),"cost")
    require(v["opens"]==[] and v["visits"]==field["pages"] and
            v["rom_bytes"]==call["public_reads"] and v["denied"]is None,"loads")
    require(v["attempts"]==len(v["trace"])==1 and v["words"]==call["words"] and
            v["status"]==("YES" if v["words"]else "HOLD") and v["outcome"]==call["decision"],"decision")
    tr=v["trace"][0]
    require(all(tr[k]==field[k] for k in ("action","centers","fraction","radius","mask")),"decoded values")
    if v["outcome"]=="YES":
        require(tr["ok"] and tr["words"]==v["words"] and tr["cost"]==v["credits"] and v["negative"]is None,
                "positive proof record")
    else:
        require(not tr["ok"] and tr["negative"]==v["negative"] and tr["cost"]<v["credits"]
                and v["negative"]["impossible"] and v["negative"]["cost"]==v["credits"],
                "negative proof record")

def check_source(path):
    data=Path(path).read_bytes()
    require(len(data)==82582010 and sha(data)==c.ZIP_PIN,"external ZIP")
    groups={}
    meta=c.metadata()
    with zipfile.ZipFile(io.BytesIO(data))as z:
        members,bound=archive(z)
        for group in c.GROUPS:
            parent=c.STEM+"/records/c"+group+"/"
            split=c.STEM+"/records/s"+group+"/"
            prior=csv.DictReader(io.StringIO(lzma.decompress(z.read(parent+"ledger.csv.xz")).decode(),newline=""))
            lines=lzma.LZMAFile(io.BytesIO(z.read(split+"events.jsonl.xz")))
            totals=dict(events=0,credits=0,opens=0,bytes=0)
            with closing(lines):
                for (p,n,_,_,calls),(pp,nn,raw,wire) in zip(c.cases(group),c.wires(group),strict=True):
                    require((p,n)==(pp,nn),"order")
                    m=meta[p,n]
                    layout=packet.layout(m,wire)
                    for x in calls:
                        old=next(prior)
                        b=next(lines)
                        require(b[-1:]==b"\n" and sha(b[:-1])==x["event"],"event digest")
                        q=x["a"],x["b"]
                        require(old["event"]==x["prior_event"] and old["raw"]==m["raw"] and old["name"]==n
                                and old["panel"]==p and old["family"]==m["family"] and int(old["index"])==x["index"]
                                and (int(old["a"]),int(old["b"]))==q and int(old["target"])==x["target"]
                                and old["feasible"]==x["feasible"] and c.words(old["nearest"])==x["nearest"]
                                and old["Carry_vote"]==x["carry_decision"] and c.words(old["Carry_actual"])==x["carry_words"]
                                and int(old["Carry_cost"])==x["carry_credits"],"Carry antecedent")
                        info=json.loads(b)
                        record(info,q,x,m,layout[q])
                        totals["events"]+=1
                        totals["credits"]+=x["credits"]
                        totals["bytes"]+=x["visits"]*512+x["public_reads"]
                require(next(prior,None)is None and lines.read(1)==b"","trailing events")
            groups[group]=totals
    count=sum(x["events"]for x in groups.values())
    credits=sum(x["credits"]for x in groups.values())
    require((count,credits)==(61499,11225069),"source total")
    return dict(archive_sha256=c.ZIP_PIN,members=members,hashes=members-1,
                direct_original_files=bound,events=count,credits=credits,panels=groups)

if __name__=="__main__":
    require(len(sys.argv)==2,"usage: python3 -IBS source.py PATH_TO_CARRY_ZIP")
    print(json.dumps(check_source(sys.argv[1]),sort_keys=True,indent=2))
