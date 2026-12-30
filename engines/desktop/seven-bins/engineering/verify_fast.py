"""Check optimized CPU against prior centered ledger and exact product floors."""
from pathlib import Path
import sys,os,json,random,hashlib
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"post"),str(R/"scripts")]
import fast_center as fast,check_center as cc,centered as c,trial,final_trial,series
from truth import js,sha,dump,need,pin
def main(src,panels,legacy,dst):
    rom=(R/"scripts/series.bin").read_bytes()
    need(rom==c.provision(),"provision")
    pr=random.Random(83541020)
    def n():
        return pr.getrandbits(2418),pr.getrandbits(2400)
    def p(x):
        return (x[0]<<2400)+x[1]
    cases=[((0,0),(0,0)),((2**2418-1,2**2400-1),)*2]+[(n(),n()) for _ in range(2048)]
    for v,w in cases:
        need(p(fast.square(v))==p(v)**2>>4800 and p(fast.multiply(v,fast.w.split(w)))==p(v)*p(w)>>4800,"product")
    ticks=[0,1,-1,1<<149,-(1<<149),1<<85,(1<<85)+1,1<<84,65535,-65537,((1<<41)-1)//6]
    for i in range(300):
        t=pr.randrange(1+(1<<149))
        if i%2:t=pr.randrange(1<<38)<<pr.randrange(48)
        ticks.append(t if i%3 else -t)
    for t in ticks:
        sel=c.route(t)
        expected=series.smallpowers(t,rom[651:]) if sel else fast.w.powers(t,rom[:651])
        need(fast.powers(t,rom,sel)==expected,"weights")
    old=json.loads((R/"post/comparison.json").read_bytes())
    counts=Counter()
    h=hashlib.sha256()
    def apply(tag,k,t,stream):
        bank=fast.build(stream)
        need(bank==trial.stream.build(stream) and k==trial.key(t,stream),"bank")
        z=fast.decide(bank,t,rom)
        counts[tag]+=1
        rec=final_trial.report(z[:10])
        h.update(js([k,rec,z[10]])+b"\n")
        return rec,z[10]
    for tag,key,t,stream,*_ in cc.sources(src,panels,legacy):apply(tag,key,t,stream)
    need(sum(counts.values())==old["records"] and h.hexdigest()==old["complete_record_sha256"],"centered baseline")
    digest=h.hexdigest()
    q=panels/"fifth"
    if q.is_dir():
        pin(q/"RAW")
        with (q/"inputs.jsonl").open("rb") as inputs,(q/"raw.jsonl").open("rb") as raw,(q/"proofs.jsonl").open("rb") as side:
            for (k,_,_,t,rows,o),(k1,r),(k2,o2,pf) in zip(*[map(json.loads,s) for s in [inputs,raw,side]],strict=True):
                need(k1==k2==k and o==o2 and js(apply("E",k,t,rows))==js((r["centered"],pf["centered"])),"E")
    obj=dict(confirmed=dict(counts),count=sum(counts.values()),squares=len(cases),multiplies=len(cases),
             power_vectors=len(ticks),input_seed=83541020,sha256=sha((H/"fast_center.py").read_bytes()),
             retrospective_records=digest,all_records=h.hexdigest())
    dump(dst,obj)
    print(json.dumps(obj,sort_keys=True))
if __name__=="__main__":
    os.umask(0o077)
    main(*(Path(z).resolve() for z in sys.argv[1:]))
