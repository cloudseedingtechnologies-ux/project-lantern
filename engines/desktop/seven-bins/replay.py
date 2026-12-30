"""Portable verification for Lantern Desktop / Seven Bins. Python 3.12/3.13, standard library.
Run with -IBS in the extracted package. All emitted data goes into a new sibling directory.
"""
from pathlib import Path
import os,sys,hashlib,subprocess,json,platform,lzma,concurrent.futures,argparse
from threading import Lock
os.umask(0o077)
ROOT=Path(__file__).resolve().parent
E=ROOT/"evidence"
PIN="3bafa5d6e4c130f0e8fb4f5c4ee072b726af4a9b46f459ec02caa8439d0368e9"
PANELS=("archive","post","fresh","second","third","fourth","fifth")
CH=("fresh","second","third","fourth")
def need(x,m):
    if not x:raise ValueError(m)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p):
    return json.loads(p.read_bytes())
def inventory():
    lines=(ROOT/"SHA256SUMS").read_text().splitlines()
    allfiles={p.relative_to(ROOT).as_posix():p for p in ROOT.rglob('*') if p.is_file() and p!=ROOT/"SHA256SUMS"}
    need(all(not p.is_symlink() for p in ROOT.rglob("*")),"symlink in the evidence directory")
    records={s[66:]:s[:64] for s in lines if s[64:66]=="  "}
    need(len(records)==len(lines) and set(records)==set(allfiles),"package inventory")
    for key,p in allfiles.items():
        need(digest(p)==records[key],"package digest "+key)
    return dict(entries=len(records),manifest_sha256=digest(ROOT/"SHA256SUMS"))
def check_data(p,x):
    need(p.read_bytes()==x,"mismatch "+str(p))
def check_guess(a,b):
    need(digest(a)==digest(b),"different bytes "+str(a))
def xz_match(a,b):
    h=hashlib.sha256()
    with lzma.open(b) as f:
        while data:=f.read(1<<20):h.update(data)
    need(digest(a)==h.hexdigest(),"uncompressed data "+str(a))
