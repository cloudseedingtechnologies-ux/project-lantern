"""Independent EE3.2 adjudication, without candidate imports. Use -IBS."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,runpy,sys,time

ROOT=Path(__file__).resolve().parent
PINS={
 'generate.py':'04a2b3fd04cd2b257711a992ca374e188ca0b840533428b22f124465fee8636d',
 'oracle.py':'41ff501aad680150dd0424213a3f44cc613ee00bf3266c017f80d5b0ae624c3d',
 'second.py':'7e1e1aa955b55c65f41705cc1040b4c4e88cb089574d022100b3efead5ec405e',
 'prior.txt':'ff3fc808619ee4f3789d917d2c935e3fd20119cf6ad999138aa8d603f4d21a19'}
def h(b):return hashlib.sha256(b).hexdigest()
def need(c,m):
    if not c:raise ValueError(m)
def encode(obj):return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode('ascii')
def csv_table(rows):
    w=io.StringIO()
    out=csv.DictWriter(w,list(rows[0]),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    return w.getvalue().encode('ascii')
def ticks():return time.process_time_ns()
def judge(seed):
    need(type(seed)is bytes and len(seed)==32 and any(seed),'seed')
    for f,d in PINS.items():need(h((ROOT/f).read_bytes())==d,f)
    G,A,B=[runpy.run_path(str(ROOT/f)) for f in ('generate.py','oracle.py','second.py')]
    old=set((ROOT/'prior.txt').read_text().splitlines())
    need(len(old)==1952,'source history')
    dev={h(b)for _,_,b,_ in G['streams'](bytes(32))}
    need(len(dev)==96,'development')
    clock=collections.Counter()
    def done(phase,t0):clock[phase]+=ticks()-t0
    t0=ticks()
    panel=list(G['streams'](seed))
    done('draw',t0)
    meta=[];truth=[];runs=[];issues=[];seen=set()
    counts=collections.defaultdict(collections.Counter)
    sparse={};answers={};geom={}
    def record(out,g,n):out.setdefault(g,[]).append(n)
    for name,f,raw,order in panel:
        u=h(raw)
        need(u not in seen and u not in old|dev and tuple(sorted(order))==G['Q'],('identity/order',name))
        seen.add(u)
        t0=ticks()
        g=A['grouped'](raw)
        done('oracle_group',t0)
        t0=ticks()
        g2=B['groups'](raw)
        done('verifier_group',t0)
        need(g==tuple((k,m,tuple(v))for k,m,v in g2),('reader grouping',name))
        record(sparse,g,name)
        def canonical(r):
            r=g if r==1 else g[::-1]
            keys=tuple((abs(k-r[0][0]),m)for k,m,v in r)
            lanes=[tuple(v[j]for k,m,v in r)for j in range(4)]
            return keys,tuple(sorted(min(v,tuple(-x for x in v))for v in lanes))
        record(geom,min(canonical(-1),canonical(1)),name)
        meta.append(dict(name=name,family=f,raw=u,keys=len(g),order=order))
        deal=[]
        for key in (f,'all'):
            counts[key]['streams']+=1
            counts[key]['key_groups']+=len(g)
            counts[key]['raw_rows_each_pass']+=len(raw)//10
        for q in order:
            t0=ticks()
            a=A['decide'](raw,q)
            done('oracle_numeric',t0)
            v,s=a['verdict'],a['words']
            words=tuple(int(x,16) for x in s.split())
            need(v in ('YES','IMPOSSIBLE','HOLD'),'verdict')
            if v!='HOLD':
                t0=ticks()
                try:
                    need(len(words)==4 and B['check'](g2,q,(v,words))==v,'independent reader disagreement')
                except (ValueError,ArithmeticError)as exc:
                    issues.append(dict(name=name,q=q,reader='second',reason=str(exc),first=a))
                    v,s,words='HOLD','',()
                done('verifier_numeric',t0)
            else:issues.append(dict(name=name,q=q,reader='first',reason='unresolved',first=a))
            truth.append(dict(raw=u,q=q,verdict=v,words=s))
            runs.append(dict(name=name,q=q,bits=a['bits'],method=a['method'],lo=a['margin_lo'],hi=a['margin_hi']))
            deal.append((q,v,s))
            for key in (f,'all'):
                t=counts[key]
                t[v]+=1
                t['calls']+=1
                t['words']+=len(words)
                t['negative_zero']+=words.count(32768)
                t['positive_zero']+=words.count(0)
                t['oracle_'+str(a['bits'])]+=1
                t['oracle_key_terms']+=len(g)*(1+A['BITS'].index(a['bits']))
                t['verification_key_terms']+=len(g)*(a['verdict']!='HOLD')
        record(answers,tuple(sorted(deal)),name)
    need(len(meta)==len({x['name']for x in meta})==96 and len(truth)==3072,'coverage')
    repeated={k:[v for v in d.values()if len(v)>1]for k,d in [('grouped',sparse),('symmetrical',geom),('whole_grid',answers)]}
    data={'truth.csv':csv_table(truth),'metadata.json':encode(meta),'enclosures.csv':csv_table(runs)}
    data['summary.json']=encode(dict(seed_sha256=h(seed),prior_hashes=len(old),development_hashes=len(dev),physical_overlap=0,
                            issues=issues,counts=counts,repeated=repeated,sha256={f:h(b)for f,b in data.items()}))
    return data,encode(dict(observation='Single process CPU nanoseconds, caches initially empty and shared across the panel.',
                         python=sys.version,cpu_ns=clock,seed_sha256=h(seed)))
def get_seed(path):
    b=path.read_bytes()
    if len(b)==32:return b
    s=b.decode().strip()
    if s.startswith('{'):s=json.loads(s)['seed']
    return bytes.fromhex(s)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('seedfile',nargs='?',type=Path,default=ROOT.parent/'seed.json')
    p.add_argument('--create',action='store_true')
    p.add_argument('--clock',action='store_true')
    args=p.parse_args()
    data,t=judge(get_seed(args.seedfile))
    if args.create:
        for f,b in {**data,'cpu.json':t}.items():
            with (ROOT/f).open('xb')as w:w.write(b)
    for f,b in data.items():need((ROOT/f).read_bytes()==b,f+' mismatch')
    if args.clock:sys.stderr.buffer.write(t)
    sys.stdout.buffer.write(data['summary.json'])
if __name__=='__main__':main()
