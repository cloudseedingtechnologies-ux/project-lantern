"""Prespecified candidate stage. Each evaluation receives only integer bank and signed T.
A fresh draw imports the sealed generator. Reports are made only after raw hashes.
"""
import sys,json,hashlib,os,importlib.util,lzma
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from intake import need,save,sha,dump
import desktop as new
import stream

def js(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode("ascii")
def words(seq):
    return "".join("%04x"%h for h in seq)
def key(T,rows):
    return sha(js([T,sorted(rows)]))
def oriented(T,bank):
    d,*n=zip(*(bank if T>=0 else bank[::-1]))
    return sha(js([abs(T),d,n]))
def pin(path):
    for line in path.read_text().splitlines():
        h,f=line.split("  ",1)
        need(sha((path.parent/f).read_bytes())==h,f)
def bind(source):
    sys.path.insert(0,str(source))
    import capture,raw_trial
    raw_trial.frozen()
    sys.path.insert(0,str(source/"post"))
    import midpoint,separator
    need(Path(raw_trial.policy.__file__)==source/"policy.py","policy")
    rom=(source/"evidence/signed.bin").read_bytes()
    need(rom==raw_trial.policy.compile_rom(),"original ROM")
    rd,rc=[(HERE/("rom%d.bin"%a[1])).read_bytes() for a in (new.DIRECT,new.COMPACT)]
    need(rd==new.provision() and rc==new.provision(new.COMPACT),"Desktop ROM")
    return (raw_trial.policy,rom,midpoint,separator,rd,rc)

def encode(h):
    z,v,s,n,l,u,f,b,rule,pen=h
    return [words(z),v,s,int(n),l,u,None if f is None else sha(js(f)),b,rule,pen]

def run_one(bank,t,state):
    old,rom,patch,_,rd,rc=state
    a=encode(old.decide(bank,t,rom)+(160,"original",0))
    p=a
    if 0<abs(t)<=16:
        w,v,n,l,u=patch.smallbank(bank,t)
        s="ZERO" if l==u==0 else "POS" if l>0 else "NEG" if u<0 else "OPEN"
        p=encode((w,v,s,n,l,u,None,160,"tiny",0))
    d=encode(new.test(bank,t,rd))
    c=encode(new.test(bank,t,rc,new.COMPACT))
    f=encode(new.test(bank,t,rd,fixed=True))
    return dict(astra=a,patch=p,direct=d,compact=c,fixed=f)

def generator(seed):
    spec=importlib.util.spec_from_file_location("locked_blind",ROOT/"challenge/blind.py")
    g=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=g
    spec.loader.exec_module(g)
    yield from g.cases(seed)
def panel(which,source,state):
    if which=="fresh":
        need(sha((ROOT/"challenge/SHA256SUMS").read_bytes())=="a6f4d207b5634af51b03202067c13b83f6bde1c7076b406676c0d426315d8f31","generator")
        pin(ROOT/"challenge/SHA256SUMS")
        seed=bytes.fromhex((ROOT/"SEED").read_text())
        need(len(seed)==32,"seed")
        yield from generator(seed)
    elif which=="archive":
        with lzma.open(source/"evidence/inputs.jsonl.xz","rb") as f:
            for line in f:
                k,fam,serial,T,rows,orient,prior=json.loads(line)
                need(key(T,rows)==k and oriented(T,stream.build(rows))==orient,"archived input")
                yield fam,serial,T,rows
    elif which=="post":
        for h in (96,100,104,108,112):
            for feasible in (True,False):
                yield "midpoint",[h,int(feasible)],1,state[2].rows(h,feasible)
        for k in range(134,143):
            for sign in (-1,1):
                T,r,_=state[3].create(k,sign)
                yield "separator",[k,sign],T,r
    else:
        raise ValueError(which)

def capture_panel(source,which,out):
    pin(ROOT/"LOCK")
    state=bind(source)
    out.mkdir(mode=0o700)
    n=0
    with (out/"inputs.jsonl").open("xb") as inputs,(out/"raw.jsonl").open("xb") as raw:
        for family,serial,t,rows in panel(which,source,state):
            bank=stream.build(rows)
            k=key(t,rows)
            inputs.write(js([k,family,serial,t,rows,oriented(t,bank)])+b"\n")
            result=run_one(bank,t,state)
            raw.write(js([k,result])+b"\n")
            n+=1
        for f in (inputs,raw):
            f.flush()
            os.fsync(f.fileno())
    save(out/"RAW","".join(sha((out/f).read_bytes())+"  "+f+"\n"
                          for f in ("inputs.jsonl","raw.jsonl")).encode())
    pin(out/"RAW")
    need(n==dict(fresh=1408,archive=2400,post=28)[which],"missing rows")
    print(which,n,sha((out/"RAW").read_bytes()))

if __name__=="__main__":
    os.umask(0o077)
    capture_panel(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve())
