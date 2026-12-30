"""Numerical replay from two pinned ZIP inputs. Reads data. Does not execute submitted code."""
from pathlib import Path
import hashlib,struct,sys,io,zipfile,os,json,csv
from collections import Counter
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import need,sha,store,SCORE,FORMATS,group,canonical,decode,decision
from synthetic import one,jsonbytes

MAIN='53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917'
V73='66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90'
PARENT='1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616'
C5='8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
L45='799115f43d01e6288ac5fd783652150d9cfd91b829e1c7adaf9dffdf8b275968'
SAVED='Lantern-Desktop-rc2-Evidence.1/'
OLD='Lantern-rc2-resume.1/'
HIST='Lantern-Evidence-Auditor-v1.3.0-rc1/'
CLOS='.astralis/lantern-v72-closure/'
def pin(b,h):
    need(sha(b)==h,'input pin '+h)
    return b
def archive(b,h):
    return zipfile.ZipFile(io.BytesIO(pin(b,h)))
def output(p,x):
    store(p,b''.join((json.dumps(t,sort_keys=True,separators=(',',':'))+'\n').encode() for t in x))
def scope(g):
    hi=g[0][0]
    gaps=[(hi-s,n) for s,n,_ in g]
    nonmax=[a for a,n in gaps if a]
    return dict(num_winners=g[0][1],ordered_gaps=[[str(F(a,SCORE)),n] for a,n in gaps],
                smallest_positive_gap=str(F(min(nonmax),SCORE)) if nonmax else None,
                any_negative_sum=any(y<0 for s,n,v in g for y in v))
def priority(grid,new):
    src=pin(new.read('gpu_v72_3/lantern_v72_3_gpu.cu'),'d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7')
    lines=src.decode().splitlines()[1912:1916]
    need('fixture28_u128_edge' in lines[-1],'fixture source')
    # All values in this FP64 source construction happen to be represented exactly as BF16.
    cand=one({0:256,1:-2**-56},{0:256,1:2**-57},{64*i:(1 if i==0 else -1) for i in range(132)})
    cs=scope(group(cand))
    need(cs['num_winners']==1 and cs['any_negative_sum'],'claim geometry')
    out={}
    for i in (28,29,30,31):
        x=grid[i];s=scope(group(x));gap=F(s['smallest_positive_gap'])
        need(gap==65536-F(1,1<<(113 if i<30 else 120)),'gap')
        need(s['num_winners']==2 and s['any_negative_sum']==bool(i&1),'frame identity')
        need(x!=cand and sha(x)!=sha(cand),'expected distinct')
        out[str(i)]=dict(**s,stored_sha256=sha(x),same_input=False,same_minimum_gap=cs['smallest_positive_gap']==s['smallest_positive_gap'])
    return dict(source_lines=lines,projected_to_bf16_sha256=sha(cand),regression=cs,original=out,
                match_any_grid_frame=any(x==cand for x in grid),proof_applicability='none established')
def small(g):
    # Every exact target coordinate is below 2^-540. A sufficient bound only.
    peak,n,top=g[0]
    if any(top) or len(g)<2:return False
    gap=(peak-g[1][0])//SCORE
    if gap<540:return False
    upper=sum(sum(abs(t) for t in v) for _,_,v in g[1:])
    # exp(-gap) < 2^-gap, D >= n, V in units of 2^-133.
    return 0<upper<(n<<min(1024,133+gap-540))
def assess(g,z,mode):
    w=decision(g,z,mode);s=w['status']
    need(s not in ('HOLD',),'numerical hold')
    tiny=(z is not None and small(g) and max(map(abs,decode(z,mode)))<=1<<(1074-540))
    return dict(**w,widened_sha256=sha(z) if z is not None else None,reporting_squares_collapse=tiny)
def stats(rows):
    return dict(count=len(rows),verdict=dict(Counter(x['status'] for x in rows)),
               via=dict(Counter(x.get('via','no delivery') for x in rows)),
               precision=dict(Counter(str(x.get('bits','-')) for x in rows)),
               collapsed=dict(Counter(x['status'] for x in rows if x['reporting_squares_collapse'])),
               collapsed_wrong_by_format=dict(Counter(x['format'] for x in rows if x['reporting_squares_collapse'] and x['status']=='FAIL')))
