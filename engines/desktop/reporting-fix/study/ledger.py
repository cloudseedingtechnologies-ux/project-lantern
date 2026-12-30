"""Independent identity joins and consistency checks, always after scoring."""
from collections import Counter
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import struct

from data import check, member, sha, MODES, SERIAL

MISSED = "4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b"
PRIOR = "f3d2e90951a9b9e619e9e6dda5314d0e9d9472c78485818948e3486646a40b2e"
WITNESS = "ad3686568a51a00865ed0f985a6bec4ed2a581b96554811be8a15e53c6f06238"

def js(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def save(path,data):
    with path.open("xb") as f: f.write(data)
    check(path.read_bytes()==data,"output changed on readback")

def table(path,rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    save(path,s.getvalue().encode("ascii"))

def require_fields(r,**fields):
    for k,v in fields.items():
        check(k in r and r[k]==v and type(r[k]) is type(v),"mismatch "+k+" at "+str(r.get("index")))

def strict_object(pairs):
    obj=dict(pairs)
    check(len(pairs)==len(obj),"repeated JSON member")
    return obj

def parse(b):
    def invalid(x): raise ValueError("invalid JSON "+x)
    return json.loads(b,object_pairs_hook=strict_object,parse_constant=invalid)

def lines(b):
    return [parse(l) for l in b.splitlines()]

def inspect(b):
    report=parse(b)
    obj=report.get("report",report)
    require_fields(obj,schema="lantern-report-1",width=64,scale=1,relative_tolerance="1/10")
    rows=obj["rows"]
    packed=b.split(b'"rows":[\n',1)[1].split(b'\n],"rows_sha256"',1)[0].replace(b',\n',b'\n')+b'\n'
    check(sha(packed)==obj["rows_sha256"] and lines(packed)==rows,"complete per-row digest")
    ss=obj["summary"]
    statuses=Counter(r["status"] for r in rows)
    check(set(statuses)<={"PASS","FAIL","HOLD","REFUSAL","INVALID"},"verdict")
    num=lambda test: sum(bool(test(r)) for r in rows)
    delivered=num(lambda r:r["delivered"])
    for r in rows:
        if r["delivered"]:
            check(r["status"]!="REFUSAL" and len(r["z64le"])==1024 and
                  r["z_sha256"]==sha(bytes.fromhex(r["z64le"])),"delivered words")
        else:
            check(r["status"] in ("REFUSAL","INVALID") and r["z64le"] is r["z_sha256"] is None,
                  "non-delivery cannot earn accuracy")
        if r["upper"] is not None:
            u=Fraction(r["upper"])
            check(u>=0 and (r["status"]!="PASS" or u<=Fraction(1,10)),"display bound")
        check(r["policy_failure"] is (r["must_refuse"] and r["delivered"]),"policy")
        if not r["trace_valid"]:
            check(r["status"]=="INVALID","trace failure")
    counts=dict(requests=len(rows),delivered=delivered,accurate=statuses["PASS"],
                inaccurate=statuses["FAIL"],refused=statuses["REFUSAL"],invalid=statuses["INVALID"],
                held=statuses["HOLD"],invalid_delivered=num(lambda r:r["delivered"] and r["status"]=="INVALID"),
                invalid_undelivered=num(lambda r:not r["delivered"] and r["status"]=="INVALID"),
                invalid_traces=num(lambda r:not r["trace_valid"]),required_refusals=num(lambda r:r["must_refuse"]),
                policy_failures=num(lambda r:r["policy_failure"]),
                violations=num(lambda r:r["policy_failure"] or r["status"] in ("FAIL","INVALID")),
                mandatory_refused=num(lambda r:r["status"]=="REFUSAL" and r["must_refuse"]),
                nonmandatory_refusals=num(lambda r:r["status"]=="REFUSAL" and not r["must_refuse"]),
                zero_targets=num(lambda r:r["zero_target"] is True),
                bounded=num(lambda r:r["upper"] is not None),
                unknown_routes=num(lambda r:r["trace_valid"] and r["initial_tier"] is None),
                refinement_cert_declines=num(lambda r:r["trace_valid"] and r["refine_computed"] and not r["refine_ok"]))
    for k,flag in (("fast_attempts","fast_attempted"),("fast_returns","fast_ok"),
                   ("initial_returns","initial_ok"),("poisoned_initial","poisoned"),
                   ("refinement_attempts","refine_attempted"),("refinement_vectors","refine_computed"),
                   ("refinement_returns","refine_ok")):
        counts[k]=num(lambda r:r["trace_valid"] and r[flag])
    counts["max_upper_over_bounded_only"]=max((r["upper"] for r in rows if r["upper"] is not None),
                                                key=Fraction,default=None)
    counts["exit"]=2 if not rows or counts["invalid"] else 1 if counts["violations"] else (
        3 if counts["held"] or counts["nonmandatory_refusals"] or not delivered else 0)
    require_fields(ss,**counts)
    check(set(counts)==set(ss),"unknown summary item")
    check(len(rows)==delivered+counts["refused"]+counts["invalid_undelivered"],"conservation")
    return obj

def calls(frames):
    for f in frames:
        for c in f.calls:
            yield f,c

def identities(frames,rows):
    for (f,c),r in zip(calls(frames),rows,strict=True):
        require_fields(r,sample="capture",index=f.i,q_head=0,kv_head=0,tokens=f.t,
                       input="BF16" if f.width==2 else "FP64",mode=MODES[c.fmt],
                       fallback=c.fb,raw_sha256=c.raw,stored_sha256=sha(f.words),
                       delivered=c.z is not None,z_sha256=sha(c.z) if c.z else None,
                       z64le=c.z.hex() if c.z else None,trace_valid=True,must_refuse=False,
                       initial_tier=None,route="ARCHIVE" if c.z else "REFUSED")
        check(all(r[s] is None for s in ("initial_ok","fast_attempted","fast_ok","refine_attempted",
                 "refine_computed","refine_ok","observed_active","observed_poison")),"invented events")

def history(top,frames,report,oracle,out):
    rows=report["rows"]
    identities(frames,rows)
    old=lines(member(top,"expected/serial/serial.jsonl",SERIAL))
    prior=lines(member(top,"expected/history/history.jsonl",PRIOR))
    changes=[];misses=[];groups={};counts=Counter();causes=Counter()
    for (f,c),x,y,r,o in zip(calls(frames),old,prior,rows,oracle,strict=True):
        mode=MODES[c.fmt]
        basic=dict(index=f.i,fallback=c.fb,raw_sha256=c.raw)
        require_fields(o,**basic,mode=mode,stored_sha256=r["stored_sha256"],wire_sha256=f.wire,z_sha256=r["z_sha256"])
        require_fields(x,**basic,format=mode,exact=o["exact"],
                       host="NO DELIVERY" if o["legacy"]=="REFUSAL" else o["legacy"])
        require_fields(y,**basic,format=mode,stored_sha256=r["stored_sha256"],
                       widened_sha256=r["z_sha256"],status=o["exact"])
        require_fields(r,status=o["exact"])
        oldgrade=o["legacy"];grade=r["status"];cause=o["miss_cause"]
        counts[oldgrade+" -> "+grade]+=1
        recovered=oldgrade=="PASS" and grade=="FAIL"
        check(recovered==(cause is not None),"miss cause")
        g=groups.setdefault((mode,c.fb),Counter())
        g["calls"]+=1;g["retained"]+=grade=="PASS";g["refusals"]+=grade=="REFUSAL"
        g["wrong"]+=grade=="FAIL";g["previous_flags"]+=oldgrade=="FAIL";g["recovered"]+=recovered
        g["accurate_lost"]+=o["exact"]=="PASS" and grade!="PASS"
        g["new_refusals"]+=o["exact"]!="REFUSAL" and grade=="REFUSAL"
        item=dict(index=f.i,format=mode,fallback=c.fb,original_path=c.path,
                  old=oldgrade,independent=o["exact"],corrected=grade,cause=cause,
                  method=r["method"],upper=r["upper"],stored_sha256=r["stored_sha256"],
                  raw_sha256=c.raw,wire_sha256=f.wire,query_sha256=o["query_sha256"],
                  nominal_sha256=sha(c.nominal) if c.nominal else None,final_sha256=r["z_sha256"])
        changes.append(item)
        if recovered:
            require_fields(r,zero_target=False,method="zero-for-nonzero",upper="1.000000000000000000")
            check(all(z==0 for z in struct.unpack("<64d",c.z)),"nonzero miss")
            check((x["host_reference"]==[])==(cause=="reference_zero") and float.fromhex(x["host_norm"])==0,
                  "source of collapse")
            misses.append(item);causes[cause]+=1
    check(len(rows)==len({(r["index"],r["mode"],r["fallback"]) for r in rows})
           ==len({r["raw_sha256"] for r in rows})==3708,"request population")
    check(counts=={"PASS -> PASS":1584,"PASS -> FAIL":864,"FAIL -> FAIL":252,"REFUSAL -> REFUSAL":1008},
          "historical transition table")
    check(causes=={"reference_zero":144,"squares_zero":720},"cause totals")
    miss_digest=sha(b"".join(bytes.fromhex(r["raw_sha256"]) for r in misses))
    check(miss_digest==MISSED,"wrong missed identities")
    check(len({r["index"] for r in misses})==144 and
          len({(r["stored_sha256"],r["format"],r["fallback"]) for r in misses})==864,"miss population")
    bins=[dict(format=mode,fallback=fb,**g) for (mode,fb),g in groups.items()]
    check(len(bins)==6 and all(b["calls"]==618 and b["recovered"]==144 for b in bins),"bin totals")
    good_zero=sum(r["zero_target"] is True and r["status"]=="PASS" for r in rows)
    check(good_zero==report["summary"]["zero_targets"]==108,"correct zero controls")
    table(out/"per-call.csv",changes)
    table(out/"recovered-864.csv",misses)
    table(out/"by-format-switch.csv",bins)
    return dict(summary=report["summary"],rows_sha256=report["rows_sha256"],
                accurate_retained=counts["PASS -> PASS"],accurate_lost=sum(b["accurate_lost"] for b in bins),
                previous_flags_retained=counts["FAIL -> FAIL"],
                missed_recovered=len(misses),missed_remaining=0,miss_causes=causes,
                ordered_missed_raw_hashes_sha256=miss_digest,transitions=counts,
                new_refusals=sum(b["new_refusals"] for b in bins),zero_target_correct=good_zero,disagreements=0,
                changed_output_bytes=0,by_format_switch=bins)

def extras(top,witness,controls,wr,cr,labels,out):
    identities(witness,wr["rows"]);identities(controls,cr["rows"])
    prior=lines(member(top,"expected/history/proposals.jsonl",WITNESS))
    for ref,r in zip(prior,wr["rows"],strict=True):
        require_fields(ref,index=r["index"],format=r["mode"],fallback=r["fallback"],
                       stored_sha256=r["stored_sha256"],widened_sha256=r["z_sha256"],
                       status="WITHHELD" if r["status"]=="REFUSAL" else r["status"])
    require_fields(wr["summary"],requests=3708,accurate=2748,refused=960,inaccurate=0,held=0,invalid=0)
    votes=[]
    for ref,r,f in zip(labels,cr["rows"],controls,strict=True):
        require_fields(r,status=ref["expected"],z64le=ref["z"])
        votes.append(dict(name=f.label,index=f.i,expected=ref["expected"],actual=r["status"],method=r["method"],
                          precision=r["precision"],mode=r["mode"],fallback=r["fallback"]))
    require_fields(cr["summary"],requests=237,accurate=106,inaccurate=104,invalid=18,refused=9,held=0)
    table(out/"synthetic.csv",votes)
    return {"counterfactual_witness":{"pass":2748,"withheld":960,"wrong":0,"observed_native_calls":0},
            "independent_controls":cr["summary"]}
