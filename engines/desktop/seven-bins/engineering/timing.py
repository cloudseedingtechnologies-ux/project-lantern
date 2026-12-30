"""Balanced rotation of CPython query routines on previously verified banks.
This is a time observation. Nothing in the deterministic results depends on it.
"""
from pathlib import Path
from time import perf_counter_ns as wall,process_time_ns as cpu
import os,platform,sys,statistics,hashlib,random,json,csv,io
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from intake import dump,save,need,sha
import trial as base,trial2,final_trial,wide,geometry,limbs,truth

def select(src):
    """Balanced by panel, independent of the outcomes in each panel."""
    answer=[]
    for which in ("archive","fresh","second","post"):
        path=src/which
        base.pin(path/"RAW")
        keys=[json.loads(l)[0] for l in (path/"raw.jsonl").open("rb")]
        want=set(sorted(keys,key=lambda k:sha(b'budget-study'+bytes.fromhex(k)))[:28])
        need(len(want)==28,'benchmark sample')
        for line,out in zip((path/"inputs.jsonl").open("rb"),(path/"raw.jsonl").open("rb"),strict=True):
            k=line[2:66].decode()
            if k not in want:
                continue
            key,family,i,t,rows,ori=json.loads(line)
            ident,res=json.loads(out)
            b=base.stream.build(rows)
            need(key==ident==k==base.key(t,rows) and base.oriented(t,b)==ori,'selection')
            answer.append((which,key,t,b,rows,res))
    need(len(answer)==112,"sample")
    random.Random(72480).shuffle(answer)
    return answer

def reference_pack(bank,t,policy,image):
    """New arithmetic comparator. Preserve v2.9 decisions and midchecks. Pack only its Gram dots."""
    L=policy.weights(t,image)
    b=bank if t>=0 else bank[::-1]
    d=[x[0] for x in b]
    den=sum(x*y for x,y in zip(d,L))
    near=True
    G=[[0]*(j+1) for j in range(4)]
    w=[]
    for h in range(1,65):
        a=[x[h] for x in b]
        n=sum(x*y for x,y in zip(a,L))
        i=policy.round_index(n,den)
        z=policy.unit(i)
        w.append(i if i>=0 else 32768-i)
        x=z+policy.unit(i-1)
        y=z+policy.unit(i+1)
        sl=(n<<1)-x*den
        sr=y*den-(n<<1)
        need(min(sl,sr)>=0 and max(sl,sr)>=policy.S,'midpoint')
        m=x if sl<=sr else y
        r=0
        for j,u in enumerate(a):
            r|=(u<<1)-m*d[j]
        near &= t==0 or min(sl,sr)>1<<342 or r==0
        wide.gram(G,a+[z])
    f,zz,C=geometry.polar(G,d)
    need(sum(map(abs,f))<1<<601,"coefficient")
    lo,hi=policy.local(f,L[1],t)
    s="ZERO" if lo==hi==0 else "POS" if lo>0 else "NEG" if hi<0 else "OPEN"
    return tuple(w),"YES" if lo>=0 else "NO" if near and hi<0 else "HOLD",s,near,lo,hi,f

def load(src):
    old,rom,patch,_,dr,cr=base.bind(src)
    l=limbs.provision()
    w=wide.provision()
    return {
      "astra":lambda b,t:old.decide(b,t,rom),
      "patched":lambda b,t:patch.smallbank(b,t) if 0<abs(t)<=16 else old.decide(b,t,rom),
      "packed_old":lambda b,t:reference_pack(b,t,old,rom),
      "direct":lambda b,t:base.new.test(b,t,dr),
      "polar":lambda b,t:geometry.decide(b,t,l),
      "wide":lambda b,t:wide.decide(b,t,w),
      "reference":lambda b,t:truth.ref.solve(b,t),
      "compact":lambda b,t:base.new.test(b,t,cr,base.new.COMPACT)
    },[("astra",old.compile_rom),("direct",base.new.provision),("polar",limbs.provision),("wide",wide.provision)]

def bench(src,results,dst):
    dst.mkdir(mode=0o700)
    samples=select(results)
    trials,images=load(src)
    keys=list(trials)
    for which,k,t,b,rows,rec in samples:
        orig=trials["astra"](b,t)
        need(orig==trials['packed_old'](b,t),"packing agreement")
        need(base.encode(orig+(160,"original",0))==rec["astra"],"baseline agreement")
        need(final_trial.report(trials["wide"](b,t))==rec["wide"],"wide agreement")
        need(trial2.report(trials["polar"](b,t))==rec["polar"],"polar agreement")
        need(base.encode(trials["direct"](b,t))==rec["direct"],"direct agreement")
        need(base.encode(trials["compact"](b,t))==rec["compact"],"compact agreement")
        p=trials["patched"](b,t)
        need((base.words(p[0]),p[1])==tuple(rec["patch"][:2]),"patch agreement")
        need(trials["reference"](b,t)['feasible']==(rec["wide"][1]=="YES"),"selected judgment")
    calls=[(b,t) for _,_,t,b,_,_ in samples]
    init=[]
    for name,fn in images:
        t0=cpu()
        for i in range(16):data=fn()
        init.append([name,len(data),(cpu()-t0)//16])
    obs=[]
    for i in range(len(keys)):
        for k in keys[i:]+keys[:i]:
            fn=trials[k]
            t0=wall()
            a=cpu()
            for b,t in calls:ans=fn(b,t)
            c=cpu()-a
            t1=wall()-t0
            obs.append([i,k,c,t1])
    parse=[]
    for i in range(3):
        t0=wall()
        a=cpu()
        for _,_,t,b,rows,_ in samples:u=base.stream.build(rows)
        parse.append([cpu()-a,wall()-t0])
    def median(k,i):return int(statistics.median([a[i] for a in obs if a[1]==k])/len(calls))
    info=dict(python=platform.python_version(),implementation=platform.python_implementation(),
        os=platform.system(),machine=platform.machine(),visible_affinity=len(os.sched_getaffinity(0)),
        sample=[[which,key] for which,key,*_ in samples],tiny=sum(0<abs(t)<=16 for b,t in calls),
        bank_input_rows=sum(len(q[4]) for q in samples),tokens=sum(sum(a[3] for a in q[4]) for q in samples),
        query_calls=len(calls),blocks=len(keys),rom_bytes_mean_cpu_ns=init,bank_build_cpu_and_wall_ns=parse,
        median_cpu_ns_per_query={k:median(k,2) for k in keys},median_wall_ns_per_query={k:median(k,3) for k in keys},
        batch_log=['rotation','method','cpu_ns','wall_ns'],batches=obs,
        scope="Warm checked banks. Eight rotating orders. CPython, synthetic CPU, one logical core. No native inference claim.")
    dump(dst/"timing.json",info)
    print(json.dumps(info["median_cpu_ns_per_query"],sort_keys=True))

if __name__=="__main__":
    os.umask(0o077)
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
