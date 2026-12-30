"""Adverse controls using synthetic edits to disposable copies only."""
from pathlib import Path
from subprocess import run,PIPE
from struct import pack as bpack
from data import sha,check,pack
from ledger import inspect,identities,save,js,require_fields

def rejected(code,fn):
    try: fn()
    except (ValueError,KeyError,IndexError): return code
    raise ValueError("negative control was accepted "+code)

def tests(host,frames,main,root):
    root.mkdir(mode=0o700)
    result=[]
    def probe(tag,blob,rc):
        file=root/(tag+".json")
        r=run([str(host),"/dev/stdin",str(file)],input=blob,stdout=PIPE,stderr=PIPE)
        check(r.returncode==rc,tag+" unexpected host exit "+str(r.returncode))
        if rc==64:
            check(not file.exists(),"partial output survived "+tag)
        else:
            return inspect(file.read_bytes())
    a=frames[0];c=a.calls[0]
    single=a._replace(calls=[c])
    clean=pack([single])
    baseline=probe("clean",clean,0)
    identities([single],baseline["rows"])
    require_fields(baseline["rows"][0],status="PASS")
    result.append("clean positive accepted and bound to original words")
    for name,mod in (("truncated",clean[:-1]),("trailing",clean+b"\0"),
                     ("bad-magic",b"FAIL"+clean[4:]),("wrong-frame-ordinal",clean[:8]+bpack("<I",1)+clean[12:]),
                     ("duplicate",pack([single._replace(calls=[c,c])])),("empty-scope",b"LRH1"+bytes(4)),
                     ("delivery-without-final-words",clean[:-512])):
        probe(name,mod,64)
        result.append(name+" refused before report")
    for name,sub,rc,state in (("coordinate-63",bpack("<d",1.),1,"FAIL"),
                              ("negative-zero",bpack("<d",-0.),0,"PASS")):
        check(c.z[-8:]==bytes(8),"fixture changed")
        modified=single._replace(calls=[c._replace(z=c.z[:-8]+sub)])
        test=probe(name,pack([modified]),rc)
        require_fields(test["rows"][0],status=state)
        result.append(rejected(name+" changed word rejected by identity join",
                               lambda:identities([single],test["rows"])))
    # Choose the unchanged numerical grade with an intentionally unpaired request.
    pair=single._replace(calls=[c._replace(raw=a.calls[1].raw)])
    test=probe("swapped-raw",pack([pair]),0)
    result.append(rejected("incorrect raw association",lambda:identities([single],test["rows"])))
    path=root/"clean.json"
    before=path.read_bytes()
    r=run([str(host),"/dev/stdin",str(path)],input=clean,stdout=PIPE,stderr=PIPE)
    check(r.returncode==64 and before==path.read_bytes(),"output overwrite")
    result.append("existing evidence preserved")
    data=main.read_bytes()
    result.append(rejected("truncated JSON",lambda:inspect(data[:-7])))
    result.append(rejected("wrong summary",lambda:inspect(data.replace(b'"accurate":1584',b'"accurate":1583',1))))
    result.append(rejected("changed numerical vote",lambda:inspect(data.replace(b'"status":"PASS"',b'"status":"FAIL"',1))))
    result.append(rejected("duplicate JSON field",lambda:inspect(data.replace(b'"scale":1',b'"scale":1,"scale":1',1))))
    rows=inspect(data)["rows"]
    for name,bad in (("missing call",rows[:-1]),("extra call",rows+[rows[-1]]),
                     ("duplicate row",[rows[0]]+rows[:-1]),("permuted calls",[rows[1],rows[0]]+rows[2:])):
        result.append(rejected(name,lambda:identities(frames,bad)))
    save(root/"tests.json",js(result))
    return result
