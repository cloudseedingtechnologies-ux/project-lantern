"""Independent physical and stored interval checks. No network, archive or original programs required."""
from pathlib import Path
from collections import Counter, defaultdict
import sys, hashlib, json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cohort, packet, taylor
from cohort import require, sha

def render(data):
    return (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode("utf8")

def label(x):
    return ' '.join('%04x'%v for v in x)

def numeric(v):
    return tuple(taylor.decode(w)for w in v)

def run():
    meta=cohort.metadata()
    require(len(meta)==125,"original count")
    stream_counts=Counter(m["queries"]for m in meta.values())
    shared=defaultdict(list)
    for m in meta.values():
        shared[m["packet"]].append(m["raw"])
    references=defaultdict(Counter)
    designated=defaultdict(Counter)
    available=defaultdict(Counter)
    profiles=[]
    full_ledger=hashlib.sha256()
    unique={}
    examples={}
    addresses=Counter()
    event_set=set()
    for (p,n,f,rows,calls),(pp,nn,raw,packet_bytes) in zip(cohort.cases(),cohort.wires(),strict=True):
        require((p,n)==(pp,nn) and rows==cohort.unpack(raw),"input agreement")
        m=meta[p,n]
        group=m["group"]
        layout=packet.layout(m,packet_bytes)
        require(m["raw"]not in unique,"raw repetition")
        unique[m["raw"]]=set()
        sites=tuple(sorted({(r[0],r[1])for r in rows}))
        require(len(sites)==m["sites"],"raw support")
        oracle=taylor.Original(rows)
        local=Counter()
        marks=Counter()
        ledger=hashlib.sha256()
        minproj=2049
        maxproj=0
        peak=0
        for call in calls:
            a,b,qid=call["a"],call["b"],call["event"]
            require(qid not in event_set and (a,b)not in unique[m["raw"]],"duplicate identity")
            unique[m["raw"]].add((a,b))
            event_set.add(qid)
            truth=oracle.check(a,b,call["words"])
            require(truth["nearest"]==call["nearest"] and truth["feasible"]==call["feasible"],("raw result",p,n,a,b))
            field=layout[(a,b)]
            candidate=packet.audit(call,field,truth)
            proj=len({a*x+b*y for x,y in sites})
            minproj=min(proj,minproj)
            maxproj=max(proj,maxproj)
            delivered=call["decision"]=="YES"
            different=delivered and call["nearest"]!=call["words"]
            signed=different and numeric(call["nearest"])==numeric(call["words"])
            excl=call["decision"]=="IMPOSSIBLE"
            readings=Counter(calls=1,delivered=int(delivered),impossible=int(excl),
                   held=int(not (delivered or excl)),different_values=int(different and not signed),
                   zero_sign_only=int(signed),true_zero_targets=int(truth["zeros"]==15),
                   exact_zero_coordinates=truth["zeros"].bit_count(),
                   ties=truth["ties"].bit_count(),nearest_negative_zero_coordinates=truth["negative_zero"].bit_count(),
                   polynomial_identity_cases=int(truth["threshold_identity"]),
                   credits=call["credits"],visits=call["visits"],public_reads=call["public_reads"],
                   attempts=call["attempts"],online_read_bytes=call["public_reads"]+512*call["visits"],
                   projected_scores=proj,designated=int(call["target"]),
                   prior_abstentions=int(call["carry_decision"]=="HOLD"),
                   gain_yes=int(call["carry_decision"]=="HOLD" and delivered),
                   gain_no=int(call["carry_decision"]=="HOLD" and excl))
            peak=max(peak,call["credits"])
            for k,condition in (("numeric",different and not signed),("sign",signed),("strict",excl),
                                ("zero",truth["zeros"]==15),("revision",call["carry_decision"]=="HOLD")):
                if condition and k not in examples:
                    examples[k]=dict(panel=p,name=n,raw=m["raw"],ordinal=call["index"],q=[a,b],event=qid,
                                 decision=call["decision"],reported=label(call["words"]),nearest=label(call["nearest"]))
            addresses[call["route"]]+=1
            local.update(readings)
            if call["target"]:
                marks.update(readings)
            audit=dict(raw=m["raw"],packet=m["packet"],index=call["index"],q=[a,b],event=qid,p=proj,
                       actual=call["words"],candidate=candidate,truth=truth)
            ledger.update(render(audit))
        local.update(streams=1,sites=m["sites"],zero_sites=m["zero_sites"],zero_rows=m["zero_rows"],
                     setup=m["setup"],raw_seal=m["raw_reads"],public_seal=m["public_reads"])
        for k in ["all",group]:
            references[k].update(local)
            designated[k].update(marks)
        for t in (257,381,558,2048):
            if m["sites"]<=t:
                available[t].update(local)
        profile=dict(group=group,panel=p,name=n,family=f,raw=m["raw"],packet=m["packet"],
                     minimum_projection=minproj,maximum_projection=maxproj,peak=peak,**local,
                     ordered_transcript=ledger.hexdigest())
        profiles.append(profile)
        full_ledger.update(render(profile))
    combined=references["all"]
    for key,wanted in dict(calls=61499,delivered=59381,impossible=2118,held=0,different_values=1020,
                            zero_sign_only=99,setup=312403053,credits=11225069,designated=767,
                            gain_yes=2,gain_no=2).items():
        require(combined[key]==wanted,key)
    require(len(event_set)==sum(map(len,unique.values()))==combined["calls"],"unique addresses")
    require(stream_counts=={1:11,16:1,544:113} and len(shared)==117,"coverage")
    return dict(status="PASS",archive_sha256=cohort.ZIP_PIN,manifest_sha256=cohort.MANIFEST_PIN,
                input_wire_bytes=20480,packet_wire_bytes=15872,query_slots_checked=125*544,
                independent_physical_calls=combined["calls"],signed_coordinates=4*combined["calls"],
                price_source="published Split estimates and recorded numerical credits",
                physical_scale=960,weight_fraction_bits=1152,taylor_degree=300,weights_sha256=taylor.weight_digest(),
                distinct_wires=len(unique),distinct_packets=len(shared),shared_packets={k:v for k,v in shared.items()if len(v)>1},
                score_lengths=stream_counts,routes=addresses,per_group=references,
                designated_subset=designated,at_most_sites=available,examples=examples,profiles=profiles,
                profile_digest=full_ledger.hexdigest())

if __name__=="__main__":
    require(len(sys.argv)==1,"usage")
    print(json.dumps(run(),indent=2,sort_keys=True))
