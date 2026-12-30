"""Post-primary repair and separate matched permutation challenge, retaining B's layout and reader."""
from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import regulated,stress,score,draw,json,math,csv,lzma
from pilot import *
from referee import reference
def seal_group(raw,m):
    # A single 257 x 5 scratch accumulator reused per page. Never at query time.
    g=grid(m);lay=plan('B',m);buf=bytearray((2*P-1)*NODE)
    total_keys=0
    def put(j,v):
        buf[(j-1)*NODE:j*NODE]=encode(v,lay)
    for i in range(P):
        block=[None]*257;w=PAGE*ROW.size
        for k,*vs in ROW.iter_unpack(raw[i*w:(i+1)*w]):
            if block[k+128] is None:block[k+128]=[0]*5
            x=block[k+128]
            for j,t in enumerate((1,*vs)):x[j]+=t
        v=[0]*len(lay)
        for off,col in enumerate(block):
            if col is None:continue
            total_keys+=1
            u=1
            for r,h in enumerate(g):
                for j,b in enumerate(col):v[r*5+j]+=b*u
                u*=off-128-h
            for j,b in enumerate(col):
                t=b*u;v[j+5*(m+1+(t<0))]+=abs(t)
        z=i+P;put(z,v)
        while z>1 and z%2:
            left=decode(buf[(z-2)*NODE:(z-1)*NODE],lay)
            v=merge('B',left,v);z//=2;put(z,v)
    return bytes(buf),total_keys
def compare(old,new,m):
    lay=plan('B',m)
    for j in range(2*P-1):
        s=slice(j*NODE,j*NODE+NODE)
        a=decode(old[s],lay);b=decode(new[s],lay)
        need(a[:-10]==b[:-10],'polynomial drift')
        diff=[x-y for x,y in zip(a[-10:],b[-10:])]
        need(diff[:5]==diff[5:] and min(diff)>=0 and diff[0]==0,'charge identity')
def confirm(seed):
    # Independent paired 1,024 first-half terms and their opposite values.
    # Same-page and split-page layouts use identical token multisets.
    for j in range(8):
        for kind in ('zero','signal'):
            rng=draw.Draw(seed,j,'confirm-'+kind)
            left=[];right=[]
            for i in range(1024):
                k=rng.near(128)
                v=[rng.near(120) for _ in range(4)]
                adj=(1+j%5) if kind=='signal' and i==j*37 else 0
                u=[-x for x in v];u[j%4]+=adj
                left.append((k,*v));right.append((k,*u))
            pair=[r for ab in zip(left,right) for r in ab];far=left+right
            need(sorted(pair)==sorted(far),'permutation')
            for style,rows in [('same',pair),('split',far)]:
                fam=kind+'_'+style
                yield (f'{fam}_{j:02}',fam,6+j%2,rows,draw.queries(j))
def runcheck(out):
    lock=json.loads((B/'group_draw.json').read_bytes())
    frozen=B/'group_freeze.json'
    need(lock['freeze']==digest(frozen.read_bytes()),'lock')
    need(all(digest((B/p).read_bytes())==v for p,v in json.loads(frozen.read_bytes()).items()),'source')
    rom=score.table();out.mkdir();records=[];log=[];builds=[]
    for panel,series in [('primary',draw.streams(json.loads((B/'draw.json').read_bytes())['seed'])),
                         ('stress',stress.streams(json.loads((B/'stress_draw.json').read_bytes())['seed'])),
                         ('confirm',confirm(lock['seed']))]:
        for name,fam,m,rows,queries in series:
            raw=wire(rows);rid=digest(raw);multi=digest(wire(sorted(rows)))
            group,n=seal_group(raw,m);old=build(raw,'B',m);compare(old,group,m)
            methods={'G':group}
            if panel=='confirm':methods.update(A=build(raw,'A',m),B=old,C=build(raw,'C',m))
            builds.append(dict(panel=panel,name=name,m=m,raw=rid,multiset=multi,old=digest(old),group=digest(group),key_groups=n))
            for q in queries:
                ref=reference(rows,q)
                if panel=='confirm':need(ref.zero==(fam.startswith('zero_')),'confirmation zero identity')
                for a,buf in methods.items():
                    r=read(rom,raw,q,'B' if a=='G' else a,m,buf)
                    score.valid(r['trace'],ref)
                    last=r['trace'][-1]
                    need((r['status']=='YES')==last['ok'],'end')
                    base=dict(panel=panel,name=name,raw=rid,tree=digest(buf),family=fam,method=a,m=m,q=q)
                    records.append(dict(**base,yes=int(last['ok']),root=int(r['trace'][0]['ok']),nodes=len(r['visits']),pages=len(r['opens']),stop=r['reason'],credits=r['credits'],div=r['units']['FloorDiv'],boxes=len(r['trace']),upper=last['upper'] if last['ok'] else ''))
                    log.append(dict(**base,event=r))
    score.csvsave(out/'queries.csv',records);score.csvsave(out/'builds.csv',builds)
    with lzma.open(out/'events.jsonl.xz','xb',preset=3)as f:
        for x in log:f.write((score.dump(x)+'\n').encode())
    for panel in ('primary','stress','confirm'):
        print(panel,{a:sum(r['yes']for r in records if r['panel']==panel and r['method']==a) for a in (('A','B','C','G') if panel=='confirm' else ('G',))},flush=True)
if __name__=='__main__':runcheck(Path(sys.argv[1]))
