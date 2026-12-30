"""Read the exact historical Split records from the bounded CPU Carry archive.

All public methods are read-only. Inputs belong to the private synthetic project.
No executable code from the source release is loaded.
"""
from pathlib import Path
from collections import Counter
import csv, hashlib, io, json, lzma, re

BOUND = Path(__file__).resolve().parent / "bound"
STEM = "Lantern-Desktop-Carry-v1.0.0"
ZIP_PIN = "25315e749b21191d702c2909ff1ed3a3acd447b327073cb51abdea91a31b8b40"
MANIFEST_PIN = "ef926c1ed3a7d995ce5d5163737f02d8895862c7146f191e141fd86356c705bb"
RECEIPT_PIN = "3cdfcf88b3b8254b35b6d3169730496c642ec1b98f2951b7c675d306df99ba90"
GROUPS = ("history","dev","fresh","blind","witness","quest")
PARENT = {"history":"dirhistory","dev":"dircontrols","fresh":"dirfresh"}
PRICE = dict(Add=1, Sub=1, USub=1, Mult=2, FloorDiv=8, RShift=1, LShift=1,
             BitAnd=1, abs=1, min=1, max=1, bit_length=1, Compare=1, isqrt=64, rom=4, wide=2)
HEX = re.compile(r"[0-9a-f]{64}\Z")
COLUMNS = ("panel,name,family,raw,index,a,b,target,feasible,nearest,prior,seal,event,"
           "Split_vote,Split_actual,Split_cost,Split_visits,Split_rom,Split_tries,Split_action,"
           "Split_bits,Carry_vote,Carry_actual,Carry_cost").split(",")
RAW = 20480
PACKET = 15872
ACTIVE = 14336
ADDRESSES = frozenset((a,b) for a in range(-16,17) for b in range(-16,17) if 1<=abs(a)+abs(b)<=16)

def require(test, why):
    if not test:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def _file(path):
    p=BOUND/path
    require(not p.is_symlink() and p.is_file() and p.resolve()==p, "bound file "+path)
    return p.read_bytes()

def _steps(group):
    require(group in GROUPS, "group")
    yield "s"+group
    yield "c"+group
    if group in PARENT or group=="blind":
        yield "h"+group
    if group in PARENT:
        yield PARENT[group]

def members():
    """Exact paths within the root of the unmodified historical release."""
    for group in GROUPS:
        for stage in _steps(group):
            yield "records/"+stage+"/summary.json"
            yield "records/"+stage+"/builds.jsonl.xz"
        yield "records/s"+group+"/ledger.csv.xz"
        yield "records/s"+group+"/packets.bin.xz"

def _inventory():
    blob=_file("Carry.SHA256SUMS")
    require(sha(blob)==MANIFEST_PIN,"Carry manifest")
    manifest={line[66:]:line[:64]for line in blob.decode("ascii").splitlines()}
    require(len(manifest)==1048 and set(members())<=manifest.keys(),"parent inventory")
    sidecar=_file(STEM+".zip.sha256")
    require(sidecar==(ZIP_PIN+"  "+STEM+".zip\n").encode("ascii"),"sidecar")
    receipt=_file(STEM+"-verification.json")
    require(sha(receipt)==RECEIPT_PIN,"receipt")
    info=json.loads(receipt)
    require(info["verification"]=="PASS" and info["archive"]["sha256"]==ZIP_PIN
            and info["archive"]["manifest_sha256"]==MANIFEST_PIN
            and info["sidecar_sha256"]==sha(sidecar),"prior pins")
    return manifest

def _member(manifest,path):
    data=_file(path)
    require(sha(data)==manifest[path],"Carry bytes "+path)
    return data

def tariff(units):
    require(set(units)<=PRICE.keys() and all(type(n)is int and n>=0 for n in units.values()),"charge units")
    return sum(PRICE[k]*n for k,n in units.items())

def unpack(raw):
    """Decode 2048 little-endian rows of six biased nine-bit ticks with zero padding."""
    require(type(raw)is bytes and len(raw)==RAW and not any(raw[ACTIVE:]), "raw store")
    rows=[]
    for i in range(0,ACTIVE,7):
        code=int.from_bytes(raw[i:i+7],"little")
        v=tuple(((code>>(9*k))&511)-128 for k in range(6))
        require((code>>54)==0 and max(v)<=128,"raw tick")
        rows.append(v)
    return tuple(rows)

