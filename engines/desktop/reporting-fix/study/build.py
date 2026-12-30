"""Strict single-job CPU build of local reporting code and test drivers only."""
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
from ledger import js,save
from data import check,sha

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"src"
CHECKS=ROOT/"checks"
PY=(sys.executable,"-IBS")
OPTIONS=["-std=c++17","-O2","-fno-fast-math","-ffp-contract=off","-Wall","-Wextra","-Werror","-pedantic"]
LIBS=["-lgmpxx","-lgmp","-lcrypto"]

def run(command,expected=0,data=None,cwd=None):
    r=subprocess.run(command,cwd=cwd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if r.returncode!=expected:
        raise RuntimeError(shlex.join(map(str,command))+" exit "+str(r.returncode)+"\n"+
                           (r.stderr+r.stdout).decode(errors="replace")[-2400:])
    return r.stdout

def compile_host(scratch,debug=False):
    b=scratch/"build"
    b.mkdir(mode=0o700)
    opts=list(OPTIONS)
    if debug: opts[1:2]=["-O0","-D_GLIBCXX_ASSERTIONS"]
    commands=[]
    def gcc(*args):
        cmd=["g++",*opts,"-I",SRC,*args]
        commands.append(shlex.join(map(str,cmd)))
        run(cmd,cwd=b)
    for unit in ("lantern_accuracy","lantern_report"):
        gcc("-c",SRC/(unit+".cpp"),"-o",unit+".o")
    for label,file in (("replay-host",SRC/"replay_host.cpp"),
                       ("adapter_matrix",CHECKS/"host/adapter_matrix.cpp"),
                       ("events",CHECKS/"host/events.cpp")):
        gcc(file,"lantern_accuracy.o","lantern_report.o",*LIBS,"-o",label)
    for test in ("integer_review","many_scores","multiaxis","polynomial","lattice"):
        objects=[] if test in ("integer_review","lattice") else ["lantern_accuracy.o"]
        gcc(CHECKS/"arithmetic"/(test+".cpp"),*objects,*LIBS[:2],"-o",test)
    versions={"python":sys.version.split()[0],"architecture":platform.machine(),
              "compiler":run(["g++","--version"]).decode().splitlines()[0],
              "system":platform.system(),"flags":opts,"libraries":LIBS,
              "driver_sha256":sha((b/"replay-host").read_bytes()),
              "candidate_compilation":False,"gpu_launched":False}
    try:
        versions["library_versions"]=dict(zip(("gmpxx","openssl"),run(["pkg-config","--modversion","gmpxx","openssl"]).decode().splitlines(),strict=True))
    except (FileNotFoundError,RuntimeError,ValueError):
        versions["library_versions"]="unreported"
    save(scratch/"environment.json",js(versions))
    save(scratch/"build-commands.txt",("\n".join(commands)+"\n").encode())
    return b

def arithmetic(b,results):
    out=results/"arithmetic";out.mkdir()
    for test in ("integer_review","many_scores","multiaxis","polynomial","lattice"):
        log=run([b/test])
        save(out/(test+".log"),log)
        check(log==(CHECKS/"arithmetic"/(test+".log")).read_bytes(),"arithmetic mismatch "+test)

def verify_source_patch(source,folder,work):
    # Apply to a disposable copy only. No producer source is ever compiled.
    name=Path("gpu_v72_3/lantern_v72_3_gpu.cu")
    path=work/name
    path.parent.mkdir(mode=0o700,parents=True)
    save(path,source.read_bytes())
    delta=(folder/"v72.3-reporting.patch").read_bytes()
    cmd=["patch","--batch","--fuzz=0","-p1"]
    run(cmd,data=delta,cwd=work)
    check(path.read_bytes()==(folder/name).read_bytes(),"patch forward")
    run(cmd+["-R"],data=delta,cwd=work)
    check(path.read_bytes()==source.read_bytes(),"patch reverse")
    complete=(folder/"v72.3-reporting-with-host.patch").read_bytes()
    run(cmd,data=complete,cwd=work)
    check(path.read_bytes()==(folder/name).read_bytes(),"complete patch main file")
    for new in ("lantern_report.hpp","lantern_v73_host.hpp","lantern_accuracy.cpp","lantern_report.cpp"):
        check((path.parent/new).read_bytes()==(SRC/new).read_bytes(),"host addition "+new)
    check(len(list(path.parent.iterdir()))==5,"unexpected patch output")
