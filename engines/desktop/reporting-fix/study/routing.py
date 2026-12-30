"""Validate the reporting adapters with simulated routes. No native inference."""
from collections import Counter
import json
import struct
from data import sha,check,member,MODES
from ledger import calls,inspect,require_fields,save,table,parse,js

def expanded(b):
    # All archived BF16 inputs are finite. Widen to FP32, then FP64, exactly.
    f=struct.Struct("<"+str(len(b)//2)+"f")
    d=struct.Struct("<"+str(len(b)//2)+"d")
    q=bytearray(2*len(b))
    q[2::4]=b[::2];q[3::4]=b[1::2]
    return d.pack(*f.unpack(q))

def fits_float(z):
    if z is None: return True
    try:
        f=struct.pack("<64f",*struct.unpack("<64d",z))
    except OverflowError:
        return False
    return struct.pack("<64d",*struct.unpack("<64f",f))==z

def matrix(frames,oracle,root,out):
    base=list(calls(frames))
    wide=[sha(expanded(f.words)) for f in frames]
    cold=[sha(f.words) for f in frames]
    f32=[fits_float(c.z) for f,c in base]
    details=[];coverage=[]
    for label in ("g1-fp64","g1-refine","g1-bf16","stage0","stage1","fast","refine"):
        report=inspect((root/(label+".json")).read_bytes())
        rows=report["rows"]
        items=[]
        for j,(f,c) in enumerate(base):
            if label in ("g1-refine","fast","refine") and not c.fb: continue
            if label in ("g1-bf16","stage0","stage1") and not f32[j]: continue
            if label in ("stage0","stage1") and not c.z: continue
            items.append(j)
        recovered=[]
        for j,r in zip(items,rows,strict=True):
            f,c=base[j];o=oracle[j]
            is64=label in ("g1-fp64","g1-refine")
            sample="G1-f64/mock" if is64 else "G1-bf16/mock" if label=="g1-bf16" else "mock/layer-7"
            route={"g1-fp64":"GPU_TIER2","g1-refine":"CPU_REFINEMENT","g1-bf16":"GPU_STAGE1",
                   "stage0":"GPU_STAGE0","stage1":"GPU_STAGE1","fast":"CPU_FAST","refine":"CPU_REFINEMENT"}[label]
            fb=c.fb if is64 else -1 if label=="g1-bf16" else 1
            require_fields(r,index=j,mode=o["mode"],delivered=c.z is not None,
                           stored_sha256=(wide if is64 else cold)[f.i],sample=sample,
                           q_head=0,kv_head=0,tokens=f.t,fallback=fb,status=o["exact"],trace_valid=True,
                           z_sha256=o["z_sha256"],z64le=c.z.hex() if c.z else None,
                           route=route if c.z else "REFUSED")
            if o["miss_cause"]:
                check(r["status"]=="FAIL","missed by adapter")
                recovered.append(bytes.fromhex(c.raw))
            details.append(dict(probe=label,ordinal=j,raw_sha256=c.raw,stored_index=f.i,
                                requested=MODES[c.fmt],original_switch=c.fb,synthetic_switch=fb,
                                synthetic_route=r["route"],word_digest=r["z_sha256"],status=r["status"]))
        ss=report["summary"]
        check(not ss["invalid"] and not ss["held"] and not ss["policy_failures"],"adapter status")
        check(len(recovered)==(432 if label in ("g1-refine","fast","refine") else 864),"adapter misses")
        coverage.append(dict(adapter=label,rows=len(rows),accurate=ss["accurate"],wrong=ss["inaccurate"],
                             refusals=ss["refused"],recovered=len(recovered),disagreements=0,
                             ordered_recovered_sha256=sha(b"".join(recovered)),rows_sha256=report["rows_sha256"]))
    check(sum(not ok for ok in f32)==48,"FP32 scope")
    table(out/"adapter-matrix.csv",coverage)
    table(out/"adapter-keys.csv",details)
    return coverage

def events(root,out):
    cases=[]
    flags=[(15,0,0,0,0),(0,0,15,0,3),(5,5,5,0,3),(5,0,10,1,1)]
    hq,hk,t=20,4,132
    bf=lambda n: struct.pack("<f",float(n))[2:]
    q=[bytes(2*i)+bf(i+1)+bytes(126-2*i) for i in range(hq)]
    k=[bytes(128*t)]*hk
    v=[(bytes(126)+bf(i+1))*t for i in range(hk)]
    header=struct.pack("<4s7I",b"RKV1",t,hq,hk,64,7,4,1)
    digest=sha(header+b"".join(q+k+v))
    for i,(fast,refined,refusal,wrong,status) in enumerate(flags):
        data=(root/("fallback-"+str(i)+".json")).read_bytes()
        obj=inspect(data)
        info=parse(data)["files"][0]
        require_fields(info,file_sha256=digest,H_q=hq,H_kv=hk,T=t,cold_pages=1,
                       counts=obj["summary"],approx_mean_entropy_bits=None,hbm_speedup_vs_fast_dense=None)
        for h,row in enumerate(obj["rows"]):
            kv=h//5
            delivered=h<5+fast+refined
            incorrect=bool(i==3 and h==5)
            z=bytes(504)+struct.pack("<d",0 if incorrect else kv+1)
            route=("GPU_STAGE"+str(h%2)) if h<5 else (
                "CPU_FAST" if h<5+fast else "CPU_REFINEMENT" if delivered else "REFUSED")
            require_fields(row,index=0,q_head=h,kv_head=kv,stored_sha256=sha(q[h]+k[kv]+v[kv]),
                           delivered=delivered,z64le=z.hex() if delivered else None,route=route,
                           status="FAIL" if incorrect else "PASS" if delivered else "REFUSAL",
                           fast_attempted=h>=5,fast_ok=5<=h<5+fast,
                           refine_attempted=h>=5+fast,refine_ok=5+fast<=h<5+fast+refined)
        s=obj["summary"]
        require_fields(s,requests=20,delivered=20-refusal,accurate=20-refusal-wrong,
                       inaccurate=wrong,initial_returns=5,fast_attempts=15,fast_returns=fast,
                       refinement_returns=refined,refused=refusal,invalid=0,held=0,exit=status)
        cases.append(dict(scenario=i,initial_deliveries=5,fast_attempts=15,fast_deliveries=fast,
                          refined_deliveries=refined,refusals=refusal,wrong=wrong,
                          old_tier2_count=15-refined,old_tier3_count=refined,rows_sha256=obj["rows_sha256"]))
    check(cases[0]["rows_sha256"]!=cases[1]["rows_sha256"],"fast/refusal ambiguity survived")
    g1=inspect((root/"g1.json").read_bytes())
    require_fields(g1["summary"],requests=36,accurate=11,inaccurate=8,refused=17,policy_failures=2,
                   invalid=0,held=0,violations=10)
    for r in g1["rows"]:
        i=r["index"]%4
        expected="REFUSAL" if not r["delivered"] else "PASS" if i in (0,2) else "FAIL"
        require_fields(r,status=expected,must_refuse=i>=2,policy_failure=i>=2 and r["delivered"])
        if i==1 and r["delivered"]:
            require_fields(r,method="zero-for-nonzero",upper="1.000000000000000000")
    bad=inspect((root/"invalid.json").read_bytes())
    require_fields(bad["summary"],invalid=13,invalid_traces=13,invalid_delivered=9,
                   invalid_undelivered=4,refused=0,fast_attempts=0,refinement_attempts=0)
    table(out/"synthetic-fallback.csv",cases)
    return cases

def unresolved(source,out):
    m=parse(member(source,"real_kv_capture/real_kv_manifest.json",
            "6cfaae288e28ebad82a66fb6be2230805578e09826f2f70bd922f813dce5b82b"))
    raw={r["file"]:r for r in m["records"]}
    check(len(m["records"])==len(raw)==44 and sum(r["H_q"] for r in raw.values())==626,"manifest")
    paired=[]
    for machine,digest in [("jag","4f8af24c47798d7353fd679d674a43b385b4ae10a8968576a391970bb7019201"),
                           ("cth","fa88a7ea9e7c0902763f6a8c2301b6c0a8cfe708baf7e3bab395bdaec05356a6")]:
        a=parse(member(source,"results/"+machine+"_real_llm_eval.json",digest))
        files=a["files"]
        check(len(files)==44 and {r["file"] for r in files}==set(raw),"archive files")
        selected=[]
        for r in sorted(files,key=lambda r:r["file"]):
            f=raw[r["file"]]
            check(all(r[k]==f[k] for k in ("T","H_q","H_kv","cold_pages")),"geometry")
            check(f["bytes"]==32+128*(f["H_q"]+2*f["T"]*f["H_kv"]),"file length")
            check(r["s0_instant"]+r["s1_cert"]+r["t2_esc"]+r["t3_esc"]==r["H_q"] and r["t3_esc"]==0,
                  "reported route totals")
            if r["t2_esc"]:
                selected.append(dict(file=r["file"],layer=f["layer_idx"],T=f["T"],heads=f["H_q"],
                              tier2_flags=r["t2_esc"],rkv_sha256_reported=f["sha256"],
                              fast_deliveries="UNKNOWN",refusals="UNKNOWN"))
        check(len(selected)==5 and sum(r["tier2_flags"] for r in selected)==15,"Tier 2 ambiguity")
        paired.append(selected)
    check(paired[0]==paired[1],"reported file-level mismatch")
    table(out/"native-fallback-unresolved.csv",paired[0])
    return dict(reported_device_tables=2,reported_heads_per_table=626,reported_flags_per_table=15,
                files=paired[0],outcomes_recovered=0,verdict="HOLD",
                reason="Neither aggregate counts nor the historical digest identify fast deliveries versus refusals.")
