"""Verify archived ledgers and predeclared arm projections, without running candidates.
Truth and enclosures must still be recomputed by the numerical replay to test the mathematics.
"""
import json,csv,sys,os,lzma,hashlib,io,gzip
from pathlib import Path
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
ROOT=H.parent
sys.path.insert(0,str(H))
from intake import need,sha,dump
from truth import js,pin
E=ROOT/"evidence"
names=("archive","post","fresh","second","third")
arms=['astra','patch','compact','fixed','direct','limbs','no_geo','polar','wide','series']
def recorded(src,name):
    a=E/name
    for f,d in json.loads((a/"ledger.json").read_bytes()).items():
        h=hashlib.sha256()
        length=0
        if "regenerate" in d:
            need((name,f)==('archive','inputs.jsonl'),"regeneration")
            with lzma.open(src/'evidence/inputs.jsonl.xz') as g:
                for line in g:
                    b=js(json.loads(line)[:6])+b"\n"
                    length+=len(b)
                    h.update(b)
        else:
            q=a/(f+".xz")
            need(q.stat().st_size==d["xz"],"packed size")
            with lzma.open(q) as g:
                while b:=g.read(1<<20):
                    h.update(b)
                    length+=len(b)
        need(h.hexdigest()==d["sha256"] and length==d["bytes"],"trace digest "+name+" "+f)
def receipts(name):
    a=E/name
    stages=sorted(a.glob("stage*"))
    meta=json.loads((a/"ledger.json").read_bytes())
    for p in [a/"RAW",a/"truth.sha256"]:
        for line in p.read_text().splitlines():
            digest,f=line.split('  ')
            need(meta[f]['sha256']==digest,"saved raw pin")
    h={p:hashlib.sha256() for p in stages}
    counts={p:defaultdict(Counter) for p in stages}
    m=json.loads((a/"metrics.json").read_bytes())
    need(not m["failures"],"recorded failure")
    kset=set()
    banks=set()
    agg=defaultdict(Counter)
    digest=hashlib.sha256()
    with lzma.open(a/"raw.jsonl.xz") as raw,(a/"results.csv").open() as f,\
      lzma.open(a/"truth.jsonl.xz") as tr,lzma.open(a/"judge.jsonl.xz") as jr:
        for line,(k,raw),(key,o,y),(other,g) in zip(csv.DictReader(f),map(json.loads,raw),map(json.loads,tr),map(json.loads,jr),strict=True):
            need(k==line["key"]==key==other and o==line["oriented"] and k not in kset,"panel identity")
            need(int(line["possible"])==y["feasible"] and int(line["equal"])==y["equality"] and int(line["zero"])==y["zero"]
                 and int(line["ties"])==len(y["proof"]["ties"]),"truth join")
            digest.update(bytes.fromhex(k))
            kset.add(k)
            banks.add(o)
            need(set(g)==set(raw)==set(m['methods']),"method coverage")
            for arm,r in raw.items():
                z,v,s,near,l,u,ph,b,rule,pen=r
                q=g[arm]
                diff=sum(a!=int(z[i*4:i*4+4],16) for i,a in enumerate(y["words"]))
                need(len(z)==256 and len(y["words"])==64 and l<=u and q["contained"] is True,"diagnostics")
                need(line[arm+"_decision"]==q["decision"]==v and int(line[arm+"_guard"])==q["guard"]==near
                     and line[arm+"_rule"]==q["rule"]==rule and line[arm+"_actual_sign"]==q["proposed_sign"]
                     and q["interval"]==s and int(line[arm+"_word_differences"])==q["diff"]==diff,"record join")
                need(v in ("YES","NO","HOLD") and not (near and diff) and
                     (v!="YES" or (y["feasible"] and q["proposed_sign"] in ("POS","ZERO"))) and
                     (v!="NO" or not y["feasible"]),"correct decisions")
                agg[arm][v]+=1
                agg[arm]["different_words"]+=diff
                agg[arm]["equality"]+=int(y["equality"])
                agg[arm]["zero"]+=int(y["zero"])
                agg[arm]["true_tie_words"]+=len(y["proof"]["ties"])
                agg[arm]["claimed_nearest"]+=near
            for p in stages:
                n=(5,7,8,8)[int(p.name[-1])-1]
                h[p].update(js([k,{a:raw[a] for a in arms[:n]}])+b"\n")
                for a in arms[:n]:counts[p][a][raw[a][1]]+=1
    for p in stages:
        want=meta["inputs.jsonl"]["sha256"]+"  inputs.jsonl\n"+h[p].hexdigest()+"  raw.jsonl\n"
        need((p/"RAW").read_text()==want,"projection "+str(p))
        if (p/"metrics.json").exists():
            old=json.loads((p/"metrics.json").read_bytes())
            need(not old["failures"] and all(old["methods"][a][v]==c for a,t in counts[p].items() for v,c in t.items()),"prior results")
    need(len(kset)==m["distinct"]==m["total"] and len(banks)==m["orientations"] and digest.hexdigest()==m["identity_digest"],"panel totals")
    need(all(m["methods"][a][k]==v for a,t in agg.items() for k,v in t.items()),"summary")
    return dict(count=len(kset),oriented=len(banks),stage_projections=len(stages),methods=agg)