def _sites(rows):
    sums={}
    for x,y,a,b,c,d in rows:
        key=x,y
        if key not in sums:
            sums[key]=[0,0,0,0,0]
        t=sums[key]
        t[0]+=1
        t[1]+=a
        t[2]+=b
        t[3]+=c
        t[4]+=d
    counts=[z[0]for z in sums.values()if not any(z[1:])]
    xs,ys=zip(*sums)
    return dict(sites=len(sums),zero_sites=len(counts),zero_rows=sum(counts),
                span_x=max(xs)-min(xs),span_y=max(ys)-min(ys))

def _parents(group,manifest):
    old=None
    tables=[]
    for name in _steps(group):
        prefix="records/"+name+"/"
        body=_member(manifest,prefix+"summary.json")
        summary=json.loads(body)
        require(summary["status"]=="PASS","source status")
        if old is not None:
            require(old.get("prior",old.get("comparators"))==sha(body),"ancestry link")
        old=summary
        lines=lzma.decompress(_member(manifest,prefix+"builds.jsonl.xz"))
        require(sha(lines)==summary["digests"]["builds.jsonl"],"source preparations")
        entries=lines.splitlines()
        require(len(entries)==summary["streams"],"stream count")
        tables.append(entries)
        if name=="s"+group:
            require(summary["key"]==("controls" if group=="dev" else group) and summary["methods"]==["Split"],"parent group")
            first=summary
    return first,zip(*tables,strict=True)

def _info(group,lines,raw,packet):
    chain=[json.loads(x)for x in lines]
    for i,(new,prior) in enumerate(zip(chain,chain[1:])):
        require(new["prior"]==sha(lines[i+1]),"prior preparation")
        require(all(new[k]==prior[k]for k in ("panel","name","family","raw","targets","queries")),"source identity")
        require(all(new[k][name]==val for k in ("trees","charges")for name,val in prior[k].items()),"prior method")
    rec=chain[0]
    require(len(raw)==RAW and len(packet)==PACKET and sha(raw)==rec["raw"]
            and sha(packet)==rec["trees"]["Split"],"original or packet digest")
    quartz=chain[-1]["build"]["Quartz"]
    split=rec["build"]["Split"]
    require(quartz["credits"]==tariff(quartz["units"])==rec["charges"]["Quartz"],"Quartz estimate")
    require(split["extra_estimate"]==tariff(split["extra_units"]) and
            quartz["credits"]+split["extra_estimate"]==rec["charges"]["Split"],"Split estimate")
    require(quartz["logical_raw_bytes"]==ACTIVE*quartz["logical_raw_passes"]
            and split["extra_raw_bytes"]%ACTIVE==0,"preparation reads")
    rows=unpack(raw)
    targets=[tuple(x)for x in rec["targets"]]
    require(len(set(targets))==len(targets) and set(targets)<=ADDRESSES, "designated keys")
    meta={k:rec[k] for k in ("panel","name","family","raw","queries")}
    meta.update(_sites(rows))
    meta.update(group=group, packet=rec["trees"]["Split"], seal=sha(lines[0]), targets=targets,
                method_packets=rec["trees"], method_estimates=rec["charges"], setup=rec["charges"]["Split"],
                raw_reads=quartz["logical_raw_bytes"]+split["extra_raw_bytes"],
                public_reads=quartz["rom_bytes"]+split["extra_rom_bytes"], route=split["route"],
                tails=split["tails"], tail_bits=split["bits"], quartz=quartz, extra=split)
    return meta,rows

def _sources(group):
    manifest=_inventory()
    which=GROUPS if group is None else (group,)
    seen=set()
    raw_ids=set()
    for label in which:
        header,builds=_parents(label,manifest)
        compressed=_member(manifest,"records/s"+label+"/packets.bin.xz")
        require(sha(compressed)==header["digests"]["packets.bin.xz"], "encoded packets")
        payload=lzma.decompress(compressed)
        step=RAW+PACKET
        require(len(payload)==step*header["streams"],"packet count")
        total=0
        for i,lines in enumerate(builds):
            start=i*step
            raw=payload[start:start+RAW]
            packet=payload[start+RAW:start+step]
            meta,rows=_info(label,lines,raw,packet)
            key=meta["panel"],meta["name"]
            require(key not in seen and meta["raw"]not in raw_ids,"repeated stream")
            raw_ids.add(meta["raw"])
            seen.add(key)
            total+=meta["queries"]
            yield meta,rows,raw,packet
        require(total==header["queries"],"queries per group")

