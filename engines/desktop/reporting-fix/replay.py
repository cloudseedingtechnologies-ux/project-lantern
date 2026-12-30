#!/usr/bin/env python3
"""Offline replay of Lantern V72.3 Reporting Fix.1. Use an absent output directory."""
import argparse
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"study"))
from build import run,compile_host,arithmetic,verify_source_patch,CHECKS,PY
from data import (sha,pin,check,member,sources,historical,proposals,controls,pack,
                  MODES,OUTER,V73,CUDA,RAW,CONTROLS)
from ledger import save,parse,js,lines,inspect,history,extras
import integrate,negative,routing

TOP=ROOT/"pinned/Lantern-Desktop-Exact-Referee.1.zip"
PRODUCER=ROOT/"pinned/Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28.zip"
SOURCE=ROOT/"pinned/lantern_v72_3_gpu.cu"

def inventory(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in sorted(root.rglob("*")) if p.is_file()}

def manifest(path):
    m={}
    for s in path.read_text("ascii").splitlines():
        k=s[66:]
        check(len(s)>=67 and s[64:66]=="  " and k not in m and not k.startswith("/") and
              ".." not in Path(k).parts,"manifest syntax")
        m[k]=s[:64]
        pin((ROOT/k).read_bytes(),s[:64])
    return m

def phase(message):
    print(message,flush=True)