def historical(grid,m,p,out):
    rc=archive(p.read(OLD+'inputs/'+HIST[:-1]+'.zip'),RC1)
    raw=pin(rc.read(HIST+'evidence/raw.txt'),'8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66')
    data=raw.splitlines(keepends=True)
    require=pin(p.read(OLD+'reconciled/all-requests.csv'),'5c61394c845888a3bb2164b5f63e484ece482cb22fa054159db9aa395a2ee9a0')
    expected=list(csv.DictReader(io.StringIO(require.decode())))
    plan=pin(m.read(SAVED+'recheck/regenerated/proposal-1093.jsonl'),'86e40169a7fa154b7abc02d67b0ec88396279048282ca3a73e91874999e31a03')
    plans=list(map(json.loads,plan.splitlines()))
    need(len(data)==618*19 and len(grid)==len(plans)==618 and len(expected)==3708,'input populations')
    r=[];n=[]
    for i,b in enumerate(grid):
        lines=data[19*i:19*i+19]
        tag,idx,q,stored=lines[0].split()
        need((tag,int(idx))==(b'I',i) and bytes.fromhex(stored.decode())==b,'stored words')
        need(q.decode()==''.join('0000'+b[j:j+2].hex() for j in range(0,128,2)),'query')
        x=group(b);new=plans[i]
        need(new['index']==i and new['stored']==sha(b) and 0<=new['axis']<64,'plan')
        for j,line in enumerate(lines[9:15]):
            fields=line.split();mode=FORMATS[j//2];sw=1-j%2;row=expected[len(r)]
            need(fields[:4]==[b'R',str(i).encode(),str(j//2).encode(),str(sw).encode()],'physical call')
            need((i,sha(b),mode,sw,sha(line))==(int(row['index']),row['stored_sha256'],row['format'],int(row['fallback']),row['rc1_raw']),'history key')
            z=None if fields[4]==b'0' else bytes.fromhex(fields[-1].decode())
            need((z is None)==(fields[-2:]==[b'-',b'-']),'refusal')
            result=assess(x,z,mode)
            key=dict(index=i,stored_sha256=sha(b),format=mode,fallback=sw)
            need(result['status']==dict(A='PASS',W='FAIL',R='REFUSAL')[row['outcome']],'historical disagreement '+str(key))
            r.append(dict(**key,**result,raw_sha256=sha(line)))
            t=new['modes'][mode];a=new['axis']
            v=bytes(a*8)+bytes.fromhex(t['z'])+bytes(8*(63-a)) if t['deliver'] else None
            result=assess(x,v,mode)
            need(result['status']==('PASS' if row['feasible']=='PASS' else 'REFUSAL'),'proposal status')
            if v is None:result['status']='WITHHELD'
            n.append(dict(**key,**result))
    output(out/'history.jsonl',r);output(out/'proposals.jsonl',n)
    return {'archived_rc1':stats(r),'mathematical_witnesses':stats(n)}
def legacy(m,p,c5,out):
    code=pin((Path(__file__).resolve().parent/'packets.py').read_bytes(),'dfeef359a30230fd3a7a84815b7e654c4beaa7d2efb9b2c70223a1a360cc131b')
    need(code==m.read(SAVED+'addendum/packets.py'),'physical decoder')
    import packets
    l=archive(p.read(OLD+'inputs/Lantern45-20261227T184944Z-b1110bd7db404b17.zip'),L45)
    val=pin(c5.read(CLOS+'000008/artifacts/comparison_180_build1_vs_feature_e.jsonl'),'925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478')
    expected=pin(m.read(SAVED+'addendum/expected/transitions.jsonl'),'49409ba473bbe931ef902533a628df88ce22f3f1bb92ef011167b407a4f3bf46')
    def key(x):return x['suite'],x['case'],x['mode'],x['fallback']
    ledger={key(x):x for x in map(json.loads,expected.splitlines())};seen=set()
    g={}
    for suite in ('router','defaults'):
        for name,item in packets.inputs(l.read('payload/results/O3/'+suite+'.txt')).items():
            facts,groups=packets.physical(item)
            g[suite,name]=(facts,canonical(groups),item['r'])
    outrows=[]
    for raw in val.splitlines(keepends=True):
        t=json.loads(raw);k=key(t);row=ledger[k]
        need(k not in seen and row['cobalt_line_sha256']==sha(raw),'addendum key');seen.add(k)
        suite,name,mode,fb=k
        f,groups,record=g[suite,name]
        need(t['input_wire_sha256']==f['expanded_wire_with_query_sha256']==row['expanded_query_wire_sha256'],'physical transcript')
        for tag,x in [('build1',t.get('build1_407_delivered_vec64_hex')),('lantern45',record[mode,fb]['final']),('feature_e',t.get('feature_e_delivered_vec64_hex'))]:
            z=bytes.fromhex(x) if isinstance(x,str) else x
            result=assess(groups,z,mode)
            need(result['status']==dict(A='PASS',W='FAIL',R='REFUSAL')[row[tag]['state']] and
                 result['widened_sha256']==row[tag].get('widened_sha256'),'legacy disagreement')
            outrows.append(dict(source=tag,suite=suite,case=name,format=mode,fallback=int(fb),
                expanded_wire_sha256=t['input_wire_sha256'],**result))
    need(len(seen)==len(ledger)==180 and len(outrows)==540,'addendum length')
    output(out/'separate180.jsonl',outrows)
    return {tag:stats([q for q in outrows if q['source']==tag]) for tag in ['build1','lantern45','feature_e']}
def main(mainfile,scopefile,out):
    m=archive(mainfile.read_bytes(),MAIN);v=archive(scopefile.read_bytes(),V73)
    p=archive(m.read(SAVED+'inputs/Lantern-rc2-resume.1.zip'),PARENT)
    a=archive(p.read(OLD+'inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip'),'1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a')
    b=pin(a.read('payload/inputs.dat'),'28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167')
    need(len(b)==20962564 and int.from_bytes(b[:4],'little')==618,'grid dimensions')
    grid=[b[4+i*33920:4+(i+1)*33920] for i in range(618)]
    out.mkdir(mode=0o700)
    store(out/'priority.json',jsonbytes(priority(grid,v)))
    c5=archive(m.read(SAVED+'inputs/Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip'),C5)
    history=historical(grid,m,p,out);extra=legacy(m,p,c5,out)
    counts=dict(archive=MAIN,observed_v73=V73,grid=history,separate180=extra,native_executions=0,
         interpretation='conditional diagnostic for a correctly rounded target handed to serial binary64 square sums')
    store(out/'summary.json',jsonbytes(counts))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: cross.py COMBINED_ZIP V73_ZIP NEW')
    main(*map(Path,sys.argv[1:]))