def metadata(group=None):
    """Return source metadata keyed by (original panel, name), in original order."""
    return {(m["panel"],m["name"]):m for m,_,_,_ in _sources(group)}

def wires(group=None):
    """Yield (panel, name, padded physical input bytes, complete Split packet bytes)."""
    for m,_,raw,packet in _sources(group):
        yield m["panel"],m["name"],raw,packet

def words(label):
    if not label:
        return []
    require(re.fullmatch(r"[0-9a-f]{4}( [0-9a-f]{4}){3}",label),"word field")
    w=[int(x,16) for x in label.split()]
    require(all((x&32767)<32640 for x in w),"nonfinite word")
    return w

def _call(row,idx,meta,targets):
    require(None not in row and all(row[k]==meta[k]for k in ("panel","name","family","raw","seal"))
            and int(row["index"])==idx, "mispaired call")
    key=int(row["a"]),int(row["b"])
    target=int(row["target"])
    require(key in ADDRESSES and target==int(key in targets),"query or target")
    d=row["Split_vote"]
    nearest=words(row["nearest"])
    actual=words(row["Split_actual"])
    feasible=row["feasible"]
    require(len(nearest)==4 and d in ("YES","IMPOSSIBLE","HOLD")
            and feasible in ("POSSIBLE","IMPOSSIBLE") and bool(actual)==(d=="YES")
            and (d=="HOLD" or (d=="YES")== (feasible=="POSSIBLE")),"verdict")
    fee,visits,rom,tries,bits=map(int,(row["Split_"+k] for k in ("cost","visits","rom","tries","bits")))
    route=row["Split_action"]
    require(1<=fee<=24576 and rom==2 and tries==1 and 1<=visits<=2,"query budget")
    require((visits==1 and route=="header" and bits==4) or
            (visits==2 and route==("split" if bits==522 else "carry")
             and bits==meta["tail_bits"] and 0<bits<=522),"address route")
    require(HEX.fullmatch(row["event"]) and HEX.fullmatch(row["prior"]),"event id")
    return dict(a=key[0],b=key[1],decision=d,words=actual,nearest=nearest,feasible=feasible,
                credits=fee,visits=visits,public_reads=rom,attempts=tries,bits=bits,route=route,
                target=bool(target),index=idx,event=row["event"],prior_event=row["prior"],
                carry_decision=row["Carry_vote"],carry_words=words(row["Carry_actual"]),
                carry_credits=int(row["Carry_cost"]))

def cases(group=None):
    """Yield (panel, name, family, rows, ordered_calls). No address deduplication or padding."""
    manifest=_inventory()
    which=GROUPS if group is None else (group,)
    for label in which:
        require(label in GROUPS,"group")
        prefix="records/s"+label+"/"
        data=lzma.decompress(_member(manifest,prefix+"ledger.csv.xz"))
        header=json.loads(_member(manifest,prefix+"summary.json"))
        require(sha(data)==header["digests"]["ledger.csv"],"decoded ledger")
        csvrows=csv.DictReader(io.StringIO(data.decode("ascii"),newline=""))
        require(csvrows.fieldnames==COLUMNS,"original ledger schema")
        n=0
        for meta,rows,_,_ in _sources(label):
            targets=set(meta["targets"])
            calls=[]
            for i in range(1,meta["queries"]+1):
                row=next(csvrows,None)
                require(row is not None,"incomplete ledger")
                calls.append(_call(row,i,meta,targets))
            keys={(x["a"],x["b"])for x in calls}
            require(len(calls)==len(keys) and targets<=keys,"duplicate or absent query")
            n+=len(calls)
            yield meta["panel"],meta["name"],meta["family"],rows,calls
        require(next(csvrows,None)is None and n==header["queries"],"extra requests")