def collect(src,include_d):
    keys=set()
    banks=set()
    psets={}
    rec={}
    core=Counter()
    for tag,method in (("legacy","wide"),("legacy-polar","polar")):
        d=E/tag
        a=json.loads((d/"legacy.json").read_bytes())
        b=lzma.decompress((d/"legacy.csv.xz").read_bytes())
        need(sha(b)==a["ledger_sha256"] and not a["errors"],"regression")
        rr={}
        for i,row in enumerate(csv.DictReader(io.StringIO(b.decode()))):
            key=row["key"]
            need(int(row["row"])==i and key not in rr and int(row["different_words"])==0,"legacy identity")
            v=row[method]
            need(v==("YES" if int(row["truth"]) else "NO")==row["v29"],"legacy truth")
            rr[key]=(row["bank"],v,int(row["equal"]))
        need(len(rr)==a["unique"]==a["total"]==10034,"regression size")
        if tag=="legacy":rec=rr
        else:need(rec==rr,"legacy mismatch")
    for tag in names:
        recorded(src,tag)
        psets[tag]=receipts(tag)
        for r in csv.DictReader((E/tag/"results.csv").open()):
            k=r["key"]
            need(k not in rec,"physical overlap in historical study")
            rec[k]=(r['oriented'],r['wide_decision'],int(r['equal']))
    for o,v,eq in rec.values():
        core["requests"]+=1
        core[v]+=1
        core["equalities"]+=eq
        banks.add(o)
    keys=set(rec)
    core["oriented"]=len(banks)
    core["physical"]=len(keys)
    for source,cert in (("requests","certificates"),("pairs","pair_certificates")):
        for c in json.loads((ROOT/("stress/"+cert+".json")).read_bytes()):
            k=c["key"]
            need(k not in rec,"overlap stress")
            rec[k]=(None,c.get("policy",c.get("status")),0)
    series=json.loads((E/"series/series.json").read_bytes())
    data=lzma.decompress((E/"series/series.csv.xz").read_bytes())
    stress=(E/"series/stress.jsonl").read_bytes()
    need(not series["errors"] and sha(data)==series["csv"] and sha(stress)==series["stress"],"signed ledger")
    diag={json.loads(s)[0]:sha(s) for s in stress.splitlines()}
    compared=defaultdict(Counter)
    sset=set()
    sbanks=set()
    for r in csv.DictReader(io.StringIO(data.decode())):
        k=r["key"]
        need(k in rec and k not in sset,"series key")
        o,v,j=rec[k]
        need(v==r["wide"] and j==int(r["equal"]) and (not o or o==r["bank"]),"series baseline")
        if not o:need(diag[k]==r["record_sha256"],"stress proof pairing")
        sset.add(k)
        sbanks.add(r["bank"])
        compared[r["panel"]][v+":"+r["series"]]+=1
    need(sset==set(rec) and len(diag)==20 and series["transitions"]==compared,"series identity")
    overlaps={}
    if include_d:
        recorded(src,"fourth")
        psets["fourth"]=receipts("fourth")
        rr=list(csv.DictReader((E/"fourth/results.csv").open()))
        overlaps=dict(physical=sum(r["key"] in sset for r in rr),oriented=sum(r["oriented"] in sbanks for r in rr))
    return dict(cohorts=psets,primary=core,series=compared,stress=20,D_overlap=overlaps,
        older_with_stress=dict(keys=len(sset),oriented=len(sbanks)))
if __name__=="__main__":
    os.umask(0o077)
    data=collect(Path(sys.argv[1]),"--before-D" not in sys.argv[3:])
    dump(Path(sys.argv[2]),data)
    print(json.dumps(data["primary"],sort_keys=True),data["D_overlap"])
