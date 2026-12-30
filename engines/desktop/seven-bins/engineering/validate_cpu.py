"""Check every accelerated record and every input bank against already pinned traces."""
from pathlib import Path
import os,sys,json,csv,hashlib,lzma,random
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"scripts")]
from intake import need,sha,save,dump
from truth import js,ref,pin
import series_test as st,lean_cpu as new,final_trial,series
from collections import Counter

def controls(rom):
    r=random.Random(84841)
    steps=[None,False,True,1.,'0',-1,65536,0x3f81,0xbf81]
    invalid=[[],[[0,0,[0]*64,65537]], [[0,0,[0]*65,1]],[[-145,0,[0]*64,1]]]
    for v in steps:invalid.append([[0,0,[0]*63+[v],1]])
    for rows in invalid:
        try:new.build(rows)
        except ValueError:pass
        else:raise ValueError('accepted bad stream')
    count=0
    for a in (-144,-1,0):
        for c in (1,65536):
            for w in range(0,0x3f80+1,64):
                words=[min(w+i,0x3f80)|(32768 if i&1 else 0) for i in range(64)]
                for lane in (words,[v^32768 for v in words]):
                    rows=[(a,3,lane,c)]
                    need(new.build(rows)==st.trial.stream.build(rows),"BF16")
                    count+=len(lane)
    for i in range(96):
        n=r.randint(1,65536//7) if i%3 else 1
        rows=[[r.randint(-144,0),j,[r.randrange(0x3f81)|(r.getrandbits(1)<<15) if i%4 else 0 for _ in range(64)],n] for j in range(7)]
        t=(0,1,-(1<<149),1<<85,(1<<85)+1,65535,65537,-(1<<85))[i%8]
        b=new.build(rows)
        need(b==st.trial.stream.build(rows) and new.decide(b,t,rom)==series.decide(b,t,rom),"dense or zero")
    point=0
    for k,a in [(64,1),(149,1),(149,65535),(132,32767)]:
        for j in range(13):
            for s in [-1,0,1]:
                q=[0]*13
                q[j]=s*((1<<600)-1)
                need(new.certificate(q,a,k)==series.certificate(q,a,k),"clipping")
                point+=1
    return dict(words=count,invalid=len(invalid),extra_calls=96,polynomial_probes=point)

def run(src,panels,legacy,dest):
    rom=(R/"scripts/series.bin").read_bytes()
    need(rom==series.provision(),"image")
    tested=controls(rom)
    h=hashlib.sha256()
    counts=Counter()
    def check(name,k,t,rows,old):
        b=new.build(rows)
        need(b==st.trial.stream.build(rows),"bank digest")
        out=new.decide(b,t,rom)
        report=final_trial.report(out[:10])
        data=js([k,report,out[10]])
        need(sha(data)==old,"CPU result "+k)
        h.update(data+b"\n")
        counts[name]+=1
    with lzma.open(R/"evidence/series/series.csv.xz","rt") as v:
        for (name,k,t,rows,o,*q),expected in zip(st.rows(src,panels,legacy),csv.DictReader(v),strict=True):
            need(name==expected["panel"] and k==expected["key"] and o==expected["bank"],"series record")
            check(name,k,t,rows,expected["record_sha256"])
    if (panels/"fourth").exists():
        p=panels/"fourth"
        pin(p/"RAW")
        with (p/"inputs.jsonl").open() as r,(p/"raw.jsonl").open() as g,(p/"proofs.jsonl").open() as u:
            for (key,_,_,t,rows,_),(k,v),(x,f) in zip(map(json.loads,r),map(json.loads,g),map(json.loads,u),strict=True):
                need(key==k==x,"D join")
                check("fourth",key,t,rows,sha(js([k,v["series"],f])))
    receipt=dict(controls=tested,matches=counts,records_sha256=h.hexdigest(),source=sha((H/"lean_cpu.py").read_bytes()))
    dump(dest,receipt)
    print(json.dumps(receipt,sort_keys=True))
if __name__=="__main__":
    os.umask(0o077)
    run(*(Path(p).resolve() for p in sys.argv[1:]))
