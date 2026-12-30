"""Fixed queries from the original v1.0.0 benchmark, candidate-only pass.
No original archive, reconstructed history or dense scoring code is opened here.
Usage: python3 -IBS run.py VERIFIED_RELEASE NEW_DIRECTORY
"""
from pathlib import Path
import json,gzip,os,hashlib,sys,time
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import interpolate as q
from interpolate import need
PIN='794020f32f4815f6cfdfbecbd3b97333845bb29c2a9226c58cd8d013286551c8'
def sha(b):return hashlib.sha256(b).hexdigest()
def readbase(root):
    raw=(root/'SHA256SUMS').read_bytes()
    need(sha(raw)==PIN,'wrong release')
    for l in raw.decode().splitlines():
        h,k=l.split('  ')
        p=root/k
        need(not p.is_symlink() and p.resolve().is_relative_to(root.resolve()) and sha(p.read_bytes())==h,'base input '+k)
    sys.path.insert(0,str(root))
    import lantern as L
    return L
def rows(path):
    with gzip.open(path,'rt',encoding='utf8') as f:yield from map(json.loads,f)
def put(p,obj):
    b=(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(b==p.read_bytes(),'closed bytes')
    return sha(b)
def batch(root,L,study='main'):
    source=root/'integration/run'
    traces={}
    for r in rows(source/'traces.jsonl.gz'):
        need(r[0] not in traces,'dup proof');traces[r[0]]=r
    expected={}
    for r in rows(source/'decisions.jsonl.gz'):
        k=tuple(r['key'])
        need(k not in expected,'dup output')
        expected[k]={i:x for i,x in r.items() if i not in ('source','panel','arm')}
    poly=L.coeffs(root/'sources')
    for head,rs,qs in L.blocks(study):
        t0=time.process_time_ns()
        st,m=L.seal(rs,poly);t1=time.process_time_ns()
        known=[expected[ask[0]] for ask in qs]
        packets=[traces[k['id']] for k in known if k['id'] in traces]
        actual,proof=L.ask(st,m,qs,packets)
        need(L.canonical(actual)==L.canonical(known),'earlier proof disagreement')
        t2=time.process_time_ns()
        yield head,st,m,qs,actual,dict(sealing=t1-t0,baseline_and_check=t2-t1)
def compute(root,out):
    need(not out.resolve().is_relative_to(root.resolve()),'outside input tree')
    L=readbase(root)
    out.mkdir(mode=0o700)
    by_id=set();rows=[];plans=[];times=[]
    for head,st,m,qs,actual,timing in batch(root,L):
        start=time.process_time_ns()
        plan=None;decision=[];features=Counter()
        for answer in actual:
            need(answer['id'] not in by_id,'duplicate evaluated case');by_id.add(answer['id'])
            need(answer['original'] in ('PASS','MISS') and answer['hex'] and
                 (answer['original']=='MISS')==(answer['old_hex']!=answer['hex']),'prior status')
            if answer['original']=='MISS':decision.append(answer['id'])
        passed=time.process_time_ns()
        if decision and q.available(st):
            plan=q.plan(L,st)
            plans.append(dict(head=head,seal=m['seal'],**plan[2]))
        ready=time.process_time_ns()
        to_do=[(r,x) for r,x in zip(actual,qs,strict=True) if r['id'] in decision]
        for (r,ask),x in zip(to_do,st.queries([a for _,a in to_do]),strict=True):
            need(L.query_identity(m['seal'],x,*ask[1:])==r['id'],'candidate identity')
            z=dict(key=x.key,identity=r['id'],state=m['seal'],groups=m['matrix_count'],
                   base=r['hex'],prior_terms=r['terms'],prior_attempted=r['attempted'],
                   pairs=len(st.pairs),paired=bool(plan))
            if plan is None:z.update(status='not eligible',packet=None)
            else:
                pk,tag=q.propose(st,x,plan)
                z['packet']=pk
                if pk is None:z['status']=tag
                else:
                    z.update(q.proof(L,st,x,pk))
                    features.update(pk[0])
            rows.append(z)
        end=time.process_time_ns()
        times.append(dict(head=head,screen=passed-start,plan=ready-passed,solve_and_prove=end-ready,
            unique_slots=len(features),requested_slots=sum(features.values()),**timing))
    need(len(by_id)==1728 and len(rows)==50,'coverage')
    obj=dict(n=len(by_id),originals_kept=len(by_id)-len(rows),attempts=rows,plans=plans)
    h=put(out/'records.json',obj);put(out/'time.json',times)
    put(out/'lock.json',dict(records=h))
    print(h,Counter(r['status'] for r in rows))
    print([(x['head'],x['rank_covered'],x['remaining'],max(x['blocks'],default=0)) for x in plans])
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    compute(*map(Path,sys.argv[1:]))
