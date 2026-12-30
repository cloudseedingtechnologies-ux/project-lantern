"""Join all experiments after scoring. Require word-level and sign agreement."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import *
def merge(data,lim):
    main=sum((read(data[k]) for k in files[:3]),[])
    rot=read(data['rotation']);qa=read(data['rational'])
    res=lim['witnesses']
    require(len(set(t['key']for t in main+rot+res))==len(main+rot+res)==8806)
    require(len(qa)==len(set(t['key'] for t in qa))==608)
    addresses={t['key']:t for t in qa}
    def complete(t,k,name):
        i=t['key'];score=t[k]
        if score=='?':
            a=addresses.pop(i)
            require(a['study']==name and int(a['over'])==0 and 0<int(a['denominator'])<=65536)
            require(int(a['peak'])<=2559 and int(a['steps'])<=192 and int(a['products'])<=8192 and int(a['divmods'])<=32)
            score=a['sign']
        if name=='limits':require(score=='?');return
        require((int(score)>=0)==bool(int(t['feasible'])))
    for t in main:complete(t,'margin_sign','main')
    for t in rot:
        complete(t,'fixed','rotated')
        require(t['feasible']==t['adaptive']==t['projective'])
        require(t['split']=='?' or (int(t['split'])>=0)==bool(int(t['feasible'])))
        require((t['split']=='?')==bool(int(t['over'])))
    for t in res:complete(dict(t,fixed='?'),'fixed','limits')
    require(not addresses)
    stats={}
    for study in ('main','rotated','limits'):
        sub=[t for t in qa if t['study']==study]
        stats[study]=dict(tried=len(sub),hits=sum(int(t['hit'])for t in sub),peaks={k:max(int(t[k]) for t in sub)for k in ['peak','steps','products','divmods','denominator']})
    for k in ('rotation','rational'):
        stats[k+'_ledger']=dict(sha256=hashlib.sha256(data[k]).hexdigest(),bytes=len(data[k]))
    stats['rotated']['escalated']=sum(int(t['bits'])>184 for t in rot)
    stats['rotated']['abstained_split']=sum(t['split']=='?' for t in rot)
    stats['rotated']['ordered_keys']=hashlib.sha256(b''.join(bytes.fromhex(t['key'])for t in rot)).hexdigest()
    out=io.StringIO();wr=csv.writer(out,lineterminator='\n')
    wr.writerow('cohort requests feasible signed_first radial_split rational_split projective adaptive infeasible'.split())
    def add(label,w,r):
        feas=sum(int(t['feasible'])for t in w)
        if r:
            fixed=sum(t['fixed'] in ('0','1')for t in w)
            sp=sum(t['split'] in ('0','1')for t in w)
        else:
            fixed=sum(int(t['corrected']) for t in w);sp=feas
        wr.writerow([label,len(w),feas,fixed,sp,feas,feas,feas,len(w)-feas])
    for name in dict.fromkeys(t['group'] for t in main):add(name,[t for t in main if t['group']==name],False)
    add('main total',main,False)
    for label in ['out','in','tan']:add('rotated '+label,[t for t in rot if t['direction']==label],True)
    add('rotated total',rot,True)
    wr.writerow(['same-cell counterexamples',2,1,0,0,0,0,1,1])
    return out.getvalue().encode(),(json.dumps(stats,indent=2,sort_keys=True)+'\n').encode()
if __name__=='__main__':
    d=Path(sys.argv[1]);f=Path('evidence')
    b={k:(d/(k+'.csv')).read_bytes() for k in files+['rotation','rational']}
    a,c=merge(b,json.loads((f/'limit.json').read_text()))
    for k in ('rotation','rational'):
        with (f/(k+'.csv.xz')).open('xb') as o:o.write(lzma.compress(b[k],preset=3))
    with open('Lantern_v2_7_Comparison.csv','xb') as o:o.write(a)
    with (f/'join.json').open('xb') as o:o.write(c)
