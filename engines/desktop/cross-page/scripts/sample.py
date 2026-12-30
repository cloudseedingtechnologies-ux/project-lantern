"""Quick deterministic subset. Reads only scratch sources and archived per-call bindings."""
from pathlib import Path
import sys,csv,lzma,subprocess
ROOT=Path(__file__).resolve().parents[1]
def records(name):
    d=Path(sys.argv[2])/name
    p=d/'ledger.csv.xz'
    with (lzma.open(p,'rt') if p.exists()else (d/'ledger.csv').open())as f: yield from csv.DictReader(f)
def scalar():
    sys.path.insert(0,str(ROOT/'study'))
    import sources as a,freeze,device as d
    freeze.check();a.pin_originals()
    M=('HTight','S31','E31','MixU')
    old=a.meter.table();new=d.tables(set(M)-set(a.BASE),old)
    seed=bytes.fromhex(freeze.get('seed.json')['hex'])
    n=0
    for folder,part,names in [('development','dev',{'adj_noncancel_00':[-16]}),('prospective','blind',{'b00_diff_sub':[1],'b00_diff_extreme':[-2,1]})]:
        idx={(r['name'],int(r['q']),r['method']):r for r in records(folder)if r['name']in names}
        for item in a.data(part,seed):
            p,name,fam,m,raw,qs,reuse=item
            if name not in names:continue
            Z=a.inputs_check(item)
            trees,_=a.baseline_seal(raw,m,M)
            more,_=d.seal_many(raw,m,set(M)-set(a.BASE),new)
            trees.update(more)
            for q in names[name]:
                truth=a.truth.reference(raw,q)
                for t in M:
                    tr=trees[t]
                    z=a.run_base(t,old,raw,q,m,tr)if t in a.BASE else d.read(t,new,q,m,tr)
                    r=a.check_event(z,truth)
                    line=dict(**Z,q=q,index=qs.index(q)+1,method=t,tree=a.digest(tr),event=z)
                    ref=idx[name,q,t]
                    a.need(a.digest(a.dump(line).encode())==ref['proof']and ref['result']==r['result']and
                           ref['words']==r['words']and ref['nearest']==a.words(truth.closest),'scalar record')
                    print(folder,name,q,t,r['result'],r['credits'],r['words'])
                    n+=1
    a.need(n==16,'sample count')
def planar():
    sys.path.insert(0,str(ROOT/'quartz'))
    import compare as j
    b,h,s=j.b,j.h,j.s
    qbuf=b.make();table=h.roms('grid')['Twin']
    weights=j.qa['verify_rom'](qbuf)
    h.seed();s.pin_originals()
    n=0
    for tag,want in [('repeat',{'s02_dense':[(5,-2)],'s04_branches':[(5,-2)]}),
                     ('confirm',{'s00_warp':[(-8,8),(-1,0)]})]:
        idx={(r['method'],r['name'],int(r['a']),int(r['b'])):r for k in (['stamprepeat','twinrepeat']if tag=='repeat'else['twinconfirm'])
                                     for r in records(k)if r['name']in want}
        G,key=h.matrix(tag)
        for name,fam,p,qs in G.generate(key):
            if name not in want:continue
            raw=j.reader.pack(p);rid=j.digest(raw)
            for m in ('Stencil','Twin','Quartz'):
                if m=='Quartz':tr,_=b.build(p,qbuf)
                else:tr,_=h.build(raw,table,m)
                for q in want[name]:
                    if m=='Quartz':
                        z=b.read(tr,qbuf,q)
                        j.need(j.qa['verify'](p,q,weights,tr,z),'independent Quartz')
                    else:
                        z=h.read(m,tr,table,q)
                        rec=s.case_tag(name,fam,rid,qs.index(q)+1,q,m,j.digest(tr))
                        row=idx[m,name,*q]
                        j.need(j.digest(s.dump(dict(**rec,event=z)).encode())==row['proof'],'planar replay')
                    truth=s.oracle.reference(p,q)
                    if z['words']:j.need(truth.check(z['words'])[0]=='PASS','wrong result')
                    if z['outcome']=='IMPOSSIBLE':j.need(truth.feasibility=='IMPOSSIBLE','wrong exclusion')
                    print(tag,name,q,m,z['outcome'],z['credits'],s.words(z['words']))
                    n+=1
    j.need(n==12,'sample count')
if __name__=='__main__':
    if len(sys.argv)==2:
        for sub in ('scalar','planar'):
            subprocess.run([sys.executable,'-IBS',str(Path(__file__).resolve()),sub,sys.argv[1]],check=True)
    elif sys.argv[1]=='scalar':scalar()
    else:planar()
