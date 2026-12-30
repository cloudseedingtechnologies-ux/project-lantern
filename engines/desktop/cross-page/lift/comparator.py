"""Separate finite-query comparator. Prepares all 544 entries, audits the addressed records."""
from pathlib import Path
import sys,os,time,lzma,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate as rr
sys.modules['study']=rr.s
from study import *
matrix=rr.matrix
PINS={'bench':'5f39fdbf8c76c09786b094876d085848c2be8e6ea1e01e91dbf57ea69f965353',
      'kernel':'0dff9f821d5d3bd131659d34932e9d8e1a11a472fedd0d18439e555e7c242058'}
def run(which,dst):
    pin_originals()
    locked()
    for n,h in PINS.items():need(digest((ROOT/('atlas/'+n+'.py')).read_bytes())==h,'atlas pin')
    gen,s=matrix(which)
    dst.mkdir()
    atlas=get('atlas/controls.py','verify_atlas')
    b=atlas.B
    buf=b['make']()
    need(digest(buf)=='07d034a8b7a6b1b7bbb782fef56a82261b2417b18b0eb8eeac3b219cb771aebc','table')
    weights=atlas.rom(buf)
    out=[];work=[];builds=[]
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log:
        for ix,(n,fam,rr,qs)in enumerate(gen.generate(s)):
            raw=reader.pack(rr);identity=digest(raw)
            start=time.process_time_ns();wall=clock()
            tree,setup=b['build'](rr,buf)
            work.append(dict(name=n,index=0,elapsed=clock()-wall,cpu=time.process_time_ns()-start))
            h=digest(tree)
            builds.append(dict(name=n,family=fam,raw=identity,tree=h,**{k:v for k,v in setup.items()if k!='units'},units=dump(setup['units'])))
            for j,q in enumerate(qs,1):
                start=time.process_time_ns();wall=clock()
                z=b['read'](tree,buf,q)
                work.append(dict(name=n,index=j,elapsed=clock()-wall,cpu=time.process_time_ns()-start))
                verify,truth=atlas.check_entry(rr,q,weights,tree,buf,True)
                need(z==verify and truth.feasibility in ('POSSIBLE','IMPOSSIBLE'),'atlas')
                rec=case_tag(n,fam,identity,j,q,'All544',h)
                payload=dump(dict(**rec,event=z)).encode()
                w=z['words'];v,upper=truth.check(z['trace'][0]['words'])
                out.append(dict(**rec,verdict=z['outcome'],reason=z['reason'],actual=words(w),proposal=words(z['trace'][0]['words']),
                  feasible=truth.feasibility,nearest=words(truth.closest),accurate_skipped=int(not w and v=='PASS'),
                  upper=upper if w else '',visits=1,rom=1,rom_bytes=z['rom_bytes'],credits=z['credits'],gates=1,
                  mult='',peak='',proof=digest(payload)))
                log.write(payload+b'\n')
            if ix%32==31:print(ix+1,dict(atlas.outcomes),flush=True)
    need(len(out)==544*len(builds) and len(builds)==8 and which=='confirm','support')
    save(dst/'builds.csv',builds);save(dst/'ledger.csv',out);save(dst/'host.csv',work)
    jwrite(dst/'summary.json',dict(panel=which,seed=s.hex(),pins=PINS,outcomes=dict(atlas.outcomes),checks=dict(atlas.checks),
           requests=len(out),entries=544*len(builds),cost=sum(u['credits']for u in out),setup_estimate=sum(r['credits']for r in builds)))
    print(sum(x['credits']for x in out),sum(r['credits']for r in builds))
if __name__=='__main__':run('confirm',Path(sys.argv[1]))