def main(output,debug):
    os.umask(0o077)
    for x in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        os.environ[x]="1"
    os.environ.update(CUDA_VISIBLE_DEVICES="-1",LC_ALL="C",TZ="UTC")
    check(sys.byteorder=="little" and sys.platform.startswith("linux"),"little-endian Linux required")
    sealed=(ROOT/"SHA256SUMS").is_file()
    if sealed:
        check(not output.is_relative_to(ROOT),"choose a new private output outside the release")
        refs=manifest(ROOT/"SHA256SUMS")
        check(set(inventory(ROOT))==set(refs)|{"SHA256SUMS"},"release inventory")
        check((ROOT/"expected/summary.json").is_file(),"expected report missing")
    source_hashes=manifest(ROOT/"receipts/HOST05.sha256")
    manifest(ROOT/"receipts/SOURCE.sha256")
    output.mkdir(mode=0o700)
    scratch=output/"scratch";scratch.mkdir()
    os.environ["TMPDIR"]=str(scratch)
    out=output/"results";out.mkdir()
    phase("1/6 Verifying pinned input bytes and regenerating the source-only patch")
    top,e,*raw=sources(TOP)
    v73=member(top,"inputs/"+PRODUCER.name,V73)
    check(v73==PRODUCER.read_bytes() and member(v73,integrate.NAME,CUDA)==SOURCE.read_bytes(),"source chain")
    patch=integrate.generate(SOURCE,output/"integration")
    verify_source_patch(SOURCE,output/"integration",scratch/"apply")
    if sealed:
        check(inventory(ROOT/"integration")==inventory(output/"integration"),"integration changed")
    frames=list(historical(*raw))
    del raw
    alternate=list(proposals(e,frames))
    run([*PY,CHECKS/"release/controls.py",scratch/"synthetic"])
    labels=scratch/"synthetic/controls.jsonl"
    tests=list(controls(labels))
    phase("2/6 Building only the host reporter and independent CPU tests")
    b=compile_host(scratch,debug)
    host=b/"replay-host"
    phase("3/6 Scoring final words without grades, then closing and hashing each report")
    reports={};scored={}
    for name,grid,expected_exit in (("history",frames,1),("controls",tests,2),("witness",alternate,3)):
        binary=pack(grid)
        input_file=scratch/(name+".lrh")
        report=out/(name+".json")
        save(input_file,binary)
        stdout=run([host,input_file,report],expected_exit)
        blob=report.read_bytes()
        obj=inspect(blob)
        check(parse(stdout)==obj["summary"] and obj["summary"]["exit"]==expected_exit,"status accounting")
        reports[name]=obj
        scored[name]={"input_sha256":sha(binary),"report_sha256":sha(blob),"rows_sha256":obj["rows_sha256"],
                      "host_exit":expected_exit,"rows":len(obj["rows"])}
    (out/"matrix").mkdir();(out/"events").mkdir()
    run([b/"adapter_matrix",scratch/"history.lrh",out/"matrix"])
    log=run([b/"events",out/"events"])
    save(out/"events/summary.log",log)
    save(out/"sealed-scores.json",js(scored))
    phase("4/6 Recomputing the independent oracle and joining all original identities")
    run([*PY,ROOT/"independent/oracle.py",TOP,scratch/"oracle"])
    check(inventory(scratch/"oracle")==inventory(ROOT/"independent/expected"),"independent result changed")
    oracle=lines((scratch/"oracle/oracle.jsonl").read_bytes())
    historical_results=history(top,frames,reports["history"],oracle,out)
    check(sha(labels.read_bytes())==CONTROLS,"synthetic input changed")
    run([*PY,CHECKS/"audit2.py",labels])
    other=extras(top,alternate,tests,reports["witness"],reports["controls"],lines(labels.read_bytes()),out)
    phase("5/6 Checking seven adapter routes, adverse controls, arithmetic and fallback histories")
    adapters=routing.matrix(frames,oracle,out/"matrix",out)
    events=routing.events(out/"events",out)
    unresolved=routing.unresolved(v73,out)
    negatives=negative.tests(host,frames,out/"history.json",out/"negative")
    arithmetic(b,out)
    phase("6/6 Checking the separate 180-setting addendum and verifying release results")
    run([*PY,CHECKS/"addendum/check180.py",TOP,host,out/"addendum"])
    addendum=parse((out/"addendum/summary.json").read_bytes())
    for name in ("build1","lantern45","feature_e"):
        inspect((out/"addendum"/(name+".json")).read_bytes())
    check(addendum["votes_sha256"]=="24ab30063179c4dd425b627002f5e4b1c41395d49c63967354d11b9051464325",
          "addendum identities")
    manifest(ROOT/"receipts/HOST05.sha256");manifest(ROOT/"receipts/SOURCE.sha256")
    summary=dict(release="Lantern-V72.3-Reporting-Fix.1",scope="CPU replay of archived rc1 responses",
        status="PASS",real_V72="HOLD",native_executions=0,CUDA_compiled=False,
        sources=source_hashes,prior_zip_sha256=OUTER,producer_zip_sha256=V73,
        original_cuda_sha256=CUDA,patched_source_sha256=patch["patched_sha256"],
        patch_sha256=patch["patch_sha256"],forward_and_reverse_patch="PASS",raw_sha256=RAW,
        historical=historical_results,synthetic_route_probes=adapters,synthetic_fallback_cases=events,
        unresolved_native=unresolved,controls=other,additional_integrity_controls=len(negatives),
        addendum=addendum,primary_report_sha256=scored["history"]["report_sha256"],
        oracle_sha256=sha((scratch/"oracle/oracle.jsonl").read_bytes()))
    save(out/"summary.json",js(summary))
    items=inventory(out)
    save(out/"RESULTS.sha256","".join(d+"  "+k+"\n" for k,d in items.items()).encode())
    if sealed:
        actual=inventory(out);wanted=inventory(ROOT/"expected")
        check(actual==wanted,"release mismatch "+str(sorted(k for k in set(actual)|set(wanted)
                                                         if actual.get(k)!=wanted.get(k))))
        manifest(ROOT/"SHA256SUMS")
    x=historical_results
    receipt=dict(result="PASS",primary_report_sha256=summary["primary_report_sha256"],
                 independent_oracle_sha256=summary["oracle_sha256"],manifest_sha256=sha((out/"RESULTS.sha256").read_bytes()),
                 recovered=x["missed_recovered"],retained=x["accurate_retained"],lost=x["accurate_lost"],
                 refused=x["summary"]["refused"],real_V72="HOLD",matches_release=sealed,compared_files=len(items)+1)
    save(output/"receipt.json",js(receipt))
    print(js(receipt).decode(),end="")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--debug",action="store_true",help="Rebuild with -O0 and libstdc++ assertions")
    opts=parser.parse_args()
    main(opts.output.resolve(),opts.debug)