def stable(x):
    if isinstance(x,dict):x.pop("python",None)
    return x

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("destination",type=Path,help="unused path outside the package with an existing parent")
    mode=args.add_mutually_exclusive_group()
    mode.add_argument("--quick",action="store_true",help="default. Check identity, ledgers, stress, controls and proof constants")
    mode.add_argument("--panel",choices=PANELS,help="also replay and grade a panel")
    mode.add_argument("--full",action="store_true",help="all seven panels, regressions, stress, supplemental CPU and original v2.9")
    args.add_argument("--jobs",type=int,default=1,choices=(1,2),help="parallel independent full-replay jobs, default 1")
    a=args.parse_args()
    dest=a.destination.resolve()
    need(not dest.is_relative_to(ROOT) and not dest.exists() and dest.parent.is_dir(),"supply a new sibling path")
    package=inventory()
    sys.path.insert(0,str(ROOT/"scripts"))
    from intake import dump,save,verify,extract
    from truth import pin
    for rel in ("LOCK","DRAW","LOCK2","DRAW2","LOCK3","DRAW3","POLICY4","LOCK4","DRAW4",
                "independent/SHA256SUMS","theory/SHA256SUMS","stress/SHA256SUMS",
                "challenge/SHA256SUMS","challenge2/SHA256SUMS","challenge3/SHA256SUMS","challenge4/SHA256SUMS",
                "review/centered/SHA256SUMS","review/short_proof/SHA256SUMS","review/truncated/SHA256SUMS",
                "POLICY5","LOCK5","DRAW5","challenge5/SHA256SUMS","review/quick/SHA256SUMS","review/lazy/SHA256SUMS","continuation/SHA256SUMS"):
        pin(ROOT/rel)
    dest.mkdir(mode=0o700)
    source=ROOT/"input/archives/Lantern_v2_9_Portable.zip"
    check_data(source.with_suffix(".zip.sha256"),(PIN+"  "+source.name+"\n").encode())
    v29=dest/"v29"
    files,inner=verify(source,PIN,179)
    extract(files,v29)
    for name,data in files.items():check_data(v29/name,data)
    del files
    print("PASS outer and nested pins",package["entries"],inner["manifest_hashes"],flush=True)
    logs=dest/"logs"
    logs.mkdir()
    mutex=Lock()
    runs=[]
    # Limit processor affinity for the historical two-child fork where supported.
    if hasattr(os,"sched_setaffinity"):
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:a.jobs])
    env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1",CUDA_VISIBLE_DEVICES="-1")
    def run(label,file,*args,match=None):
        cmd=[sys.executable,"-IBS",str(ROOT/file),*map(str,args)]
        p=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        save(logs/(label+".log"),p.stdout)
        if p.stderr:save(logs/(label+".err"),p.stderr)
        need(p.returncode==0,"see "+str(logs/label)+" logs")
        if match is not None:check_data(ROOT/match,p.stdout)
        with mutex:runs.append(label)
        return p.stdout
    def focused():
        for directory in ("ceiling","codec","limbs","polar","proof","series","state","state_audit","wide","short_proof","centered","quick","lazy"):
            file=Path("review")/directory
            x=json.loads(run("check-"+directory,file/("checks.py" if directory=="state_audit" else "check.py")))
            need(stable(x)==stable(read(ROOT/file/"receipt.json")),directory+" receipt")
        run("selfcheck","independent/selfcheck.py",match="independent/test01.txt")
        run("reconcile","engineering/reconcile.py",match="engineering/comparison.json")
        run("states","theory/state_test.py","--emit",dest/"contacts.jsonl",match="theory/state_results.json")
        run("small-streams","theory/small_streams.py",match="theory/small_results.json")
        run("cube","theory/contact_cube.py",match="theory/contact_results.json")
        run("stress-proof","stress/verify.py")
        run("pair-proof","stress/pairs.py","--verify")
        run("stress-wide","stress/replay.py")
        run("pair-wide","stress/pairs.py")
        run("stress-series","scripts/stress_series.py",match="evidence/series/smoke.json")
        run("record-audit","scripts/records.py",v29,dest/"ledger.json")
        check_guess(dest/"ledger.json",E/"summary.json")
        run("claim-fields","scripts/check_claim.py",match="evidence/claim_check.json")
        run("disjointness","scripts/variety.py",match="evidence/variety.json")
        run("cutoff","post/followup.py",match="post/controls.json")
        run("proof-inequalities","post/region_check.py",match="post/independent_bounds.json")
        run("all-lanes","branch/max_verified.py",match="branch/max_verified.json")
        run("spotlight","scripts/spotlight.py",match="evidence/spotlight.json")
        run("witness","example/verify.py",match="example/receipt.json")
        print("PASS recorded identities, arm projections, arithmetic checks and stress cases",flush=True)
    def panel(name):
        p=dest/name
        g=dest/(name+"-grade")
        b=E/name
        if name in ("fourth","fifth"):run("predict-"+name,"scripts/"+name+".py",v29,p)
        else:run("predict-"+name,"scripts/final_trial.py",v29,name,p)
        check_guess(b/"RAW",p/"RAW")
        run("truth-"+name,"scripts/truth.py",p,p/"truth.jsonl")
        check_guess(b/"truth.sha256",p/"truth.sha256")
        run("judge-"+name,"scripts/judge_"+(name if name in ("fourth","fifth") else "final")+".py",p,g)
        for f,record in read(b/"ledger.json").items():
            loc=(g if f=="judge.jsonl" else p)/f
            need(digest(loc)==record["sha256"] and loc.stat().st_size==record["bytes"],"panel "+name+" "+f)
        for f in ["results.csv","metrics.json"]+(["certificates.json"] if name in ("fourth","fifth") else []):
            check_guess(b/f,g/f)
        if name in CH:
            run("draw-"+name,"scripts/validate_draw.py",CH.index(name)+1,g/"metrics.json",g/"validation.json")
            check_guess(g/"validation.json",b/"validation.json")
        if name=="fifth":
            check_guess(g/"validation.json",b/"validation.json")
            t,v=read(g/"metrics.json"),read(g/"validation.json")
            need(v["count"]==t["total"]==t["distinct"]==t["orientations"]==v["distinct_normalized_banks"]
                and t["identity_digest"]==v["ordered_keys_sha256"] and not t["failures"],"E draw")
            need(v["families"]=={k:sum(r["centered"].values()) for k,r in t["by_family"].items()},"E families")
            hashes=read(b/"runtimes.json")["files"]
            actual={x.name:digest(x) for f in (p,g) for x in f.iterdir() if x.is_file()}
            need(hashes==actual,"E two-version comparison")
        print("PASS",name,read(g/"metrics.json")["total"],flush=True)
    def regress():
        for name,script in [("legacy","regression.py"),("legacy-polar","legacy.py")]:
            p=dest/name
            run(name,"scripts/"+script,v29,p)
            check_guess(p/"legacy.json",E/name/"legacy.json")
            xz_match(p/"legacy.csv",E/name/"legacy.csv.xz")
            print("PASS",name,10034,flush=True)
    def audit():
        temp=dest/"independent.jsonl.xz"
        run("referee","independent/grade.py",v29,temp)
        run("archive-join","independent/audit.py",v29,temp,match="independent/checks.json")
        run("frames","engineering/frame_test.py",match="evidence/recorded/frame1.json")
        x=json.loads(run("check-truncated","review/truncated/check.py"))
        need(stable(x)==stable(read(ROOT/"review/truncated/receipt.json")),"truncated receipt")
        print("PASS independent 2400-request audit and dense codec",flush=True)
    def extra():
        run("controls","scripts/controls.py",dest/"contacts.jsonl",dest,match="evidence/recorded/controls1.json")
        run("signed-regression","scripts/series_test.py",v29,dest,dest/"legacy",dest/"series")
        for f in ("series.json","stress.jsonl"):check_guess(dest/"series"/f,E/"series"/f)
        xz_match(dest/"series/series.csv",E/"series/series.csv.xz")
        run("expanded","post/followup.py",v29,dest,dest/"expanded.json")
        check_guess(dest/"expanded.json",ROOT/"post/retrospective.json")
        run("rebuild-table","post/region.py",match="post/region.json")
        run("tick-checks","post/all_ticks.py",match="post/ticks.json")
        print("PASS controls and retrospective signed Taylor checks",flush=True)
        run("quick-branch","branch/check.py",v29,dest,dest/"legacy",dest/"branch")
        check_guess(dest/"branch/report.json",ROOT/"branch/report.json")
        print("PASS optional accuracy-only branch and counterexamples",flush=True)
    def accelerated():
        run("cpu-equivalence","engineering/validate_cpu.py",v29,dest,dest/"legacy",dest/"cpu.json")
        check_guess(dest/"cpu.json",E/"cpu.json")
        print("PASS optimized CPU implementation agreement",flush=True)
        run("centered-agreement","post/check_center.py",v29,dest,dest/"legacy",dest/"centered.json")
        check_guess(dest/"centered.json",ROOT/"post/comparison.json")
        print("PASS retrospective centered prototype",flush=True)
        run("fast-agreement","engineering/verify_fast.py",v29,dest,dest/"legacy",dest/"fast.json")
        check_guess(dest/"fast.json",E/"fast.json")
        print("PASS faster centered reader",flush=True)
        run("filtered-agreement","branch/lazy_check.py",v29,dest,dest/"legacy",dest/"filtered.json")
        check_guess(dest/"filtered.json",ROOT/"branch/filtered.json")
        print("PASS filtered and eager midpoint checks",flush=True)
    def together(*funcs):
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
            jobs=[pool.submit(f) for f in funcs]
            for j in jobs:j.result()
    def v29_replay():
        x=json.loads(run("astra-29",v29/"verify.py",dest/"original"))
        need(stable(x)==stable(read(E/"history/astra29.log")),"v2.9 byte check")
        run("astra-29-post",v29/"post/check.py",match="evidence/history/astra29post.log")
        print("PASS original v2.9 replays",flush=True)
    focused()
    if a.full:
        together(lambda:[panel(p) for p in reversed(PANELS)],regress,audit)
        together(extra,accelerated)
        v29_replay()
    elif a.panel:panel(a.panel)
    pin(v29/"SHA256SUMS")
    need(package==inventory(),"preserve original")
    receipt=dict(status="PASS",environment=dict(python=platform.python_version(),platform=platform.system(),machine=platform.machine()),
                 mode="full" if a.full else a.panel or "quick",package=package,source=inner,tests=sorted(runs),
                 scope="private synthetic seven-bin verifier, inclusive 1/10, HOLD is not a delivery")
    dump(dest/"RECEIPT.json",receipt)
    print("PASS",receipt["mode"],len(runs),"processes",dest/"RECEIPT.json")
if __name__=="__main__":
    main()
