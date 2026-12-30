"""Read-only Ledger for Lantern45. Uses saved bytes only. No native or producer code.
Usage from the private branch root: python3 -IBS legacy-study/transcripts.py NEW_OUTPUT_DIR
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import cache
from pathlib import Path
import csv, hashlib, io, json, os, struct, sys, zlib

BASE=Path("verified/legacy")
MANIFEST="9abe0955a41b6266bac7b7c55fb77f3a010d90cc8dee3ef443a9af4923274fa2"
COBALT="925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478"
MODES=("FP64","FP32","BF16")
ROUTES=("fast","tier1A","tier1B","refused")
def need(x,m):
    if not x: raise ValueError(str(m))
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
    m=(BASE/"SHA256SUMS").read_bytes()
    need(sha(m)==MANIFEST,"manifest")
    names=set()
    for line in m.decode().splitlines():
        h,n=line.split("  ",1)
        p=BASE/n
        need(n not in names and not p.is_symlink() and sha(p.read_bytes())==h,n)
        names.add(n)
    need(len(names)==42 and names|{"SHA256SUMS"}=={p.relative_to(BASE).as_posix() for p in BASE.rglob("*") if p.is_file()},"inventory")
def read(s):return (BASE/"payload"/s).read_bytes()
def data(s):return json.loads(read(s))
def frame(b):return struct.pack("<I",len(b))+b
def hx(s,n):
    b=bytes.fromhex(s)
    need(b.hex()==s and len(b)==n,"observed word length")
    return b
def splitrows(b):
    need(len(b)%128==0,"BF16 rows")
    return list(struct.iter_unpack("<64H",b))
@cache
def unit(x):
    """Exact number of units of 2**-133."""
    e=(x>>7)&255
    need(e!=255,"nonfinite BF16")
    return (-1 if x&32768 else 1)*((128+(x&127))<<(e-1) if e else x&127)
def extra(b,offset,n):
    out={}
    for j in range(n):
        i,x=struct.unpack_from("<HB",b,offset+3*j)
        need(i<8192 and i not in out and 1<=x<=15,"exception")
        out[i]=x
    return out
@cache
def decode_page(page):
    h,k,*planes=page
    need(len(h)==832 and zlib.crc32(h[:828])==int.from_bytes(h[828:],"little"),"header CRC")
    need(tuple(zlib.crc32(x) for x in page[1:])==struct.unpack_from("<6I",h,2),"payload CRCs")
    if len(k)!=16384:
        need(len(k)==12352 and k[0]<255 and k[1]<=20,"packed keys")
        ke=extra(k,2,k[1])
        words=[]
        for j in range(8192):
            ex=k[0]-16*ke.get(j,0)-((k[8256+j//2]>>(4*(j%2)))&15)
            need(0<=ex<=254,"key exponent")
            v=k[64+j]
            words.append(((v&128)<<8)+(ex<<7)+(v&127))
        k=struct.pack("<8192H",*words)
    need(h[0]<255 and (h[1]<=8 or h[1]==255),"value format")
    need([len(p) for p in planes]==[4096,2048,2048,4096,4096 if h[1]==255 else 0],"plane lengths")
    ve=extra(h,786,h[1]) if h[1]!=255 else {}
    words=[ve.get(i,0) for i in range(8192)]
    for off,octet in enumerate(b"".join(planes)):
        if octet:
            for bit in range(8):
                if octet & (128>>bit):words[8*(off%1024)+bit]|=1<<(15-off//1024)
    for j,w in enumerate(words):
        ex=h[0]-((w&15)*16+((w>>8)&8)+((w>>12)&7))
        need(0<=ex<=254,"value exponent")
        words[j]=(w&32768)|(ex<<7)|((w>>4)&127)
    for j,actual in enumerate(struct.unpack_from("<64d",h,26)):
        need(F(sum(unit(x) for x in words[j::64]),1<<140)==F(actual),"mean")
    return k,struct.pack("<8192H",*words)
def collect(b):
    out={}
    for line in b.decode("ascii").splitlines():
        x=line.split(" ")
        if x[0]=="I":
            need(len(x)==6 and x[1] not in out,"case")
            name=x[1]
            rec=out[name]=dict(shape=tuple(map(int,x[2:5])),query=hx(x[5],256),parts=[],calls={},first=[])
        elif x[0]=="P":
            need(len(x)==4 and int(x[1])==len(rec["parts"]) and not rec["calls"],"packet order")
            rec["parts"].append(hx(x[3],int(x[2])))
        elif x[0]=="W":
            need(len(x)==4 and not rec["calls"],"legacy weight observation")
            rec["first"].append(sha(line.encode()+b"\n"))
        elif x[0]=="R":
            need(len(x)==12 and x[1] in ("0","1","2") and x[2] in ("0","1"),"mode")
            key=(MODES[int(x[1])],"on" if x[2]=="1" else "off")
            need(key not in rec["calls"],"duplicate setting")
            rec["calls"][key]=x
        else:raise ValueError("record")
    for r in out.values():
        need(list(r["calls"])==[(m,b) for m in MODES for b in ("on","off")],"six settings")
    return out
def observed(name,r,meta):
    n,pages,sinks=r["shape"]
    q=r["query"]; parts=r["parts"]
    need(sinks==4 and 1<=pages<=511 and n>=sinks+pages*128 and len(parts) in (8,9),"shape")
    need(not any(q[0::4]+q[1::4]),"BF16 widening")
    qb=b"".join(q[j+2:j+4] for j in range(0,256,4))
    hot=parts[0];page=parts[1:8];tr=parts[8:]
    nhot=n-128*pages
    need(len(hot)==nhot*256,"hot rows")
    for b in tr:need(len(b)==174 and zlib.crc32(b[:-4])==int.from_bytes(b[-4:],"little"),"trailer CRC")
    ck,cv=decode_page(tuple(page))
    hk,hv=hot[:nhot*128],hot[nhot*128:]
    cold=b"".join(frame(b) for b in page)
    w=hashlib.sha256(frame(q)+frame(hot))
    for _ in range(pages):w.update(cold)
    for b in tr:w.update(frame(b))
    expanded=w.hexdigest()
    if "expanded_wire_sha256" in meta:
        need((meta["pages"],meta["repeated_cold_pages"],meta["hot"],meta["tokens"])==(pages,pages,nhot,n),"page multiplicity")
        need(sha(cold)==meta["cold_page_sha256"] and sha(q)==meta["scaled_query_sha256"] and expanded==meta["expanded_wire_sha256"],"expanded fixture")
    else:need(expanded==meta["wire_sha256"],"one page")
    h=hashlib.sha256(qb)
    for hotrows,coldrows in ((hk,ck),(hv,cv)):
        h.update(hotrows[:128*sinks])
        for _ in range(pages):h.update(coldrows)
        h.update(hotrows[128*sinks:])
    facts=dict(case=name,tokens=n,pages=pages,sinks=sinks,hot=nhot,query_fp32_sha256=sha(q),query_bf16_sha256=sha(qb),
        parts=[[j,len(b),sha(b)] for j,b in enumerate(parts)],expanded_wire_with_query_sha256=expanded,
        observed_frames_with_query_sha256=sha(frame(q)+b"".join(map(frame,parts))),stored_bf16_sha256=h.hexdigest(),
        repeated_page_model=pages>1,weight_record_sha256=r["first"])
    # Group exact dot products, using the declared page multiplicity.
    groups=defaultdict(lambda:[0,[0]*64])
    qq=[unit(w) for w in splitrows(qb)[0]]
    for keys,vals,reps in [(hk,hv,1),(ck,cv,pages)]:
        for key,vec in zip(splitrows(keys),splitrows(vals),strict=True):
            score=sum(unit(a)*b for a,b in zip(key,qq,strict=True))
            g=groups[score];g[0]+=reps
            for j,v in enumerate(vec):g[1][j]+=reps*unit(v)
    need(sum(c for c,v in groups.values())==n,"number of physical tokens")
    return facts,groups
def target(groups):
    # Equal mean over every exact score class yields the exact softmax vector.
    need(all(not any(v[1:]) for c,v in groups.values()),"axis")
    means={F(v[0],c<<133) for c,v in groups.values()}
    if len(means)==1:
        a=means.pop()
        return "equal group means",a,a
    # A positive singleton at the lower score, zero background at the higher.
    low,high=sorted(groups)
    (n,v),(m,z)=groups[low],groups[high]
    need(n==1 and v[0]>0 and z[0]==0,"tail")
    # 1-x <= exp(-x) <= 1/(1+x) for 0<x<1. Square 168 times
    # with integer outward rounding at each step, then apply monotonicity.
    Q=1<<2048
    x=F(high-low,1<<(266+168))
    need(0<x<1,"range reduction")
    lo=int(Q*(1-x));hi=-((-Q*x.denominator)//(x.denominator+x.numerator))
    for _ in range(168):lo,hi=lo*lo//Q,-((-hi*hi)//Q)
    need(0<lo<=hi and ((hi-lo)<<100)<lo,"tail width")
    both=[F(a*v[0],(m*Q+a)<<133) for a in (lo,hi)]
    return "positive singleton",*both
def unpack(raw,n):
    return tuple(map(F,struct.unpack("<%dd"%n,raw)))
def returned(raw,mode):
    if mode=="FP64":return raw
    vec=struct.unpack("<64d",raw)
    fw=struct.pack("<64f",*vec)
    need(struct.pack("<64d",*struct.unpack("<64f",fw))==raw,"not on FP32 grid")
    if mode=="FP32":return fw
    need(not any(fw[::4]+fw[1::4]),"not on BF16 grid")
    return b"".join(fw[j+2:j+4] for j in range(0,256,4))
def verdict(r,mode,flag,saved,lo,hi):
    status=int(r[4]);ok=r[3]=="1"
    need(status in range(4) and r[3] in ("0","1") and ok==(status!=3),"return")
    need(r[5:9]==[str(int(j==status)) for j in range(4)],"native counts")
    need(flag=="on" or status in (0,3),"selective fallback")
    need(saved["route"]==ROUTES[status] and saved["outcome"]==("certified" if ok else "refused"),"CSV outcome")
    b=hx(r[9],48)
    out=dict(return_record_sha256=sha((" ".join(r)+"\n").encode()),budget_hex=b.hex(),
             reported_outcome=saved["outcome"],route=ROUTES[status],cohort=saved["cohort"])
    if not ok:
        need(r[-2:]==["-","-"] and not saved["first_word"] and not saved["bound_hex"],"refused output")
        minpos=F(1,1<<{"FP64":1074,"FP32":149,"BF16":133}[mode])
        excluded=lo>0 and 11*hi<10*minpos
        return dict(**out,accuracy="NO_DELIVERY",positive_below_grid=excluded)
    yraw,zraw=hx(r[10],512),hx(r[11],512)
    h,z,e=unpack(yraw,64),unpack(zraw,64),unpack(b,6)
    final=returned(zraw,mode)
    first="0x"+final[:len(final)//64][::-1].hex()
    need(first==saved["first_word"] and F(float.fromhex(saved["bound_hex"]))==e[5],"CSV output and bound")
    def distance(v,t):return (v[0]-t)**2+sum(a*a for a in v[1:])
    # Convex squared tests have their maximum on one of the two endpoints.
    checks=dict(accuracy=all(100*distance(z,t)<=t*t for t in (lo,hi)),
        pre_cover=all(distance(h,t)<=e[5]**2 for t in (lo,hi)),
        debit_sum=min(e)>=0 and sum(e[:4])<=e[5],
        output_charge=sum((a-b)**2 for a,b in zip(h,z,strict=True))<=e[4]**2)
    need(all(checks.values()),(saved["case"],mode,flag,checks))
    return dict(**out,**{k:"PASS" if v else "FAIL" for k,v in checks.items()},first_word=first,
                nominal_f64le_sha256=sha(yraw),final_widened_f64le_sha256=sha(zraw),final_requested_le_sha256=sha(final))
def report():
    verify()
    rows=read("results/rows.csv")
    table={}
    for x in csv.DictReader(io.StringIO(rows.decode())):
        k=x["case"],x["mode"],x["selective_fallback"]
        need(k not in table,"duplicate row")
        table[k]=x
    need(len(table)==180,"denominator")
    captures={};facts=[];calls=[];physical=set()
    for suite in ("defaults","router"):
        old="original" if suite=="defaults" else "original_router"
        inputs=[f"inputs/cross/{old}.txt",f"inputs/cross/guard_{suite}.txt",f"results/O0/{suite}.txt",f"results/O3/{suite}.txt"]
        blobs=[read(f) for f in inputs]
        captures.update({k:sha(v) for k,v in zip(inputs,blobs,strict=True)})
        for opt in ("O0","O3"):
            need(data(f"results/{opt}/build.json")["runs"][suite]["transcript"]==sha(blobs[-1]),"build receipt")
        need(blobs[-1]==blobs[-2],"two output transcripts")
        def ip(b):return [s for s in b.splitlines() if s.startswith((b"I ",b"P "))]
        need(all(ip(b)==ip(blobs[-1]) for b in blobs[:3]),"query or packet disagreement across captures")
        meta=data(f"results/O3/{suite}.json")["candidate"]["inputs"]
        subjects=collect(blobs[-1]);need(subjects.keys()==meta.keys(),"case names")
        for name,r in subjects.items():
            af,g=observed(name,r,meta[name])
            method,lo,hi=target(g)
            facts.append(dict(**af,suite=suite,method=method,target_lo=str(lo),target_hi=str(hi)))
            for (mode,flag),rec in r["calls"].items():
                k=name,mode,flag
                pk=(af["stored_bf16_sha256"],af["query_fp32_sha256"],mode,flag)
                need(pk not in physical,"ambiguous stored tensor key")
                physical.add(pk)
                v=verdict(rec,mode,flag,table[k],lo,hi)
                calls.append(dict(case=name,mode=mode,selective_fallback=flag,
                    stored_bf16_sha256=pk[0],query_fp32_sha256=pk[1],
                    expanded_wire_with_query_sha256=af["expanded_wire_with_query_sha256"],**v))
    need(list(table)==[(r["case"],r["mode"],r["selective_fallback"]) for r in calls],"all names and settings")
    # Pair outcomes only within Lantern45. A delivered ON answer is a format
    # witness for the same input/format OFF, never an OFF delivery.
    bysetting={(r["case"],r["mode"],r["selective_fallback"]):r for r in calls}
    transitions=Counter()
    for name,mode,flag in bysetting:
        if flag!="on":continue
        a,b=bysetting[name,mode,"on"],bysetting[name,mode,"off"]
        need(a["stored_bf16_sha256"]==b["stored_bf16_sha256"],"pair")
        transitions[a["accuracy"]+" to "+b["accuracy"]]+=1
        if a["accuracy"]=="PASS" and b["accuracy"]=="NO_DELIVERY":
            need(not b["positive_below_grid"],"contradictory refusal")
            b["feasible_witness_on_sha256"]=a["final_requested_le_sha256"]
        elif a["accuracy"]==b["accuracy"]=="PASS":
            need(a["final_requested_le_sha256"]==b["final_requested_le_sha256"],"on/off word difference")
        elif a["accuracy"]==b["accuracy"]=="NO_DELIVERY":
            need(a["positive_below_grid"] and b["positive_below_grid"],"unclassified refusal")
    def counts(x):
        return dict(total=len(x),accurate=sum(r["accuracy"]=="PASS" for r in x),refused=sum(r["accuracy"]=="NO_DELIVERY" for r in x),
            refused_with_paired_legal_word=sum("feasible_witness_on_sha256" in r for r in x),impossible_by_minpos=sum(r.get("positive_below_grid",False) for r in x),routes=dict(Counter(r["route"] for r in x)))
    info=dict(scope="Lantern45 only. Physical inputs, observed deliveries, exact one-tenth accuracy and selected charges. Historical certified is the CSV label. No new candidate evidence or production certification.",
        source_manifest=MANIFEST,rows_csv_sha256=sha(rows),captures=captures,
        fixtures=len(facts),physical_inputs=len({r["stored_bf16_sha256"] for r in facts}),requests=len(physical),
        folded_pages=sum(r["repeated_page_model"] for r in facts),trailer_cases=sum(len(r["parts"])==9 for r in facts),
        refusal_note="The reported exclusions span all cohorts. A paired ON delivery with the same physical input and format proves output attainability for some OFF refusals, without implying route availability or credit.",
        by_reference_method=dict(Counter(r["method"] for r in facts)),
        totals=counts(calls),on_to_off=dict(transitions),by_switch={f:counts([r for r in calls if r["selective_fallback"]==f]) for f in ("on","off")},
        by_mode_switch={m+"/"+f:counts([r for r in calls if r["selective_fallback"]==f and r["mode"]==m]) for m in MODES for f in ("on","off")},
        by_cohort={c:counts([r for r in calls if r["cohort"]==c]) for c in sorted(set(r["cohort"] for r in calls))},
        transcript="O0 and O3 identical. I and P lines also byte-equal to both earlier captures. Query and packet identities are for original framed bytes including zero lengths. Expanded wire uses u32le lengths, widened Q, hot packet, seven cold packets per page and optional trailer once.",
        storage="BF16 Q, then K then V, little-endian in logical row order. Each K or V stack consists of the four sinks, repeated cold page and remaining hot rows. Multiplicities come from the saved format. Recomputed expanded wire digests match the archived commitments. Repeated pages were represented by one packet group and cannot be re-observed individually. Final requested words are recovered by exact narrowing of captured binary64 and validated by reverse widening.",
        cobalt=dict(sha256_required=COBALT,status="HOLD",paired=None,gains=None,losses=None,
           next="Pin original Cobalt JSONL before parsing. Obtain physical transcripts, independently decode and check shape, query, packets, ordered stored words and settings. Resolve ambiguity before any bidirectional join. Missing records are incomplete."))
    return info,facts,calls
def write(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"readback")
def main(d):
    os.umask(0o077)
    info,facts,calls=report()
    d.mkdir(mode=0o700)
    write(d/"legacy.json",(json.dumps(info,indent=2,sort_keys=True)+"\n").encode())
    for n,arr in [("inputs",facts),("calls",calls)]:
        write(d/(n+".jsonl"),b"".join((json.dumps(a,sort_keys=True,separators=(",",":"))+"\n").encode() for a in arr))
    write(d/"SHA256SUMS","".join(sha(p.read_bytes())+"  "+p.name+"\n" for p in sorted(d.iterdir())).encode())
    print(json.dumps(info["totals"],sort_keys=True))
if __name__=="__main__":main(Path(sys.argv[1]))
